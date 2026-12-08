import json
import os
import shutil
import tarfile
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from unittest.mock import patch

from PIL import Image, ImageChops

import build
from poise_outline import PoiseOutline
from Windows.build import cursor_hotspots


SVG = "{http://www.w3.org/2000/svg}"


class PoiseOutlineTests(unittest.TestCase):
    def test_width_stays_within_the_supported_layered_geometry_range(self):
        for width in (0.499, 1.001, float("nan"), True):
            with self.subTest(width=width), self.assertRaisesRegex(ValueError, "between 0.5 and 1 px"):
                PoiseOutline(width, None, None, None)

    def test_arrow_rasters_follow_the_rounded_hotspot_on_their_canvas(self):
        inkscape = shutil.which(os.environ.get("INKSCAPE", "inkscape"))
        if not inkscape:
            self.skipTest("Inkscape is required for cursor placement verification")
        manifest = build.load_theme()
        theme = build.edition_theme(manifest, "poise", "Amber")
        artwork = build.ARTWORK / "Poise" / "Amber"
        sizes = [32, 40, 48, 64]
        cases = {
            "default": (-1, -2, -1, -2),
            "right_ptr": (1, 2, 1, 2),
            "center_ptr": (-1, -1, -1, -2),
        }
        plan = {f"{role}.svg": sizes for role in cases}
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            authored = build.InkscapeFrames(inkscape, artwork, work / "authored", plan)
            placed = build.InkscapeFrames(
                inkscape, artwork, work / "placed", plan, placements=build.arrow_placements(theme),
            )
            for role, offsets in cases.items():
                filename = Path(f"{role}.svg")
                for size, offset, (x, y) in zip(sizes, offsets, cursor_hotspots(theme, role, sizes), strict=True):
                    with self.subTest(role=role, size=size):
                        source = authored(filename, size)
                        expected = Image.new("RGBA", source.size)
                        expected.paste(source, (offset, 0))
                        actual = placed(filename, size)
                        difference = ImageChops.difference(expected.convert("RGBa"), actual.convert("RGBa"))
                        self.assertIsNone(difference.getbbox(alpha_only=False))
                        self.assertEqual((x, y), tuple(theme["cursors"][role]["hotspots"][sizes.index(size)]))

    def test_build_exports_the_selected_width_and_preserves_fixed_geometry(self):
        inkscape = shutil.which(os.environ.get("INKSCAPE", "inkscape"))
        if not inkscape:
            self.skipTest("Inkscape is required for SVG package verification")
        theme = build.load_theme()
        amber = build.edition_variants(theme, "poise")[0]
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            with patch.object(build, "edition_variants", return_value=[amber]):
                for width in (1, 0.875):
                    build.build_distributions(
                        "0.0.0", output / str(width), ("Linux",), inkscape, ["poise"],
                        poise_outline_width=width,
                    )

            def cursor(width, role):
                archive = output / str(width) / "Poise" / "Poise_Linux_0.0.0.tar.gz"
                with tarfile.open(archive, "r:gz") as package:
                    root = f"Poise/Poise/cursors_scalable/{role}"
                    svg = package.extractfile(f"{root}/{role}.svg").read()
                    metadata = package.extractfile(f"{root}/metadata.json").read()
                self.assertNotIn(b"data-poise-", svg)
                return ET.fromstring(svg), metadata

            original_arrow, original_metadata = cursor(1, "default")
            narrower_arrow, narrower_metadata = cursor(0.875, "default")
            self.assertEqual(original_metadata, narrower_metadata)
            arrow_entry, = json.loads(narrower_metadata)
            self.assertEqual((arrow_entry["hotspot_x"], arrow_entry["hotspot_y"]), (5.125, 4.75))
            self.assertTrue(narrower_arrow.find(".//*[@id='arrow']").get("transform").startswith("translate(-1 0) "))
            original_outline = original_arrow.find(".//*[@id='accent-outline']")
            narrower_outline = narrower_arrow.find(".//*[@id='accent-outline']")
            self.assertEqual(original_outline.attrib, narrower_outline.attrib)
            self.assertEqual((narrower_outline.get("cx"), narrower_outline.get("cy"), narrower_outline.get("r")),
                             ("82", "17.37511991", "4"))
            for pointer, radius in ((original_arrow, "3"), (narrower_arrow, "3.125")):
                face = pointer.find(".//*[@id='accent-face']")
                self.assertEqual((face.get("cx"), face.get("cy"), face.get("r")), ("82", "17.37511991", radius))

            original, original_metadata = cursor(1, "context-menu")
            narrower, narrower_metadata = cursor(0.875, "context-menu")
            self.assertEqual(original_metadata, narrower_metadata)
            self.assertEqual(narrower.find(".//*[@id='body']").attrib,
                             original.find(".//*[@id='body']").attrib)
            self.assertGreater(len(narrower.findall(f".//{SVG}path")),
                               len(original.findall(f".//{SVG}path")))
            self.assertEqual([el.get("r") for el in narrower.find(".//*[@id='badge']").iter(f"{SVG}circle")],
                             ["6.5", "5.625"])
            bars = [el for el in narrower.iter(f"{SVG}rect") if el.get("width") == "7"]
            self.assertEqual([(el.get("y"), el.get("height")) for el in bars],
                             [("21.0625", "0.875"), ("23.0625", "0.875"), ("25.0625", "0.875")])

            original_warning, _ = cursor(1, "no-drop")
            narrower_warning, _ = cursor(0.875, "no-drop")
            self.assertEqual(ET.tostring(original_warning[-1]), ET.tostring(narrower_warning[-1]))

            original_crosshair, original_metadata = cursor(1, "crosshair")
            narrower_crosshair, narrower_metadata = cursor(0.875, "crosshair")
            self.assertEqual(original_metadata, narrower_metadata)
            self.assertEqual(narrower_crosshair.find(".//*[@id='top-outline']").attrib,
                             original_crosshair.find(".//*[@id='top-outline']").attrib)
            face = narrower_crosshair.find(".//*[@id='top-face']")
            self.assertEqual(face.get("d"), original_crosshair.find(".//*[@id='top-face']").get("d"))
            self.assertIn("stroke:#f8f7f4", face.get("style", ""))
            self.assertIn("stroke-width:0.25", face.get("style", ""))

            zoom, _ = cursor(0.875, "zoom-in")
            self.assertIn("stroke-width:0.25", zoom.find(".//*[@id='face']").get("style", ""))
            self.assertTrue(zoom.find(".//*[@id='plus']").get("d").startswith("M 190.0625 858.375 L 190.9375 858.375"))

            for role, expansion in (("pointer", "0.199705"), ("openhand", "0.1594175")):
                with self.subTest(role=role):
                    original_hand, original_metadata = cursor(1, role)
                    narrower_hand, narrower_metadata = cursor(0.875, role)
                    self.assertEqual(original_metadata, narrower_metadata)
                    original_outer, original_face = list(original_hand.iter(f"{SVG}path"))
                    outer, face = list(narrower_hand.iter(f"{SVG}path"))
                    self.assertEqual(outer.attrib, original_outer.attrib)
                    self.assertEqual(face.get("d"), original_face.get("d"))
                    self.assertIn(f"stroke-width:{expansion}", face.get("style", ""))

            for role in ("pencil", "color-picker"):
                with self.subTest(role=role):
                    original_tool, _ = cursor(1, role)
                    narrower_tool, _ = cursor(0.875, role)
                    face = narrower_tool.find(".//*[@id='face']")
                    self.assertEqual(face.attrib, original_tool.find(".//*[@id='face']").attrib)
                    siblings = next(list(parent) for parent in narrower_tool.iter() if face in list(parent))
                    expanded_edge = siblings[siblings.index(face) + 1]
                    self.assertEqual(expanded_edge.get("fill"), "none")
                    self.assertEqual(expanded_edge.get("stroke-width"), "0.25")
                    self.assertEqual(expanded_edge.get("d"), face.attrib["d"].split("z", 1)[0] + "z")

            original_pen, original_metadata = cursor(1, "draft")
            narrower_pen, narrower_metadata = cursor(0.875, "draft")
            self.assertEqual(original_metadata, narrower_metadata)
            *original_shapes, original_edge = list(original_pen.iter(f"{SVG}path"))
            *narrower_shapes, narrower_edge = list(narrower_pen.iter(f"{SVG}path"))
            self.assertEqual([el.attrib for el in original_shapes], [el.attrib for el in narrower_shapes])
            self.assertEqual(narrower_edge.get("fill"), "none")
            self.assertEqual(original_edge.get("stroke-width"), "0")
            self.assertEqual(narrower_edge.get("stroke-width"), "0.25")
            self.assertEqual(original_edge.get("d"), narrower_edge.get("d"))

            for role, outer_edge, inner_edge, hotspot in (
                ("text", "L 272.1875 166.5 L 272.1875 176.5", "H 273.9375 V 177.5", (16.375, 16)),
                ("vertical-text", "L 302 170.8125 L 313 170.8125", "V 169.9375 H 314", (16, 16.375)),
            ):
                with self.subTest(role=role):
                    _, original_metadata = cursor(1, role)
                    text_cursor, narrower_metadata = cursor(0.875, role)
                    self.assertEqual(original_metadata, narrower_metadata)
                    entry, = json.loads(narrower_metadata)
                    self.assertEqual((entry["hotspot_x"], entry["hotspot_y"]), hotspot)
                    self.assertIn(outer_edge, text_cursor.find(".//*[@id='outline']").get("d"))
                    self.assertIn(inner_edge, text_cursor.find(".//*[@id='face']").get("d"))
