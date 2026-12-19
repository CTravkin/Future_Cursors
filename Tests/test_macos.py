import plistlib
import subprocess
import sys
import tempfile
import unittest
from io import BytesIO
from pathlib import Path

from PIL import Image

from Source.Platforms.macos import build_variant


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
                self.assertEqual(1.0, cape["CapeVersion"])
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
