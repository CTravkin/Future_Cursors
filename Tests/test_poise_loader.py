import math
import struct
import unittest
import xml.etree.ElementTree as ET

from PIL import Image

from Source import build
from Source.Platforms.windows import _encode_ani, _encode_cur
from Source.Poise.loader import animation_sources


SVG = "{http://www.w3.org/2000/svg}"


class PoiseLoaderTests(unittest.TestCase):
    def test_poise_loader_plans_preserve_the_full_cycle_on_each_platform(self):
        manifest = build.load_theme()
        default = build.edition_theme(manifest, "poise")["cursors"]
        self.assertEqual(len(default["wait"]["frames"]), 129)
        for platform, expected in (("Windows", 129), ("Linux", 129), ("macOS", 24)):
            cursors = build.edition_theme(manifest, "poise", platform=platform)["cursors"]
            for role in ("wait", "progress"):
                with self.subTest(platform=platform, role=role):
                    cursor = cursors[role]
                    self.assertEqual(len(set(cursor["frames"])), expected)
                    self.assertEqual(len(cursor["delays"]), expected)
                    self.assertAlmostEqual(sum(cursor["delays"]), 2150)
                    if platform == "macOS":
                        self.assertEqual(len(set(cursor["delays"])), 1)
                    else:
                        self.assertEqual(set(cursor["delays"]), {16, 17})
                        self.assertTrue(all(isinstance(delay, int) for delay in cursor["delays"]))

    def test_original_and_legacy_keep_their_23_frame_cycle(self):
        manifest = build.load_theme()
        for edition in ("original", "legacy"):
            for platform in ("Windows", "Linux", "macOS"):
                cursors = build.edition_theme(manifest, edition, platform=platform)["cursors"]
                for role in ("wait", "progress"):
                    self.assertEqual(cursors[role]["frames"], manifest["cursors"][role]["frames"])
                    self.assertEqual(cursors[role]["delays"], [30] * 23)

    def test_windows_uses_every_jiffy_in_the_2150_ms_cycle(self):
        cursor = build.edition_theme(build.load_theme(), "poise", platform="Windows")["cursors"]["wait"]
        frame = _encode_cur([(Image.new("RGBA", (1, 1)), (0, 0))])
        animation = _encode_ani([frame] * 129, cursor["delays"])
        self.assertEqual(struct.unpack_from("<4sI", animation, 56), (b"rate", 129 * 4))
        self.assertEqual(struct.unpack_from("<129I", animation, 64), (1,) * 129)

    def test_generated_dots_keep_the_approved_extents_and_solid_palette(self):
        manifest = build.load_theme()
        settings = manifest["editions"]["poise"]["loader"]
        expected = {
            "progress": ((15, 5), (12.6, 4.2), (23, 23)),
            "wait": ((26, 8.7), (21.84, 7.3), (16, 16)),
        }
        cases = {
            "poise.amber": "#ffb900",
            "poise.cyan": "#23afc8",
            "poise.dark": "#a0a0a0",
            "poise.scarlet": "#ef3b21",
            "poise.violet": "#6441eb",
            "poise.black": "#a0a0a0",
            "poise.black-amber": "#ffbc18",
            "poise.black-cyan": "#2db9d0",
            "poise.black-scarlet": "#f8432a",
            "poise.black-violet": "#6f4df1",
        }
        variants = [v for v in build.edition_variants(manifest, "poise") if v["id"] in cases]
        self.assertEqual(len(variants), len(cases))
        for variant in variants:
            color = cases[variant["id"]]
            theme = build.edition_theme(manifest, "poise", variant["artwork"], platform="macOS")
            artwork, _ = build.edition_artwork(manifest, "poise", variant)
            sources = animation_sources(settings, [theme], variant, artwork)
            self.assertEqual(len(sources), 48)
            for role, (opened, closed, center) in expected.items():
                filenames = theme["cursors"][role]["frames"]
                for index, (extent, dot) in ((0, opened), (6, closed), (12, opened), (18, closed)):
                    with self.subTest(variant=variant["id"], role=role, frame=index):
                        image = ET.fromstring(sources[filenames[index]])
                        arrow = image.find(f"{SVG}g[@id='arrow']")
                        if role == "progress":
                            original = ET.parse(artwork / "default.svg").find(f"{SVG}g[@id='arrow']")
                            self.assertEqual(ET.tostring(arrow), ET.tostring(original))
                        else:
                            self.assertIsNone(arrow)
                        circles = image.findall(f"{SVG}g[@id='spinner']/{SVG}circle")
                        self.assertEqual(len(circles), 5)
                        for circle in circles:
                            self.assertEqual(circle.get("fill").lower(), color)
                            self.assertIsNone(circle.get("stroke"))
                            x, y, radius = (float(circle.get(prop)) for prop in ("cx", "cy", "r"))
                            self.assertAlmostEqual(radius * 2, dot, places=6)
                            self.assertAlmostEqual(2 * (radius + math.hypot(x - center[0], y - center[1])),
                                                   extent, places=6)
                self.assertNotEqual(sources[filenames[-1]], sources[filenames[0]])
