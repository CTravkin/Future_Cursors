import importlib
import plistlib
import tarfile
import tempfile
import unittest
from pathlib import Path

from PIL import Image


class DistributionTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]
        self.assertTrue((self.root / 'build.py').is_file(), 'distribution builder is missing')
        self.builder = importlib.import_module('build')

    def test_one_archive_per_platform(self):
        self.assertEqual(self.builder.archive_names('0.1.0'), {
            'Windows': 'Future_Windows_0.1.0.zip',
            'Linux': 'Future_Linux_0.1.0.tar.gz',
            'macOS': 'Future_macOS_0.1.0.zip',
        })

    def test_linux_archive_preserves_relative_aliases(self):
        with tempfile.TemporaryDirectory() as workspace:
            root = Path(workspace)
            package = root / 'package'
            cursors = package / 'Future Cyan' / 'cursors'
            cursors.mkdir(parents=True)
            (cursors / 'default').write_bytes(b'Xcur')
            (cursors / 'left_ptr').write_bytes(b'Windows staging placeholder')
            archive = root / 'future.tar.gz'
            self.builder.pack(archive, package, {'Future Cyan/cursors/left_ptr': 'default'})

            with tarfile.open(archive) as stream:
                link = stream.getmember('Future Cyan/cursors/left_ptr')
                self.assertTrue(link.issym())
                self.assertEqual(link.linkname, 'default')
                self.assertEqual(stream.extractfile(link).read(), b'Xcur')

    def test_render_plan_uses_native_sizes_for_linux_and_macos(self):
        plan = self.builder.render_plan(self.builder.load_theme(), ['Linux', 'macOS'])
        self.assertEqual(plan['default.svg'], {32, 40, 48, 64})
        self.assertEqual(plan['wait-23.svg'], {32, 40, 48, 64})
        self.assertNotIn(256, plan['default.svg'])

    def test_new_accents_reach_static_and_animated_artwork(self):
        theme = self.builder.load_theme()
        names = {
            "black-amber", "black-cyan", "scarlet", "black-scarlet", "violet", "black-violet",
        }
        variants = {variant["id"]: variant for variant in theme["variants"] if "accent" in variant}
        self.assertEqual(set(variants), names)
        for name, variant in variants.items():
            with self.subTest(variant=name):
                artwork = self.root / "Source" / "Artwork" / variant["artwork"]
                accent = variant["accent"].lower()
                for filename in ("default.svg", "progress-08.svg", "wait-08.svg", "fleur.svg"):
                    original = (artwork / filename).read_text(encoding="utf-8")
                    themed = self.builder.apply_accent(original, variant)
                    self.assertIn(accent, themed)
                    self.assertNotIn("fill=\"#ffb900\"", themed)
                stop = (artwork / "not-allowed.svg").read_text(encoding="utf-8")
                self.assertEqual(self.builder.apply_accent(stop, variant), stop)

    def test_dark_animation_uses_one_accent_without_recoloring_svg_metadata(self):
        variant = {"artwork": "Black", "accent": "#7046FA"}
        svg = '<g pagecolor="#c8c8c8" style="fill:#c8c8c8;stroke:#000000" fill="#646464" />'
        themed = self.builder.apply_accent(svg, variant)
        self.assertEqual(themed, '<g pagecolor="#c8c8c8" style="fill:#7046fa;stroke:#000000" fill="#7046fa" />')

    def test_amber_name_reaches_the_three_platform_packages(self):
        theme = self.builder.load_theme()
        amber = next(variant for variant in theme["variants"] if variant["id"] == "amber")
        artwork = self.root / "Source" / "Artwork" / amber["artwork"]

        def render(_source, size):
            return Image.new("RGBA", (size, size))

        with tempfile.TemporaryDirectory() as workspace:
            root = Path(workspace)
            for platform in self.builder.PLATFORMS:
                adapter = importlib.import_module(f"{platform}.build")
                adapter.build_variant(theme, amber, artwork, root / platform, render)

            windows = root / "Windows" / "Future Amber"
            self.assertTrue(windows.is_dir())
            install = (windows / "install.cmd").read_text(encoding="ascii")
            uninstall = (windows / "uninstall.cmd").read_text(encoding="ascii")
            self.assertIn("$scheme = 'Future Amber'", install)
            self.assertIn("$action = 'install'", install)
            self.assertIn("$scheme = 'Future Amber'", uninstall)
            self.assertIn("$action = 'uninstall'", uninstall)

            index = root / "Linux" / "Future-Amber" / "index.theme"
            self.assertEqual(index.read_text(encoding="utf-8").splitlines(), ["[Icon Theme]", "Name=Future Amber"])

            cape = plistlib.loads((root / "macOS" / "Future Amber.cape").read_bytes())
            self.assertEqual(cape["CapeName"], "Future Amber")
            self.assertEqual(cape["Identifier"], "com.github.ctravkin.future-cursors.amber")


if __name__ == '__main__':
    unittest.main()
