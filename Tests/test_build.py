import importlib
import tarfile
import tempfile
import unittest
from pathlib import Path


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


if __name__ == '__main__':
    unittest.main()
