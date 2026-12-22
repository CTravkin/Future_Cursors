import os
import plistlib
import shutil
import subprocess
import sys
import tempfile
import unittest
from io import BytesIO
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

from PIL import Image, ImageChops

from Source import build
from Source.Platforms.macos import build_variant
from Source.Poise.counting import stabilize_hands
from Source.Poise.outline import PoiseOutline


def cursor(frames, hotspot, delays):
    x, y = hotspot
    return {
        "frames": frames,
        "hotspots": [[x, y], [x, y], [x, y], [x * 2, y * 2]],
        "delays": delays,
    }


def render(path, size):
    if path.stem.startswith(("wait-", "progress-")):
        role, index = path.stem.split("-")
        red = int(index)
    else:
        role = path.stem
        red = 80
    green = {
        "default": 1, "text": 2, "crosshair": 3, "vertical-text": 4,
        "wait": 5, "progress": 6,
    }[role]
    blue = {"svg": 1, "svg-cyan": 2, "svg-dark": 3, "svg-black": 4}[path.parent.name]
    frame = Image.new("RGBA", (size, size))
    frame.putpixel((1, 2), (red, green, blue, 128))
    return frame


class MousecapeTests(unittest.TestCase):
    def setUp(self):
        self.destination = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.theme = {
            "release": {"version": "1.2.3", "build": 37},
            "pixel_sizes": [32, 40, 48, 64],
            "nominal_sizes": [24, 30, 36, 48],
            "macos": {
                "pixel_sizes": [32, 64],
                "roles": {
                    "com.apple.coregraphics.Arrow": "default",
                    "com.apple.coregraphics.ArrowS": "default",
                    "com.apple.coregraphics.IBeam": "text",
                    "com.apple.coregraphics.IBeamS": "text",
                    "com.apple.cursor.7": "crosshair",
                    "com.apple.cursor.20": "crosshair",
                    "com.apple.cursor.26": "vertical-text",
                    "com.apple.coregraphics.Wait": "wait",
                    "com.apple.cursor.4": "progress",
                },
            },
            "cursors": {
                "default": cursor(["default.svg"], (6, 4), [0]),
                "text": cursor(["text.svg"], (16, 16), [0]),
                "crosshair": cursor(["crosshair.svg"], (16, 16), [0]),
                "vertical-text": cursor(["vertical-text.svg"], (16, 16), [0]),
                "wait": cursor([f"wait-{frame:02}.svg" for frame in range(1, 24)], (16, 16), [30] * 23),
                "progress": cursor([f"progress-{frame:02}.svg" for frame in range(1, 24)], (6, 4), [30] * 23),
            },
        }
        self.variant = {"id": "future", "name": "Future", "artwork": "svg"}

    def build(self, variant=None, rasterizer=render):
        variant = variant or self.variant
        artwork = Path("Upstream", "src", variant["artwork"])
        build_variant(self.theme, variant, artwork, self.destination, rasterizer)
        return self.destination / f"{variant['name']}.cape"

    def test_poise_archive_opens_directly_to_capes_and_documents(self):
        manifest = build.load_theme()
        variants = [v for v in build.edition_variants(manifest, "poise") if "Amber" in v["name"]]
        with patch.object(build, "edition_variants", return_value=variants), patch.object(
            build, "InkscapeFrames", return_value=lambda path, size: Image.new("RGBA", (size, size))
        ):
            build.build_distributions("4.12.9", self.destination, ("macOS",), sys.executable, ("poise",))
        with ZipFile(next(self.destination.rglob("*.zip"))) as archive:
            self.assertEqual(set(archive.namelist()), {
                "Poise Amber.cape", "Poise Amber Dark.cape", "Credits.txt", "LICENSE", "NOTICE",
            })
            self.assertEqual(archive.read("Credits.txt").decode().splitlines(),
                             ["Poise Cursor 4.12.9", "by Constantine Travkin"])
            self.assertIn(manifest["release"]["repository"], archive.read("NOTICE").decode().splitlines())
            for name, identifier in (("Poise Amber", "poise_amber"), ("Poise Amber Dark", "poise_amber_dark")):
                cape = plistlib.loads(archive.read(name + ".cape"))
                self.assertEqual(cape["CapeVersion"], 4.12)
                self.assertEqual(cape["Identifier"], identifier)
                self.assertEqual(cape["CapeName"], name)

    def test_writes_import_metadata_and_distinct_artwork_for_each_color(self):
        identifiers = set()
        variants = [
            ("future", "Future", "svg", 1),
            ("future-cyan", "Future Cyan", "svg-cyan", 2),
            ("future-dark", "Future Dark", "svg-dark", 3),
            ("future-black", "Future Black", "svg-black", 4),
        ]
        for identifier, name, artwork, blue in variants:
            with self.subTest(name=name):
                output = self.build({"id": identifier, "name": name, "artwork": artwork})
                cape = plistlib.loads(output.read_bytes())
                self.assertEqual(name, cape["CapeName"])
                self.assertEqual("yeyushengfan258", cape["Author"])
                self.assertEqual(1.2, cape["CapeVersion"])
                self.assertEqual(2.0, cape["Version"])
                self.assertEqual(2.0, cape["MinimumVersion"])
                self.assertIs(cape["Cloud"], False)
                self.assertIs(cape["HiDPI"], True)
                identifiers.add(cape["Identifier"])
                arrow = cape["Cursors"]["com.apple.coregraphics.Arrow"]
                with Image.open(BytesIO(arrow["Representations"][0])) as image:
                    self.assertEqual((80, 1, blue, 128), image.getpixel((1, 2)))
                if sys.platform == "darwin":
                    subprocess.run(["/usr/bin/plutil", "-lint", str(output)], check=True)
        self.assertEqual(4, len(identifiers))
        self.assertEqual(
            {"Future.cape", "Future Cyan.cape", "Future Dark.cape", "Future Black.cape"},
            {path.name for path in self.destination.iterdir()},
        )

    def test_uses_a_shared_point_hotspot_and_full_canvas_at_each_density(self):
        # A raster hotspot rounded differently at 2x must not replace the base hotspot.
        self.theme["cursors"]["default"]["hotspots"][-1] = [13, 8]
        cape = plistlib.loads(self.build().read_bytes())
        arrow = cape["Cursors"]["com.apple.coregraphics.Arrow"]
        self.assertEqual(1, arrow["FrameCount"])
        self.assertEqual(1.0, arrow["FrameDuration"])
        self.assertEqual((6, 4), (arrow["HotSpotX"], arrow["HotSpotY"]))
        self.assertEqual((32, 32), (arrow["PointsWide"], arrow["PointsHigh"]))
        self.assertEqual(2, len(arrow["Representations"]))
        for size, data in zip((32, 64), arrow["Representations"]):
            with Image.open(BytesIO(data)) as image:
                self.assertEqual("PNG", image.format)
                self.assertEqual("RGBA", image.mode)
                self.assertEqual((size, size), image.size)
                self.assertEqual((0, 0, 0, 0), image.getpixel((0, 0)))

    def test_preserves_animation_timing_and_top_to_bottom_frame_order(self):
        cursors = plistlib.loads(self.build().read_bytes())["Cursors"]
        for key, green in (("com.apple.coregraphics.Wait", 5), ("com.apple.cursor.4", 6)):
            with self.subTest(key=key):
                busy = cursors[key]
                self.assertEqual(23, busy["FrameCount"])
                self.assertEqual(0.030, busy["FrameDuration"])
                self.assertEqual(2, len(busy["Representations"]))
                for size, data in zip((32, 64), busy["Representations"]):
                    with Image.open(BytesIO(data)) as image:
                        self.assertEqual((size, size * 23), image.size)
                        for offset in range(23):
                            self.assertEqual(
                                (offset + 1, green, 1, 128), image.getpixel((1, offset * size + 2))
                            )

    def test_reuses_legacy_artwork_for_alternate_cursor_identifiers(self):
        cursors = plistlib.loads(self.build().read_bytes())["Cursors"]
        for original, alias in (
            ("com.apple.coregraphics.Arrow", "com.apple.coregraphics.ArrowS"),
            ("com.apple.coregraphics.IBeam", "com.apple.coregraphics.IBeamS"),
            ("com.apple.cursor.7", "com.apple.cursor.20"),
        ):
            with self.subTest(alias=alias):
                self.assertEqual(cursors[original], cursors[alias])
        vertical = cursors["com.apple.cursor.26"]
        with Image.open(BytesIO(vertical["Representations"][0])) as image:
            self.assertEqual((80, 4, 1, 128), image.getpixel((1, 2)))

    def test_poise_window_capture_and_poof(self):
        inkscape = shutil.which(os.environ.get("INKSCAPE", "inkscape"))
        if not inkscape:
            self.skipTest("Inkscape is required to verify Mousecape artwork")
        config = build.edition_theme(build.load_theme(), "poise", platform="macOS")
        mac = config["macos"]
        mac["roles"] = {key: role for key, role in mac["roles"].items() if role in ("camera", "poof")}
        base = build.ARTWORK / "Poise"
        frames = build.InkscapeFrames(
            inkscape, base, self.destination / "render", build.render_plan(config, ["macOS"]),
            outline=PoiseOutline(config["editions"]["poise"]["outline_width"]),
        )
        build_variant(config, {"name": "Probe", "id": "probe"}, base, self.destination, frames)
        cape = plistlib.loads((self.destination / "Probe.cape").read_bytes())["Cursors"]
        self.assertEqual(cape["com.apple.cursor.9"], cape["com.apple.cursor.10"])
        for identifier, role, hotspot in ((9, "camera", 16), (25, "poof", 4)):
            record = cape[f"com.apple.cursor.{identifier}"]
            self.assertEqual(record["FrameCount"], 1)
            self.assertEqual((record["HotSpotX"], record["HotSpotY"]), (hotspot, hotspot))
            for n, png in zip((32, 64, 160, 320), record["Representations"], strict=True):
                with self.subTest(role=role, size=n), Image.open(BytesIO(png)) as image:
                    self.assertEqual(image.size, (n, n))
                    self.assertEqual(image.tobytes(), frames(base / f"{role}.svg", n).tobytes())
                    self.assertEqual(image.getpixel((hotspot * n // 32,) * 2)[3], 255)

    def test_counting_pose_four_cannot_silently_diverge_from_the_composite(self):
        poses = [Image.new("RGBA", (32, 32)) for _ in range(6)]
        poses[4].putpixel((22, 12), (0, 0, 0, 255))
        with self.assertRaisesRegex(ValueError, "Counting pose 4"):
            stabilize_hands(poses)

    def test_poise_counting_hands_share_poses_and_keep_the_palm_hotspot(self):
        inkscape = shutil.which(os.environ.get("INKSCAPE", "inkscape"))
        if not inkscape:
            self.skipTest("Inkscape is required to verify Mousecape artwork")
        config = build.edition_theme(build.load_theme(), "poise", platform="macOS")
        identifiers = [f"com.apple.cursor.{n}" for n in (11, 12, 14, 15, 16)]
        mac = config["macos"]
        mac["roles"] = {key: mac["roles"][key] for key in identifiers}
        base = build.ARTWORK / "Poise"
        frames = build.InkscapeFrames(
            inkscape, base, self.destination / "render", build.render_plan(config, ["macOS"]),
            outline=PoiseOutline(config["editions"]["poise"]["outline_width"]),
        )
        build_variant(config, {"name": "Probe", "id": "probe"}, base, self.destination, frames)
        cape = plistlib.loads((self.destination / "Probe.cape").read_bytes())["Cursors"]
        fist, palm, up, down, both = (cape[key] for key in identifiers)
        orders = (range(6), range(5, -1, -1), (0, 1, 2, 3, 4, 5, 4, 3, 2, 1))
        for layer, size in enumerate((32, 64, 160, 320)):
            poses = []
            for record, order in zip((up, down, both), orders, strict=True):
                self.assertEqual((record["FrameCount"], record["FrameDuration"]), (len(order), 0.5))
                self.assertEqual((record["HotSpotX"], record["HotSpotY"]), (16, 16))
                with Image.open(BytesIO(record["Representations"][layer])) as strip:
                    self.assertEqual(strip.size, (size, size * len(order)))
                    for index, count in enumerate(order):
                        tile = strip.crop((0, index * size, size, (index + 1) * size))
                        self.assertEqual(tile.getpixel((size // 2, size // 2))[3], 255)
                        if record is up:
                            poses.append(tile)
                        else:
                            self.assertEqual(tile.tobytes(), poses[count].tobytes())
            for record, tile in ((fist, poses[0]), (palm, poses[5])):
                with Image.open(BytesIO(record["Representations"][layer])) as original:
                    self.assertEqual(tile.tobytes(), original.tobytes())
            # Only the moving finger and its joints may change between steps.
            for index, (left, right) in enumerate(((9, 15), (13, 18), (16, 21), (19, 24), (5, 14))):
                delta = ImageChops.difference(poses[index], poses[index + 1])
                box = delta.getbbox(alpha_only=False)
                self.assertIsNotNone(box)
                self.assertGreaterEqual(box[0], left * size // 32)
                self.assertLessEqual(box[2], right * size // 32)
            for index in range(1, 5):
                # Stabilization may only adjust antialiasing on the authored poses.
                source = frames(base / f"counting-{index}.svg", size)
                delta = ImageChops.difference(source.convert("RGBa"), poses[index].convert("RGBa"))
                self.assertLessEqual(max(high for low, high in delta.getextrema()), 20)

    def test_poise_resize_transitions_keep_the_marker_and_hotspot(self):
        inkscape = shutil.which(os.environ.get("INKSCAPE", "inkscape"))
        if not inkscape:
            self.skipTest("Inkscape is required to verify Mousecape resize transitions")
        config = build.edition_theme(build.load_theme(), "poise", platform="macOS")
        mac = config["macos"]
        groups = (
            (17, 19, 18, "col-resize", -1, 0), (21, 23, 22, "row-resize", 0, -1),
            (38, 28, 27, "size_hor", -1, 0), (31, 32, 36, "size_ver", 0, -1),
            (33, 34, 35, "size_fdiag", -1, -1), (29, 30, 37, "size_bdiag", 1, -1),
        )
        keys = {f"com.apple.cursor.{i}" for group in groups for i in group[:3]}
        mac["roles"] = {k: mac["roles"][k] for k in keys}
        base = build.ARTWORK / "Poise"
        frames = build.InkscapeFrames(
            inkscape, base, self.destination / "render", build.render_plan(config, ["macOS"]),
            outline=PoiseOutline(config["editions"]["poise"]["outline_width"]),
        )
        build_variant(config, {"name": "Probe", "id": "probe"}, base, self.destination, frames)
        cape = plistlib.loads((self.destination / "Probe.cape").read_bytes())["Cursors"]
        for a, pair, b, source, dx, dy in groups:
            states = [cape[f"com.apple.cursor.{i}"] for i in (a, pair, b)]
            for state in states:
                self.assertEqual((state["HotSpotX"], state["HotSpotY"]), (16, 16))
            for index, n in enumerate((32, 64, 160, 320)):
                with self.subTest(pair=pair, size=n):
                    first, both, last = (Image.open(BytesIO(s["Representations"][index])) for s in states)
                    self.assertEqual(both.tobytes(), frames(base / f"{source}.svg", n).tobytes())
                    self.assertEqual(ImageChops.lighter(first, last).tobytes(), both.tobytes())
                    marker = ImageChops.darker(first, last)
                    c = n // 2
                    self.assertEqual(marker.getpixel((c, c))[3], 255)
                    x0, y0, x1, y1 = marker.getbbox()
                    self.assertEqual((x0 + x1, y0 + y1), (n + 1, n + 1))
                    if source.startswith("size_"):
                        self.assertEqual(x1 - x0, y1 - y0)
                        self.assertLessEqual(x1 - x0, 5 * n // 32 + 1)
                    else:
                        self.assertEqual(max(x1 - x0, y1 - y0), 14 * n // 32 + 1)
                        # Include partially covered pixels when the 2.5 px bar lands between pixel edges.
                        self.assertEqual(min(x1 - x0, y1 - y0), 2 * round(1.25 * n / 32) + 1)
                    for single, sign in ((first, 1), (last, -1)):
                        x, y = c + sign * dx * n // 4, c + sign * dy * n // 4
                        self.assertGreater(single.getpixel((x, y))[3], 0)
                        self.assertEqual(single.getpixel((2 * c - x, 2 * c - y))[3], 0)

    def test_rejects_incomplete_or_out_of_order_density_slots(self):
        for sizes in ([], [0, 0], [32, 32], [32, 64, 160], [32, 64, 320, 160]):
            with self.subTest(sizes=sizes), self.assertRaisesRegex(ValueError, "Mousecape scales"):
                self.theme["macos"]["pixel_sizes"] = sizes
                self.build()

    def test_rejects_animation_with_uneven_frame_delays(self):
        self.theme["cursors"]["wait"]["delays"][1] = 60
        with self.assertRaisesRegex(ValueError, "wait.*frame delay"):
            self.build()
        self.assertEqual([], list(self.destination.iterdir()))

    def test_rejects_animation_with_more_frames_than_mousecape_can_apply(self):
        wait = self.theme["cursors"]["wait"]
        wait["frames"] += ["wait-24.svg", "wait-25.svg"]
        wait["delays"] += [30, 30]
        with self.assertRaisesRegex(ValueError, "wait.*24 frames"):
            self.build()
        self.assertEqual([], list(self.destination.iterdir()))


if __name__ == "__main__":
    unittest.main()
