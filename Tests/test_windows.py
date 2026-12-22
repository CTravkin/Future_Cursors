from io import BytesIO
from pathlib import Path
import os
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from PIL import Image

from Source import build
from Source.Platforms.windows import build_variant
from Tests.check_windows import ROLE_ORDER, check_scheme, load_native_cursor


def make_theme():
    static = {"frames": ["arrow.svg"], "hotspots": [[6, 4], [8, 5], [10, 7], [12, 8]], "delays": [0]}
    animation = {**static, "frames": [f"progress-{n}.svg" for n in range(1, 24)]}
    return {
        "pixel_sizes": [32, 40, 48, 64],
        "nominal_sizes": [24, 30, 36, 48],
        "cursors": {
            "default": static,
            "help": {**static, "frames": ["help.svg"], "hotspot_32": [6, 4]},
            "up-arrow": {**static, "frames": ["up.svg"], "hotspot_32": [16, 8]},
            "progress": {**animation, "delays": [30] * 22 + [50]},
            "wait": {**animation, "delays": [30] * 23},
        },
        "windows": {
            "shared_registrations": ["Future Cyan"],
            "static_sizes": [32, 48, 64, 256],
            "animation_sizes": [32, 48, 64, 72],
            "roles": {
                **dict.fromkeys(reversed(ROLE_ORDER), "default"),
                "helpsel": "help",
                "up": "up-arrow",
                "working": "progress",
                "busy": "wait",
            },
        },
    }


def draw_fixture(source, size):
    image = Image.new("RGBA", (size, size))
    rgb = int(source.stem.split("-")[1]) if source.stem.startswith("progress-") else 240
    image.putpixel((size // 2, size // 2), (rgb, 100, 20, 160))
    return image


def read_cur(data):
    reserved, resource_type, count = struct.unpack_from("<3H", data)
    if reserved or resource_type != 2:
        raise ValueError("Expected a CUR header")
    entries = {}
    next_offset = 6 + 16 * count
    for index in range(count):
        width, height, colors, reserved, x, y, length, offset = struct.unpack_from(
            "<4B2H2I", data, 6 + 16 * index
        )
        if colors or reserved or offset != next_offset or not length:
            raise ValueError("Invalid CUR directory entry")
        size = (width or 256, height or 256)
        with Image.open(BytesIO(data[offset:offset + length])) as image:
            if image.size != size or image.mode != "RGBA":
                raise ValueError("PNG does not match its CUR directory entry")
            entries[size] = ((x, y), image.copy())
        next_offset = offset + length
    if next_offset != len(data):
        raise ValueError("Unexpected bytes at the end of the CUR")
    return entries


def read_chunks(data):
    offset = 0
    while offset < len(data):
        name, length = struct.unpack_from("<4sI", data, offset)
        start = offset + 8
        end = start + length
        offset = end + length % 2
        if offset > len(data):
            raise ValueError("RIFF chunk extends past its parent")
        if length % 2 and data[end] != 0:
            raise ValueError("RIFF pad byte must be zero")
        yield name, data[start:end]


class WindowsBuildTests(unittest.TestCase):
    def setUp(self):
        temp = self.enterContext(tempfile.TemporaryDirectory())
        self.destination = Path(temp)
        variant = {"id": "cyan", "name": "Future Cyan", "artwork": Path("art")}
        self.output = self.destination / "Future Cyan"
        build_variant(make_theme(), variant, variant["artwork"], self.destination, draw_fixture)

    def test_cur_preserves_rgba_and_authored_hotspots_at_native_sizes(self):
        entries = read_cur((self.output / "future_arrow.cur").read_bytes())
        self.assertEqual(set(entries), {(32, 32), (48, 48), (64, 64), (256, 256)})
        self.assertEqual(entries[(48, 48)][0], (10, 7))
        self.assertEqual(entries[(256, 256)][0], (48, 32))
        self.assertEqual(entries[(32, 32)][1].getpixel((16, 16)), (240, 100, 20, 160))
        self.assertEqual(entries[(32, 32)][1].getpixel((0, 0)), (0, 0, 0, 0))

    def test_shared_hotspots_override_upstream_coordinates(self):
        help_cursor = read_cur((self.output / "future_helpsel.cur").read_bytes())
        up_cursor = read_cur((self.output / "future_up.cur").read_bytes())
        self.assertEqual(help_cursor[(32, 32)][0], (6, 4))
        self.assertEqual(help_cursor[(64, 64)][0], (12, 8))
        self.assertEqual(up_cursor[(32, 32)][0], (16, 8))
        self.assertEqual(up_cursor[(64, 64)][0], (32, 16))

    def test_ani_keeps_all_23_ordered_frames_alongside_per_frame_rates(self):
        data = (self.output / "future_working.ani").read_bytes()
        [riff] = list(read_chunks(data))
        self.assertEqual(riff[0], b"RIFF")
        self.assertEqual(riff[1][:4], b"ACON")
        chunks = dict(read_chunks(riff[1][4:]))
        header = struct.unpack("<9I", chunks[b"anih"])
        self.assertEqual(header, (36, 23, 23, 0, 0, 0, 0, 2, 1))
        self.assertEqual(struct.unpack("<23I", chunks[b"rate"]), (2, 2, 1, 2, 2) * 4 + (2, 2, 3))
        self.assertEqual(chunks[b"LIST"][:4], b"fram")
        frames = list(read_chunks(chunks[b"LIST"][4:]))
        self.assertEqual(len(frames), 23)
        for index, (kind, frame) in enumerate(frames, 1):
            self.assertEqual(kind, b"icon")
            entries = read_cur(frame)
            self.assertEqual(set(entries), {(32, 32), (48, 48), (64, 64), (72, 72)})
            self.assertEqual(entries[(32, 32)][1].getpixel((16, 16)), (index, 100, 20, 160))

    def test_ani_quantizes_a_690_ms_cycle_to_41_ticks(self):
        [(_, riff)] = list(read_chunks((self.output / "future_busy.ani").read_bytes()))
        chunks = dict(read_chunks(riff[4:]))
        rates = struct.unpack("<23I", chunks[b"rate"])
        self.assertEqual(sum(rates), 41)
        self.assertEqual(rates, (2, 2, 1, 2, 2) * 4 + (2, 2, 1))
        frames = list(read_chunks(chunks[b"LIST"][4:]))
        for index, (_, frame) in enumerate(frames, 1):
            self.assertEqual(read_cur(frame)[(32, 32)][1].getpixel((16, 16))[0], index)

    def test_future_working_preserves_the_authored_hotspots_at_large_windows_sizes(self):
        for edition in ("original", "legacy"):
            with self.subTest(edition=edition):
                self.check_future_working(edition)

    def check_future_working(self, edition):
        manifest = build.load_theme()
        variant = build.edition_variants(manifest, edition)[0]

        def fixture_renderer(executable, artwork, working, plan, variant, overrides, ramp, **kwargs):
            def render(path, size):
                self.assertIn(size, plan[path.name], f"No raster export for {path.name} at {size} px")
                return Image.new("RGBA", (size, size))

            return render

        with patch.object(build, "edition_variants", return_value=[variant]), \
                patch.object(build, "InkscapeFrames", side_effect=fixture_renderer):
            build.build_distributions(None, self.destination, ("Windows",), sys.executable, (edition,))

        name = manifest["editions"][edition]["name"]
        archive = self.destination / name / build.archive_names(manifest["release"]["version"], name)["Windows"]
        with ZipFile(archive) as package:
            for document in ("Credits.txt", "LICENSE", "NOTICE"):
                self.assertTrue(package.read(f"{variant['name']}/{document}"))
            working_path = Path(package.extract(f"{variant['name']}/future_working.ani", self.destination))
        [(_, riff)] = list(read_chunks(working_path.read_bytes()))
        chunks = dict(read_chunks(riff[4:]))
        frames = list(read_chunks(chunks[b"LIST"][4:]))
        self.assertEqual(len(frames), 23)
        self.assertEqual(struct.unpack("<23I", chunks[b"rate"]), (2, 2, 1, 2, 2) * 4 + (2, 2, 1))
        for index, (_, frame) in enumerate(frames, 1):
            with self.subTest(frame=index):
                entries = read_cur(frame)
                for size, hotspot in ((172, (33, 27)), (193, (37, 30)), (256, (49, 40))):
                    self.assertEqual(entries[(size, size)][0], hotspot)

        if sys.platform == "win32":
            expected = (
                (32, (6, 5)), (48, (9, 8)), (64, (12, 10)), (72, (14, 11)),
                (80, (15, 12)), (96, (18, 15)), (112, (21, 18)), (120, (23, 19)),
                (128, (24, 20)), (144, (28, 22)), (160, (31, 25)), (168, (32, 26)),
                (172, (33, 27)), (176, (34, 28)), (192, (37, 30)), (193, (37, 30)),
                (200, (38, 31)), (208, (40, 32)),
                (216, (41, 34)), (224, (43, 35)), (240, (46, 38)), (256, (49, 40)),
            )
            for size, hotspot in expected:
                with self.subTest(size=size):
                    self.assertEqual(load_native_cursor(working_path, size), (False, hotspot))

    def test_poise_working_matches_the_arrow_hotspot_at_windows_sizes(self):
        manifest = build.load_theme()
        theme = build.edition_theme(manifest, "poise", platform="Windows")
        variant = build.edition_variants(manifest, "poise")[0]
        plan = build.render_plan(theme, ("Windows",))
        artwork = Path("art")

        def render(path, size):
            self.assertIn(size, plan[path.name], f"No raster export for {path.name} at {size} px")
            return Image.new("RGBA", (size, size))

        build_variant(theme, variant, artwork, self.destination, render)
        scheme = self.destination / variant["name"]
        for action in ("install", "uninstall"):
            script = (scheme / f"{action}.cmd").read_text(encoding="ascii")
            self.assertNotIn("future", script.lower())
            self.assertIn("Combine($localAppData, 'Poise', $scheme)", script)
            for role in ROLE_ORDER:
                suffix = "ani" if role in ("working", "busy") else "cur"
                filename = f"poise_{role}.{suffix}"
                self.assertTrue((scheme / filename).is_file())
                self.assertIn(f"'{filename}'", script)
        arrow_path = scheme / "poise_arrow.cur"
        working_path = scheme / "poise_working.ani"
        arrow = read_cur(arrow_path.read_bytes())
        self.assertIn((256, 256), arrow)
        self.assertEqual(arrow[(256, 256)][0], (32, 32))
        [(_, riff)] = list(read_chunks(working_path.read_bytes()))
        chunks = dict(read_chunks(riff[4:]))
        frames = list(read_chunks(chunks[b"LIST"][4:]))
        self.assertEqual(len(frames), 129)
        arrow_hotspots = {size: entry[0] for size, entry in arrow.items()}
        native_sizes = (32, 48, 64, 72, 80, 96, 120, 128, 144, 160, 192, 200, 256)
        native_hotspots = {(size, size): arrow_hotspots[(size, size)] for size in native_sizes}
        for index, (_, frame) in enumerate(frames, 1):
            with self.subTest(frame=index):
                working_hotspots = {size: entry[0] for size, entry in read_cur(frame).items()}
                self.assertEqual(working_hotspots, native_hotspots)

        if sys.platform == "win32":
            for (size, _), hotspot in arrow_hotspots.items():
                with self.subTest(size=size):
                    self.assertEqual(load_native_cursor(working_path, size), (False, hotspot))
                    self.assertEqual(load_native_cursor(arrow_path, size), (False, hotspot))

        [(_, busy_riff)] = list(read_chunks((scheme / "poise_busy.ani").read_bytes()))
        busy_list = dict(read_chunks(busy_riff[4:]))[b"LIST"]
        _, busy_first_frame = next(read_chunks(busy_list[4:]))
        self.assertEqual(set(read_cur(busy_first_frame)), {(size, size) for size in (32, 48, 64, 72, 80, 96, 120, 128, 144)})

    @unittest.skipUnless(sys.platform == "win32", "requires Windows PowerShell and the registry")
    def test_setup_switches_and_removes_the_correct_scheme(self):
        installer = self.output / "install.cmd"
        self.assertTrue(installer.is_file(), "The Windows theme must contain install.cmd")
        manifest = build.load_theme()
        poise = build.edition_theme(manifest, "poise", platform="Windows")
        variant = build.edition_variants(manifest, "poise")[5]
        test_theme = make_theme()
        test_theme["windows"].update({key: poise["windows"][key] for key in ("file_prefix", "install_folder")})
        build_variant(test_theme, variant, Path("art"), self.destination, draw_fixture)
        env = {
            **os.environ,
            "POISE_TEST_SETUP": str(self.destination / variant["name"] / "install.cmd"),
            "FUTURE_TEST_SETUP": str(installer),
            "FUTURE_TEST_RUNNER": str(Path(__file__).with_name("test_setup.ps1")),
            "FUTURE_TEST_PROFILES": str(self.destination / "profiles"),
        }
        result = subprocess.run(
            ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command",
             "& ([scriptblock]::Create([IO.File]::ReadAllText($env:FUTURE_TEST_RUNNER)))"],
            env=env, capture_output=True, text=True, timeout=40,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    @unittest.skipUnless(sys.platform == "win32", "requires Windows command scripts")
    def test_both_setup_launchers_execute_the_embedded_powershell(self):
        for action in ("install", "uninstall"):
            with self.subTest(action=action):
                command = (self.output / f"{action}.cmd").read_bytes()
                launcher, entry = command.split(b"# Run cursor setup\r\n", 1)
                self.assertIn(f"$action = '{action}'".encode("ascii"), entry)
                fixture = self.output / f"test {action}.cmd"
                fixture.write_bytes(launcher + b"[Console]::WriteLine('Fixture ran')\r\nexit 0\r\n")
                result = subprocess.run(
                    f'cmd.exe /d /c call "{fixture}"',
                    capture_output=True, text=True, timeout=20,
                )
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertIn("Fixture ran", result.stdout)

    @unittest.skipUnless(sys.platform == "win32", "requires Win32 cursor loader")
    def test_user32_loads_static_and_animated_cursors_with_expected_hotspot(self):
        for filename, size, hotspot in (
            ("future_arrow.cur", 256, (48, 32)),
            ("future_helpsel.cur", 32, (6, 4)),
            ("future_up.cur", 64, (32, 16)),
            ("future_working.ani", 48, (10, 7)),
            ("future_busy.ani", 72, (14, 9)),
        ):
            with self.subTest(filename=filename, size=size):
                self.assertEqual(load_native_cursor(self.output / filename, size), (False, hotspot))

    @unittest.skipUnless(sys.platform == "win32", "requires Win32 cursor loader")
    def test_smoke_check_rejects_failed_win32_cursor_load(self):
        check_scheme(self.output)
        cursor = self.output / "future_arrow.cur"
        cursor.write_bytes(b"not a cursor")
        with self.assertRaisesRegex(OSError, "future_arrow.cur"):
            check_scheme(self.output)
