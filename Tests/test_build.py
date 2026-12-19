import plistlib
import tarfile
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

from PIL import Image

from Source import build


class DistributionTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]

    def test_palette_sources_cover_each_edition(self):
        theme = build.load_theme()
        variants = theme["variants"]
        self.assertEqual(len({v["id"] for v in variants}), len(variants))
        sources = {v["artwork"] for v in variants if "accent" not in v}
        self.assertEqual({v["artwork"] for v in variants}, sources)
        for edition, settings in theme["editions"].items():
            generated = settings.get("loader", {}).get("roles", {})
            frames = {
                frame for role, cursor in theme["cursors"].items()
                if role not in generated for frame in cursor["frames"]
            }
            frames.update(settings.get("windows", {}).get("role_artwork", {}).values())
            for source in sources:
                with self.subTest(edition=edition, source=source):
                    base, overrides = build.edition_artwork(theme, edition, {"artwork": source})
                    self.assertEqual(set(overrides), set(settings.get("overrides", ())))
                    self.assertTrue(overrides.keys() <= frames)
                    for frame in frames:
                        path = overrides.get(frame, base / frame)
                        self.assertTrue(path.is_file(), path)

    def test_one_archive_per_platform_and_edition(self):
        for edition in ("Future Original", "Future Legacy"):
            prefix = edition.replace(" ", "_")
            self.assertEqual(build.archive_names("0.1.0", edition), {
                "Windows": f"{prefix}_Windows_0.1.0.zip",
                "Linux": f"{prefix}_Linux_0.1.0.tar.gz",
                "macOS": f"{prefix}_macOS_0.1.0.zip",
            })

    def test_legacy_keeps_colors_and_uses_distinct_install_names(self):
        theme = build.load_theme()
        original = build.edition_variants(theme, "original")
        legacy = build.edition_variants(theme, "legacy")
        self.assertEqual(original, theme["variants"])
        self.assertEqual(len(legacy), len(original))
        for base, old in zip(original, legacy, strict=True):
            self.assertEqual(old["artwork"], base["artwork"])
            self.assertEqual(old.get("accent"), base.get("accent"))
            self.assertEqual(old["name"], base["name"].replace("Future", "Future Legacy", 1))
            self.assertEqual(old["id"], f"legacy.{base['id']}")
            self.assertFalse(old.get("windows_reuses_name"))

    def test_legacy_replaces_historical_static_frames_for_each_artwork_base(self):
        theme = build.load_theme()
        expected = {
            "col-resize", "crosshair", "fleur", "pencil", "row-resize",
            "size_bdiag", "size_fdiag", "size_hor", "size_ver", "text", "vertical-text",
        }
        for variant in build.edition_variants(theme, "legacy"):
            with self.subTest(variant=variant["id"]):
                base, overrides = build.edition_artwork(theme, "legacy", variant)
                self.assertEqual(set(overrides), {f"{role}.svg" for role in expected})
                for role in expected:
                    filename = f"{role}.svg"
                    self.assertEqual(theme["cursors"][role]["frames"], [filename])
                    self.assertNotEqual(overrides[filename].read_bytes(), (base / filename).read_bytes())

    def test_legacy_hotspots_follow_the_historical_shapes(self):
        theme = build.load_theme()
        legacy = build.edition_theme(theme, "legacy")["cursors"]
        self.assertEqual(legacy["pencil"]["hotspots"], [[2, 29], [3, 37], [4, 44], [5, 59]])
        self.assertEqual(legacy["fleur"]["hotspots"], [[16, 15], [20, 19], [24, 22], [32, 30]])
        self.assertEqual(legacy["col-resize"]["hotspots"][-1], [31, 32])
        self.assertEqual(legacy["row-resize"]["hotspots"][-1], [32, 31])

    def test_shared_hotspots_follow_the_pointer_tips_in_both_editions(self):
        theme = build.load_theme()
        from Source.Platforms.windows import cursor_hotspots

        for edition in theme["editions"]:
            dark = build.edition_theme(theme, edition, "Dark-Gray")
            light = build.edition_theme(theme, edition, "Light-Amber")
            self.assertEqual(dark["cursors"]["copy"]["hotspots"][0], [7, 5])
            self.assertEqual(light["cursors"]["copy"]["hotspots"][0], [6, 5])
            self.assertEqual(cursor_hotspots(dark, "up-arrow", [32, 128, 256]), [(16, 9), (64, 35), (128, 70)])

    def test_linux_archive_preserves_relative_aliases(self):
        with tempfile.TemporaryDirectory() as workspace:
            root = Path(workspace)
            package = root / 'package'
            cursors = package / 'Future Cyan' / 'cursors'
            cursors.mkdir(parents=True)
            (cursors / 'default').write_bytes(b'Xcur')
            (cursors / 'left_ptr').write_bytes(b'Windows staging placeholder')
            archive = root / 'future.tar.gz'
            build.pack(archive, package, {'Future Cyan/cursors/left_ptr': 'default'})

            with tarfile.open(archive) as stream:
                link = stream.getmember('Future Cyan/cursors/left_ptr')
                self.assertTrue(link.issym())
                self.assertEqual(link.linkname, 'default')
                self.assertEqual(stream.extractfile(link).read(), b'Xcur')

    def test_render_plan_uses_native_sizes_for_linux_and_macos(self):
        plan = build.render_plan(build.load_theme(), ['Linux', 'macOS'])
        self.assertEqual(plan['default.svg'], {32, 40, 48, 64})
        self.assertEqual(plan['wait-23.svg'], {32, 40, 48, 64})
        self.assertNotIn(256, plan['default.svg'])

    def test_new_accents_reach_static_and_animated_artwork(self):
        theme = build.load_theme()
        names = {
            "black-amber", "black-cyan", "scarlet", "black-scarlet", "violet", "black-violet",
        }
        variants = {variant["id"]: variant for variant in theme["variants"] if "accent" in variant}
        self.assertEqual(set(variants), names)
        for name, variant in variants.items():
            with self.subTest(variant=name):
                artwork = self.root / "Source" / "Artwork" / "Future Original" / variant["artwork"]
                accent = variant["accent"].lower()
                for filename in ("default.svg", "progress-08.svg", "wait-08.svg", "fleur.svg"):
                    original = (artwork / filename).read_text(encoding="utf-8")
                    themed = build.apply_accent(original, variant)
                    self.assertIn(accent, themed)
                    self.assertNotIn("fill=\"#ffb900\"", themed)
                stop = (artwork / "not-allowed.svg").read_text(encoding="utf-8")
                self.assertEqual(build.apply_accent(stop, variant), stop)

    def test_dark_animation_uses_one_accent_without_recoloring_svg_metadata(self):
        variant = {"artwork": "Dark-Gray", "accent": "#7046FA"}
        svg = '<g pagecolor="#c8c8c8" style="fill:#c8c8c8;stroke:#000000" fill="#646464" />'
        themed = build.apply_accent(svg, variant)
        self.assertEqual(themed, '<g pagecolor="#c8c8c8" style="fill:#7046fa;stroke:#000000" fill="#7046fa" />')

    def test_only_colored_original_themes_receive_six_loader_steps(self):
        theme = build.load_theme()
        variants = build.edition_variants(theme, "original")
        colored = [variant for variant in variants if build.edition_loader_ramp(theme, "original", variant)]
        self.assertEqual(len(colored), 8)
        for variant in colored:
            ramp = build.edition_loader_ramp(theme, "original", variant)
            self.assertEqual(len(set(ramp.values())), 6)
            source = variant.get("accent", {"Light-Amber": "#FFBA00", "Light-Cyan": "#23AFC8"}.get(variant["artwork"]))
            self.assertEqual(ramp["#a0a0a0"], source.lower())
            self.assertFalse(build.edition_loader_ramp(theme, "legacy", variant))

    def test_loader_ramp_recolors_segments_without_touching_the_pointer(self):
        from Source.loader_colors import apply_loader_ramp

        theme = build.load_theme()
        cyan = next(variant for variant in theme["variants"] if variant["id"] == "cyan")
        artwork = self.root / "Source" / "Artwork" / "Future Original"
        source = (artwork / "Light-Cyan" / "progress-12.svg").read_text(encoding="utf-8")
        ref = (artwork / "Light-Graphite" / "progress-12.svg").read_text(encoding="utf-8")
        ramp = build.edition_loader_ramp(theme, "original", cyan)
        original = {node.get("id"): node for node in ET.fromstring(source).iter() if node.get("id")}
        recolored = {node.get("id"): node for node in ET.fromstring(apply_loader_ramp(source, ref, ramp)).iter() if node.get("id")}
        self.assertEqual(ET.tostring(original["g21"]), ET.tostring(recolored["g21"]))
        self.assertIn(f"fill:{ramp['#787878']}", recolored["g1897"].get("style"))
        self.assertIn("fill-opacity:1", recolored["g1897"].get("style"))

    def test_base_theme_name_reaches_the_three_platform_packages(self):
        theme = build.load_theme()
        amber = next(variant for variant in theme["variants"] if variant["id"] == "amber")
        artwork = self.root / "Source" / "Artwork" / "Future Original" / amber["artwork"]

        def render(_source, size):
            return Image.new("RGBA", (size, size))

        with tempfile.TemporaryDirectory() as workspace:
            root = Path(workspace)
            for platform in build.PLATFORMS:
                adapter = build.PLATFORMS[platform]
                adapter.build_variant(theme, amber, artwork, root / platform, render)

            windows = root / "Windows" / "Future"
            self.assertTrue(windows.is_dir())
            install = (windows / "install.cmd").read_text(encoding="ascii")
            uninstall = (windows / "uninstall.cmd").read_text(encoding="ascii")
            self.assertIn("$scheme = 'Future'", install)
            self.assertIn("$action = 'install'", install)
            self.assertIn("$scheme = 'Future'", uninstall)
            self.assertIn("$action = 'uninstall'", uninstall)

            index = root / "Linux" / "Future" / "index.theme"
            self.assertEqual(index.read_text(encoding="utf-8").splitlines(), ["[Icon Theme]", "Name=Future"])

            cape = plistlib.loads((root / "macOS" / "Future.cape").read_bytes())
            self.assertEqual(cape["CapeName"], "Future")
            self.assertEqual(cape["Identifier"], "com.github.ctravkin.future-cursors.amber")


if __name__ == '__main__':
    unittest.main()
