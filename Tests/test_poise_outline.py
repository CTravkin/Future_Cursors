import os
import shutil
import tarfile
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from unittest.mock import patch

import build


SVG = "{http://www.w3.org/2000/svg}"


class PoiseOutlineTests(unittest.TestCase):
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

            original, original_metadata = cursor(1, "context-menu")
            narrower, narrower_metadata = cursor(0.875, "context-menu")
            self.assertEqual(original_metadata, narrower_metadata)
            self.assertEqual(narrower.find(".//*[@id='path915']").attrib,
                             original.find(".//*[@id='path915']").attrib)
            self.assertGreater(len(narrower.findall(f".//{SVG}path")),
                               len(original.findall(f".//{SVG}path")))
            self.assertEqual([el.get("r") for el in narrower.iter(f"{SVG}circle")], ["6.5", "5.625"])
            bars = [el for el in narrower.iter(f"{SVG}rect") if el.get("width") == "7"]
            self.assertEqual([(el.get("y"), el.get("height")) for el in bars],
                             [("21.0625", "0.875"), ("23.0625", "0.875"), ("25.0625", "0.875")])

            original_warning, _ = cursor(1, "no-drop")
            narrower_warning, _ = cursor(0.875, "no-drop")
            self.assertEqual(ET.tostring(original_warning[-1]), ET.tostring(narrower_warning[-1]))
