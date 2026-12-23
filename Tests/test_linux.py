import errno
import json
import os
import re
import shutil
import struct
import tarfile
import tempfile
import unittest
import xml.etree.ElementTree as ET
from configparser import ConfigParser
from pathlib import Path
from unittest.mock import patch

from PIL import Image

from Source.build import ARTWORK, InkscapeFrames, build_distributions, edition_theme, edition_variants, load_theme, pack
from Source.Platforms.linux import _thumbnail, build_variant
from Source.Poise.outline import PoiseOutline


UPSTREAM = Path(__file__).resolve().parents[1] / "Upstream"
ORIGINAL_CURSORS = UPSTREAM / "dist" / "cursors"
PIXEL_SIZES = [32, 40, 48, 64]
NOMINAL_SIZES = [24, 30, 36, 48]
PNG_DIRECTORIES = {32: "x1", 40: "x1_25", 48: "x1_5", 64: "x2"}


def author_theme():
    cursors = {}
    for config in (UPSTREAM / "src" / "config").glob("*.cursor"):
        by_size = {size: [] for size in NOMINAL_SIZES}
        for line in config.read_text(encoding="utf-8").splitlines():
            nominal, x, y, png, *delay = line.split()
            by_size[int(nominal)].append((int(x), int(y), png, delay))
        first_size = by_size[NOMINAL_SIZES[0]]
        cursors[config.stem] = {
            "frames": [Path(png).with_suffix(".svg").name for _, _, png, _ in first_size],
            "hotspots": [list(by_size[size][0][:2]) for size in NOMINAL_SIZES],
            "delays": [int(delay[0]) if delay else 0 for _, _, _, delay in first_size],
        }
    aliases = {}
    for file in ORIGINAL_CURSORS.iterdir():
        if file.is_symlink():
            aliases[file.name] = os.readlink(file)
        elif file.name not in cursors:
            # Git for Windows checks out symlinks as text holding the target.
            aliases[file.name] = file.read_text(encoding="utf-8")
    return {
        "pixel_sizes": PIXEL_SIZES,
        "nominal_sizes": NOMINAL_SIZES,
        "cursors": cursors,
        "aliases": aliases,
    }


def author_raster(svg, pixel_size):
    if pixel_size == 128:  # Upstream only provides up to 64 px. Supply the preview fixture separately.
        return author_raster(svg, 64).resize((128, 128), Image.Resampling.NEAREST)
    png = svg.parent / PNG_DIRECTORIES[pixel_size] / svg.with_suffix(".png").name
    with Image.open(png) as image:
        return image.convert("RGBA")


def sample_pointer(_path, size):
    image = Image.new("RGBA", (size, size))
    image.putpixel((0, 0), (0, 0, 0, 255))
    return image


class LinuxBuildTests(unittest.TestCase):
    def setUp(self):
        staging = tempfile.TemporaryDirectory()
        self.addCleanup(staging.cleanup)
        self.staging = Path(staging.name)

    def test_author_rasters_reproduce_all_original_cursor_files(self):
        theme = author_theme()
        self.assertEqual(len(theme["cursors"]), 47)
        self.assertEqual(len(theme["aliases"]), 64)
        variant = {"id": "future", "name": "Future", "artwork": "svg"}
        archive_aliases = build_variant(theme, variant, UPSTREAM / "src", self.staging, author_raster)
        build_theme = self.staging / "Future"
        index = ConfigParser()
        index.read(build_theme / "index.theme", encoding="utf-8")
        self.assertEqual(index["Icon Theme"]["Name"], "Future")

        cursors = build_theme / "cursors"
        self.assertEqual(
            {path.name for path in cursors.iterdir()},
            {path.name for path in ORIGINAL_CURSORS.iterdir()} | {"thumbnail.png"},
        )
        with Image.open(cursors / "thumbnail.png") as preview:
            self.assertEqual((preview.format, preview.mode, preview.size), ("PNG", "RGBA", (96, 96)))
            arrow = author_raster(UPSTREAM / "src/default.svg", 128)
            self.assertEqual(preview.crop(preview.getbbox()).tobytes(), arrow.crop(arrow.getbbox()).tobytes())
        for name in theme["cursors"]:
            with self.subTest(cursor=name):
                self.assertEqual((cursors / name).read_bytes(), (ORIGINAL_CURSORS / name).read_bytes())

        self.assertEqual(archive_aliases, {
            f"Future/cursors/{alias}": target for alias, target in theme["aliases"].items()
        })
        for alias, target in theme["aliases"].items():
            with self.subTest(alias=alias):
                self.assertEqual((cursors / alias).read_bytes(), (cursors / target).read_bytes())
                if os.name != "nt":
                    self.assertEqual(os.readlink(cursors / alias), target)

    def test_thumbnail_centers_solid_pointer_without_clipping_shadow(self):
        arrow = Image.new("RGBA", (128, 128))
        arrow.paste((1, 2, 3, 255), (4, 7, 54, 77))
        arrow.putpixel((60, 84), (0, 0, 0, 40))
        preview = _thumbnail(arrow)
        self.assertEqual(preview.getbbox(), (23, 13, 80, 91))
        self.assertEqual(preview.getpixel((79, 90)), (0, 0, 0, 40))
        arrow.putpixel((60, 96), (0, 0, 0, 40))
        with self.assertRaisesRegex(ValueError, "clip"):
            _thumbnail(arrow)

    def test_poise_resolves_wayland_v2_and_desktop_aliases(self):
        theme = edition_theme(load_theme(), "poise", platform="Linux")
        names = set(theme["cursors"]) | set(theme["aliases"])
        shapes = (
            "default context-menu help pointer progress wait cell crosshair text vertical-text alias "
            "copy move no-drop not-allowed grab grabbing e-resize n-resize ne-resize nw-resize s-resize "
            "se-resize sw-resize w-resize ew-resize ns-resize nesw-resize nwse-resize col-resize "
            "row-resize all-scroll zoom-in zoom-out dnd-ask all-resize"
        ).split()
        self.assertFalse(set(shapes) - names)
        for alias, target in {
            "X_cursor": "x-cursor", "draft_large": "draft", "draft_small": "draft",
            "top_left_arrow": "default", "dnd-link": "alias",
            "tcross": "crosshair", "cross_reverse": "crosshair", "diamond_cross": "crosshair",
            "fd_double_arrow": "size_bdiag", "bd_double_arrow": "size_fdiag",
            "split_h": "col-resize", "split_v": "row-resize",
            "move": "dnd-move", "all-resize": "fleur", "forbidden": "not-allowed",
            "sizing": "fleur",
            "dnd-none": "dnd-no-drop", "dnd-ask": "help",
        }.items():
            self.assertEqual(theme["aliases"][alias], target)
        for alias in theme["aliases"]:
            seen = set()
            name = alias
            while name in theme["aliases"]:
                self.assertNotIn(name, seen)
                seen.add(name)
                name = theme["aliases"][name]
            self.assertIn(name, theme["cursors"])

    def test_future_artwork_and_fork_credits_remain_distinct(self):
        manifest = load_theme()
        updates = "https://github.com/CTravkin/Poise_Cursor/releases"
        for edition in ("original", "legacy"):
            theme = edition_theme(manifest, edition, platform="Linux")
            variant = edition_variants(manifest, edition)[0]
            subset = {**theme, "cursors": {"default": theme["cursors"]["default"]}, "aliases": {}}
            artwork = ARTWORK / "Future Original"
            build_variant(subset, variant, artwork, self.staging, sample_pointer,
                          version_label="1.2.3 (build 42)", svg_sources={"default.svg": artwork / "default.svg"})
            root = self.staging / variant["name"].replace(" ", "-")
            index = ConfigParser()
            index.read(root / "index.theme", encoding="utf-8")
            self.assertEqual(index["Icon Theme"]["Comment"],
                             "Future Cursors 1.2.3 by yeyushengfan258, fork by Constantine Travkin")
            svg = ET.parse(root / "cursors_scalable/default/default.svg")
            item = svg.find("./{*}metadata/{*}RDF/{*}Description")
            self.assertEqual(item.findtext("{*}creator"), "yeyushengfan258")
            self.assertEqual(item.findtext("{*}contributor"), "Constantine Travkin")
            self.assertEqual(item.findtext("{*}source"), "https://github.com/yeyushengfan258/Future-cursors")
            self.assertEqual(item.findtext("{*}relation"), updates)
            data = (root / "cursors/default").read_bytes()
            count, = struct.unpack_from("<I", data, 12)
            kind, subtype, offset = struct.unpack_from("<3I", data, 16 + (count - 1) * 12)
            self.assertEqual((kind, subtype), (0xfffe0001, 3))
            length, = struct.unpack_from("<I", data, offset + 16)
            self.assertEqual(data[offset + 20:offset + 20 + length].decode(), (
                f"{variant['name']} 1.2.3 (build 42)\n"
                "cursors by yeyushengfan258\n"
                "Source: https://github.com/yeyushengfan258/Future-cursors\n"
                "fork by Constantine Travkin\n"
                f"Updates: {updates}"
            ))

    def test_future_aliases_use_the_existing_directional_artwork(self):
        manifest = load_theme()
        poise = edition_theme(manifest, "poise", platform="Linux")
        for edition in ("original", "legacy"):
            future = edition_theme(manifest, edition, platform="Linux")
            aliases = future["aliases"]
            self.assertTrue(set(aliases).isdisjoint(future["cursors"]))
            self.assertLessEqual(poise["aliases"].keys() | poise["cursors"].keys(),
                                 aliases.keys() | future["cursors"].keys())
            for direction in ("left", "right", "up", "down"):
                self.assertEqual(aliases[f"sb_{direction}_arrow"], f"{direction}-arrow")
            self.assertEqual(aliases["up_arrow"], "up-arrow")
            for name, target in manifest["aliases"].items():
                self.assertEqual(aliases[name], target)

    def test_linux_sizes_and_metadata(self):
        manifest = load_theme()
        theme = edition_theme(manifest, "poise", platform="Linux")
        nominal = [12, 18, 24, 30, 32, 36, 42, 48, 54, 60, 64, 66, 72, 96]
        pixels = [round(n * 4 / 3) for n in nominal]
        self.assertEqual(theme["nominal_sizes"], nominal)
        self.assertEqual(theme["pixel_sizes"], pixels)
        for cursor in theme["cursors"].values():
            self.assertEqual(len(cursor["hotspots"]), len(pixels))
            for point, size in zip(cursor["hotspots"], pixels, strict=True):
                self.assertTrue(all(0 <= x < size for x in point))
        for edition in ("original", "legacy"):
            future = edition_theme(manifest, edition, platform="Linux")
            self.assertEqual(future["nominal_sizes"], nominal)
            self.assertEqual(future["pixel_sizes"], pixels)
            for role in ("center_ptr", "pointer"):
                points = future["cursors"][role]["hotspots"]
                self.assertEqual([points[pixels.index(n)] for n in PIXEL_SIZES], manifest["cursors"][role]["hotspots"])

        variant = edition_variants(manifest, "poise")[0]
        subset = {**theme, "cursors": {"default": theme["cursors"]["default"]}, "aliases": {"left_ptr": "default"}}
        build_variant(subset, variant, ARTWORK / "Poise", self.staging,
                      sample_pointer, version_label="1.2.3 (build 42)",
                      svg_sources={"default.svg": ARTWORK / "Poise" / "default.svg"})
        root = self.staging / variant["name"].replace(" ", "-")
        index = ConfigParser()
        index.read(root / "index.theme", encoding="utf-8")
        entry = index["Icon Theme"]
        self.assertEqual(entry["Name"], variant["name"])
        self.assertEqual(entry["Comment"], "Poise Cursor 1.2.3 by Constantine Travkin")
        svg = ET.parse(root / "cursors_scalable" / "default" / "default.svg")
        item = svg.find("./{http://www.w3.org/2000/svg}metadata/{*}RDF/{*}Description")
        self.assertIsNotNone(item)
        dc = "{http://purl.org/dc/elements/1.1/}"
        self.assertEqual(item.findtext(dc + "title"), "Poise Crimson / default")
        self.assertEqual(item.findtext(dc + "identifier"), "poise_crimson/default/default.svg")
        self.assertEqual(item.findtext(dc + "creator"), "Constantine Travkin")
        self.assertEqual(item.findtext(dc + "format"), "image/svg+xml")
        repository = "https://github.com/CTravkin/Poise_Cursor"
        self.assertEqual(item.findtext(dc + "source"), repository)
        self.assertEqual(item.findtext(dc + "rights"), "Copyright (c) 2026 Constantine Travkin")
        self.assertEqual(item.findtext("{http://www.w3.org/2002/07/owl#}versionInfo"), "1.2.3 (build 42)")
        license_ref = item.find("{http://purl.org/dc/terms/}license")
        self.assertEqual(license_ref.get("{http://www.w3.org/1999/02/22-rdf-syntax-ns#}resource"),
                         "https://www.gnu.org/licenses/gpl-3.0.html")
        self.assertTrue((root / "cursors" / entry["Example"]).is_file())
        self.assertFalse(entry.getboolean("Hidden"))
        data = (root / "cursors" / "default").read_bytes()
        count = len(nominal) + 3
        self.assertEqual(struct.unpack_from("<4s3I", data), (b"Xcur", 16, 65536, count))
        offset = 16 + 12 * count
        for i, size in enumerate(nominal):
            self.assertEqual(struct.unpack_from("<3I", data, 16 + 12 * i), (0xfffd0002, size, offset))
            self.assertEqual(struct.unpack_from("<2I", data, offset + 16), (pixels[i], pixels[i]))
            offset += 36 + 4 * pixels[i] ** 2
        for subtype, expected in enumerate(("Constantine Travkin", "General Public License, version 3",
                                            f"Poise Crimson 1.2.3 (build 42) by Constantine Travkin\n{repository}"), 1):
            i = len(nominal) + subtype - 1
            self.assertEqual(struct.unpack_from("<3I", data, 16 + 12 * i), (0xfffe0001, subtype, offset))
            header, kind, label, version, length = struct.unpack_from("<5I", data, offset)
            self.assertEqual((header, kind, label, version), (20, 0xfffe0001, subtype, 1))
            offset += 20
            self.assertIn(expected, data[offset:offset + length].decode())
            offset += length
        self.assertEqual(offset, len(data))

    def test_future_custom_sizes_without_the_reference_raster(self):
        manifest = load_theme()
        manifest["linux"]["nominal_sizes"] = [240, 13, 13, 128]
        for edition in ("original", "legacy"):
            theme = edition_theme(manifest, edition, platform="Linux")
            self.assertEqual(theme["nominal_sizes"], [13, 128, 240])
            self.assertEqual(theme["pixel_sizes"], [17, 171, 320])
            for role, anchor in (("pointer", [13, 7]), ("center_ptr", [15, 7])):
                cursor = theme["cursors"][role]
                self.assertEqual(cursor["hotspot_32"], anchor)
                for size, point in zip(theme["pixel_sizes"], cursor["hotspots"], strict=True):
                    self.assertEqual(point, [round(axis * size / 32) for axis in anchor])
            self.assertTrue(all("hotspot_32" in c for c in theme["cursors"].values()))
            for role, axis in (("up-arrow", 0), ("down-arrow", 0), ("left-arrow", 1), ("right-arrow", 1)):
                points = theme["cursors"][role]["hotspots"]
                self.assertEqual([point[axis] for point in points], [8, 85, 160])

    def test_poise_custom_sizes_keep_the_scalable_anchor(self):
        manifest = load_theme()
        settings = manifest["editions"]["poise"]["linux"]
        for invalid in ([], [0], [11], [241], [30.5]):
            settings["nominal_sizes"] = invalid
            with self.assertRaisesRegex(ValueError, "nominal sizes"):
                edition_theme(manifest, "poise", platform="Linux")
        settings["nominal_sizes"] = [240, 13, 13, 128]
        theme = edition_theme(manifest, "poise", platform="Linux")
        self.assertEqual(theme["nominal_sizes"], [13, 128, 240])
        self.assertEqual(theme["pixel_sizes"], [17, 171, 320])
        subset = {**theme, "cursors": {"crosshair": theme["cursors"]["crosshair"]}, "aliases": {}}
        build_variant(subset, {"name": "Probe"}, ARTWORK / "Poise", self.staging,
                      lambda path, n: Image.new("RGBA", (n, n)),
                      svg_sources={"crosshair.svg": ARTWORK / "Poise" / "crosshair.svg"})
        path = self.staging / "Probe" / "cursors_scalable" / "crosshair" / "metadata.json"
        self.assertEqual(json.loads(path.read_text()), [
            {"filename": "crosshair.svg", "nominal_size": 24, "hotspot_x": 16, "hotspot_y": 16},
        ])

    def test_poise_diagonal_tools_hit_the_visible_tip_at_small_sizes(self):
        inkscape = shutil.which(os.environ.get("INKSCAPE", "inkscape"))
        if not inkscape:
            self.skipTest("Inkscape is required to verify tool tips")
        manifest = load_theme()
        manifest["editions"]["poise"]["linux"]["nominal_sizes"] = [12, 14, 18, 24]
        theme = edition_theme(manifest, "poise", platform="Linux")
        roles = ("pencil", "draft", "color-picker")
        subset = {**theme, "cursors": {k: theme["cursors"][k] for k in roles}, "aliases": {}}
        plan = {f"{role}.svg": theme["pixel_sizes"] for role in roles}
        base = ARTWORK / "Poise"
        render = InkscapeFrames(inkscape, base, self.staging / "tools", plan, outline=PoiseOutline(.875))
        build_variant(subset, {"name": "Probe"}, base, self.staging, render, svg_sources=render.svg_sources)
        root = self.staging / "Probe"
        for role in roles:
            data = (root / "cursors" / role).read_bytes()
            for i, expected in enumerate(((3, 12), (4, 14), (5, 18), (6, 25))):
                offset, = struct.unpack_from("<I", data, 24 + i * 12)
                width, height, x, y = struct.unpack_from("<4I", data, offset + 16)
                self.assertEqual((x, y), expected)
                self.assertGreaterEqual(data[offset + 39 + 4 * (y * width + x)], 128)
            metadata = root / "cursors_scalable" / role / "metadata.json"
            frame, = json.loads(metadata.read_text())
            self.assertEqual([frame["hotspot_x"], frame["hotspot_y"]], [6.6366856172, 25.3633143828])

    def test_poise_scroll_arrows_keep_one_head_and_hit_its_tip(self):
        inkscape = shutil.which(os.environ.get("INKSCAPE", "inkscape"))
        if not inkscape:
            self.skipTest("Inkscape is required for Poise scroll arrows")
        theme = edition_theme(load_theme(), "poise", platform="Linux")
        base = ARTWORK / "Poise"
        sizes = theme["pixel_sizes"]
        plan = {name: sizes for name in ("size_hor.svg", "size_ver.svg")}
        render = InkscapeFrames(inkscape, base, self.staging / "frames", plan, outline=PoiseOutline(.875))
        roles = {
            "sb_left_arrow": ("size_hor", 0, (3.5, 16)),
            "sb_right_arrow": ("size_hor", 1, (28.5, 16)),
            "sb_up_arrow": ("size_ver", 0, (16, 3.5)),
            "sb_down_arrow": ("size_ver", 1, (16, 28.5)),
        }
        subset = {**theme, "cursors": {k: theme["cursors"][k] for k in roles}, "aliases": {}}
        build_variant(subset, {"name": "Poise"}, base, self.staging, render, svg_sources=render.svg_sources)
        root = self.staging / "Poise"
        for name, (pair, index, point) in roles.items():
            folder = root / "cursors_scalable" / name
            entry, = json.loads((folder / "metadata.json").read_text())
            self.assertEqual((entry["hotspot_x"], entry["hotspot_y"]), point)
            svg = ET.parse(folder / entry["filename"])
            source = ET.parse(render.svg_sources[pair + ".svg"])
            heads = source.find("./*[@id='pair']")
            single = svg.find("./*[@id='pair']")
            self.assertEqual(single.attrib, heads.attrib)
            self.assertEqual([head.attrib for head in single], [heads[index].attrib])
            self.assertEqual(svg.find("./*[@id='accent']").attrib, source.find("./*[@id='accent']").attrib)
            data = (root / "cursors" / name).read_bytes()
            for j, size in enumerate(sizes):
                with self.subTest(name=name, size=size):
                    offset, = struct.unpack_from("<I", data, 24 + j * 12)
                    width, height, x, y = struct.unpack_from("<4I", data, offset + 16)
                    self.assertEqual((width, height), (size, size))
                    alpha = data[offset + 39:offset + 36 + 4 * size * size:4]
                    c = size // 2
                    line = alpha[c * size:(c + 1) * size] if pair == "size_hor" else alpha[c::size]
                    dense = [p for p, value in enumerate(line) if value >= 128]
                    tip = dense[-1] if index else dense[0]
                    self.assertEqual((x, y), (tip, c) if pair == "size_hor" else (c, tip))
                    self.assertEqual(line[c], 255)
                    self.assertEqual(line[2 * c - tip], 0)

    def test_package_exports_horizontal_and_vertical_resize_names(self):
        theme = load_theme()
        amber = next(variant for variant in theme["variants"] if variant["id"] == "amber")
        package = self.staging / "package"
        aliases = build_variant(theme, amber, UPSTREAM / "src", package, author_raster)
        archive_path = self.staging / "future.tar.gz"
        pack(archive_path, package, aliases)

        with tarfile.open(archive_path) as archive:
            directory = "Future/cursors"
            names = set(archive.getnames())
            for alias, target in (("ew-resize", "size_hor"), ("ns-resize", "size_ver")):
                with self.subTest(alias=alias):
                    path = f"{directory}/{alias}"
                    self.assertTrue(path in names, f"{alias} is missing from the package")
                    entry = archive.getmember(path)
                    self.assertTrue(entry.issym())
                    self.assertEqual(entry.linkname, target)
                    with archive.extractfile(entry) as link, archive.extractfile(f"{directory}/{target}") as cursor:
                        self.assertEqual(link.read(), cursor.read())

    def test_linux_distribution_contains_prepared_svg_cursors_and_aliases(self):
        inkscape = shutil.which(os.environ.get("INKSCAPE", "inkscape"))
        if inkscape is None:
            self.skipTest("Inkscape CLI is required to exercise the Linux distribution build")
        theme = load_theme()
        theme["variants"] = [next(variant for variant in theme["variants"] if variant["id"] == "scarlet")]
        with (
            patch("Source.build.load_theme", return_value=theme),
            patch.object(Path, "symlink_to", side_effect=PermissionError(errno.EPERM, "no symlink privilege")),
        ):
            build_distributions("0.0.0", self.staging, ("Linux",), inkscape, ("original",))

        archive_path = self.staging / "Future Original" / "Future_Original_Linux_0.0.0.tar.gz"
        with tarfile.open(archive_path) as archive:
            prefix = "Future-Scarlet"
            for document in ("Credits.txt", "LICENSE", "NOTICE", "index.theme"):
                self.assertTrue(archive.extractfile(f"{prefix}/{document}").read())
            scalable = f"{prefix}/cursors_scalable"
            self.assertTrue(
                f"{scalable}/default/metadata.json" in archive.getnames(),
                "The installed theme is missing the native SVG metadata",
            )
            self.assertEqual(
                json.load(archive.extractfile(f"{scalable}/default/metadata.json")),
                [{"filename": "default.svg", "nominal_size": 24, "hotspot_x": 6.125, "hotspot_y": 4.75}],
            )
            self.assertIn(b"#ef3b21", archive.extractfile(f"{scalable}/default/default.svg").read())
            self.assertTrue(archive.extractfile(f"{prefix}/cursors/default").read().startswith(b"Xcur"))

            frames = json.load(archive.extractfile(f"{scalable}/wait/metadata.json"))
            self.assertEqual([frame["filename"] for frame in frames], [f"wait-{i:02}.svg" for i in range(1, 24)])
            for frame in frames:
                self.assertEqual(frame["delay"], 30)
                self.assertTrue(archive.getmember(f"{scalable}/wait/{frame['filename']}").isfile())

            for alias, target in (("left_ptr", "default"), ("ew-resize", "size_hor"), ("ns-resize", "size_ver")):
                for directory in (f"{prefix}/cursors", scalable):
                    with self.subTest(directory=directory, alias=alias):
                        link = archive.getmember(f"{directory}/{alias}")
                        self.assertTrue(link.issym())
                        self.assertEqual(link.linkname, target)

    def test_legacy_distribution_flattens_gray_loader_frames(self):
        from Source.loader_colors import LOADER_GRAYS

        inkscape = shutil.which(os.environ.get("INKSCAPE", "inkscape"))
        if inkscape is None:
            self.skipTest("Inkscape CLI is required to exercise the Linux distribution build")
        theme = load_theme()
        theme["variants"] = [variant for variant in theme["variants"] if variant["id"] in {"dark", "black", "black-cyan"}]
        theme["aliases"] = {}
        theme["linux"]["future_aliases"] = {}
        theme["cursors"] = {
            role: {**theme["cursors"][role], "frames": [f"{role}-12.svg", f"{role}-23.svg"], "delays": [30, 30]}
            for role in ("wait", "progress")
        }
        theme["hotspots_32"] = {"progress": theme["hotspots_32"]["progress"]}
        theme["editions"]["legacy"]["hotspots_32"] = {}
        with patch("Source.build.load_theme", return_value=theme):
            build_distributions("0.0.0", self.staging, ("Linux",), inkscape, ("legacy",))

        archive_path = self.staging / "Future Legacy" / "Future_Legacy_Linux_0.0.0.tar.gz"
        with tarfile.open(archive_path) as archive:
            for variant in theme["variants"]:
                theme_name = variant["name"].replace("Future", "Future Legacy", 1).replace(" ", "-")
                accent = variant.get("accent", LOADER_GRAYS[0]).lower()
                prefix = f"{theme_name}/cursors_scalable"
                for role, cursor in theme["cursors"].items():
                    for frame in cursor["frames"]:
                        with self.subTest(variant=variant["id"], frame=frame):
                            svg = archive.extractfile(f"{prefix}/{role}/{frame}").read().decode("utf-8")
                            colors = set(re.findall(r'\bfill(?:\s*:\s*|=")(#[0-9a-f]{6})\b', svg.lower()))
                            self.assertIn(accent, colors)
                            self.assertFalse(colors.intersection(set(LOADER_GRAYS) - {accent}))

    def test_aliases_work_when_symlink_creation_is_denied(self):
        theme = {
            "pixel_sizes": [32],
            "nominal_sizes": [24],
            "cursors": {"default": {"frames": ["default.svg"], "hotspots": [[6, 4]], "delays": [0]}},
            "aliases": {"arrow": "left_ptr", "left_ptr": "default"},
        }
        variant = {"id": "future-cyan", "name": "Future Cyan", "artwork": "svg-cyan"}
        with patch.object(Path, "symlink_to", side_effect=PermissionError(errno.EPERM, "no symlink privilege")):
            aliases = build_variant(theme, variant, UPSTREAM / "src", self.staging, author_raster)

        build_theme = self.staging / "Future-Cyan"
        index = ConfigParser()
        index.read(build_theme / "index.theme", encoding="utf-8")
        self.assertEqual(index["Icon Theme"]["Name"], "Future Cyan")
        self.assertEqual(aliases, {
            "Future-Cyan/cursors/arrow": "left_ptr",
            "Future-Cyan/cursors/left_ptr": "default",
        })
        target_bytes = (build_theme / "cursors" / "default").read_bytes()
        self.assertTrue(target_bytes.startswith(b"Xcur"))
        for alias in theme["aliases"]:
            self.assertEqual((build_theme / "cursors" / alias).read_bytes(), target_bytes)

    def test_renderer_returning_wrong_dimensions_fails(self):
        theme = {
            "pixel_sizes": [32],
            "nominal_sizes": [24],
            "cursors": {"default": {"frames": ["default.svg"], "hotspots": [[6, 4]], "delays": [0]}},
            "aliases": {},
        }
        variant = {"id": "future", "name": "Future", "artwork": "svg"}

        def wrong_size(_svg, pixel_size):
            return Image.new("RGBA", (pixel_size - 1, pixel_size))

        with self.assertRaisesRegex(ValueError, "default.svg.*32"):
            build_variant(theme, variant, UPSTREAM / "src", self.staging, wrong_size)
        self.assertFalse((self.staging / "Future" / "cursors" / "default").exists())
