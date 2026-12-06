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
