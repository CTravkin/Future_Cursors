import json
import math
import os
import re
import shutil
import tarfile
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from unittest.mock import patch

from PIL import Image, ImageChops

from Source import build
from Source.Platforms.windows import cursor_hotspots, cursor_sizes
from Source.Poise.outline import PoiseOutline, arrow_path, camera_path, cell_path, crosshair_accent_path, resize_path


SVG = "{http://www.w3.org/2000/svg}"
COUNTING_POSES = ("counting-1", "counting-2", "counting-3", "counting-4")


class PoiseOutlineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.palettes = []
        for variant in build.edition_variants(build.load_theme(), "poise"):
            target = Path(temp.name) / variant["id"]
            target.mkdir()
            for source in (build.ARTWORK / "Poise").glob("*.svg"):
                svg = build.apply_palette(source.read_text(encoding="utf-8"), variant)
                (target / source.name).write_text(svg, encoding="utf-8")
            cls.palettes.append(target)


    def hotspot_tile(self, frame):
        n = frame.width
        pad = 1 - n % 2
        left, top, right, bottom = frame.getbbox()
        self.assertGreater(min(left, top, n - right, n - bottom), 0)
        return frame.crop((pad, pad, n, n))

    def test_upright_accent_meets_both_wing_joins(self):
        source = (build.ARTWORK / "Poise" / "center_ptr.svg").read_text(encoding="utf-8")
        tip = 16 - (1.7 + 6.45 * math.sqrt(3))
        wing_y = 1.7 + 3.225 / math.tan(math.pi / 8)
        join_y = wing_y + 1.7 * math.cos(math.pi / 6)
        for width in (.5, .875, 1):
            with self.subTest(width=width):
                head = ET.fromstring(PoiseOutline(width).apply(source))[0]
                self.assertEqual(head.get("transform"), f"translate(16 {tip:.12g})")
                accent, outline, face = head
                self.assertEqual(outline.get("d"), resize_path(0, upright=True))
                self.assertEqual(face.get("d"), resize_path(width, upright=True))
                self.assertEqual(accent.get("r"), "2.5")
                self.assertEqual(accent.get("cx"), "0")
                self.assertIsNone(accent.get("stroke"))
                cy = float(accent.get("cy"))
                self.assertLess(cy, join_y)
                for x in (-2.375, 2.375):
                    self.assertIn(f" {x} {join_y:.12g} ", outline.get("d"))
                    self.assertAlmostEqual(math.hypot(x, join_y - cy), 2.5, places=9)

    def test_resize_heads_and_accents(self):
        theme = build.edition_theme(build.load_theme(), "poise")
        angles = {"size_hor": 0, "size_ver": 90, "size_fdiag": 45, "size_bdiag": -45,
                  "col-resize": 0, "row-resize": 90}
        for role, angle in angles.items():
            cursor = theme["cursors"][role]
            self.assertEqual(cursor["hotspots"], [[n // 2] * 2 for n in theme["pixel_sizes"]])
            source = (build.ARTWORK / "Poise" / cursor["frames"][0]).read_text(encoding="utf-8")
            for width in (.5, .875, 1):
                with self.subTest(role=role, width=width):
                    root = ET.fromstring(PoiseOutline(width).apply(source))
                    self.assertEqual(root.find(".//*[@id='outline']").get("d"), resize_path(0))
                    self.assertEqual(root.find(".//*[@id='face']").get("d"), resize_path(width))
                    pair = root.find("./*[@id='pair']")
                    self.assertEqual(pair.get("transform"), f"rotate({angle} 16 16)")
                    self.assertEqual(len(pair), 2)
                    for head, sign in zip(pair, (-1, 1)):
                        tip = 16 + sign * (1.7 + 6.45 * math.sqrt(3))
                        self.assertEqual(head.get("transform"), f"translate({tip:.12g} 16) rotate({90 * sign})")
                    accent = root.find("./*[@id='accent']")
                    self.assertEqual(accent.get("fill"), "#ffb900")
                    self.assertIsNone(accent.get("stroke"))
                    if role.startswith("size_"):
                        self.assertEqual([accent.get(k) for k in ("cx", "cy", "r")], ["16", "16", "2.5"])
                    else:
                        side = "right_side.svg" if role == "col-resize" else "top_side.svg"
                        edge = ET.parse(build.ARTWORK / "Poise" / side).find("./*[@id='geometry']")
                        bar = edge.find("./*[@id='accent']")
                        self.assertEqual(accent.tag, bar.tag)
                        expected = dict(bar.attrib)
                        if edge.get("transform") != "rotate(0 16 16)":
                            expected["transform"] = edge.get("transform")
                        self.assertEqual(accent.attrib, expected)

    def test_four_way_heads_and_centers(self):
        theme = build.edition_theme(build.load_theme(), "poise")
        for role in ("fleur", "all-scroll"):
            cursor = theme["cursors"][role]
            self.assertEqual(cursor["hotspots"], [[n // 2] * 2 for n in theme["pixel_sizes"]])
            source = (build.ARTWORK / "Poise" / cursor["frames"][0]).read_text(encoding="utf-8")
            for width in (.5, .875, 1):
                with self.subTest(role=role, width=width):
                    root = ET.fromstring(PoiseOutline(width).apply(source))
                    body = root.find(f"{SVG}g")
                    self.assertEqual(body.get("transform"), "translate(16 16)")
                    for layer, inset in (("outline", 0), ("face", width)):
                        self.assertEqual(root.find(f".//*[@id='{layer}']").get("d"), resize_path(inset))
                        heads = [e for e in body.findall(f"{SVG}use")
                                 if e.get("{http://www.w3.org/1999/xlink}href") == "#" + layer]
                        self.assertEqual([e.get("transform") for e in heads],
                                         [f"rotate({a}) translate(0 -14.5)" for a in range(0, 360, 90)])
                    accent = body.find("./*[@id='accent']")
                    if role == "fleur":
                        self.assertEqual((accent.get("r"), accent.get("stroke-width")), ("3.25", "1.5"))
                        self.assertEqual((accent.get("fill"), accent.get("stroke")), ("none", "#ffb900"))
                    else:
                        self.assertEqual((accent.get("r"), accent.get("fill")), ("2.5", "#ffb900"))
                        for group, inset in zip(body.findall(f"{SVG}g"), (0, width), strict=True):
                            self.assertEqual(float(group.find(f"{SVG}circle").get("r")), 4.875 - inset)
                            self.assertEqual(float(group.find(f"{SVG}path").get("stroke-width")), 4 - 2 * inset)

    def test_four_way_pixels(self):
        inkscape = shutil.which(os.environ.get("INKSCAPE", "inkscape"))
        if not inkscape:
            self.skipTest("Inkscape is required for four-way raster verification")
        base = build.ARTWORK / "Poise"
        sizes = build.load_theme()["pixel_sizes"]
        with tempfile.TemporaryDirectory() as directory:
            render = build.InkscapeFrames(inkscape, base, Path(directory) / "four-way",
                                          dict.fromkeys(build.POISE_FOUR_WAY, sizes), outline=PoiseOutline(.875))
            for n in sizes:
                with self.subTest(size=n):
                    move = render(base / "fleur.svg", n)
                    scroll = render(base / "all-scroll.svg", n)
                    for image in (move, scroll):
                        tile = self.hotspot_tile(image)
                        for op in (Image.Transpose.ROTATE_90, Image.Transpose.FLIP_LEFT_RIGHT):
                            self.assertEqual(tile.tobytes(), tile.transpose(op).tobytes())
                    center = n // 2
                    self.assertEqual(move.getpixel((center, center))[3], 0)
                    self.assertEqual(scroll.getpixel((center, center)), (255, 185, 0, 255))
                    if n == 32:
                        # The 8 px circle bisects the fourth pixel on the centerline.
                        red, green, blue, alpha = move.getpixel((20, 16))
                        self.assertEqual((red, blue), (255, 0))
                        self.assertAlmostEqual(green, 185, delta=2)
                        self.assertAlmostEqual(alpha, 124, delta=2)
                        self.assertEqual(move.getpixel((21, 16))[3], 0)
                    # Beyond the end of the stems, all four tips coincide.
                    tip = (0, 0, n, n * 6 // 32)
                    self.assertEqual(move.crop(tip).tobytes(), scroll.crop(tip).tobytes())

    def test_crosshair_uses_inward_full_size_resize_heads(self):
        source = (build.ARTWORK / "Poise" / "crosshair.svg").read_text(encoding="utf-8")
        for width in (.5, .875, 1):
            with self.subTest(width=width):
                root = ET.fromstring(PoiseOutline(width).apply(source))
                group = root.find(f"{SVG}g")
                self.assertEqual(group.get("transform"), "translate(16 16)")
                self.assertEqual(len(group), 12)
                for layer, path in (("outline", resize_path(0)), ("face", resize_path(width)),
                                    ("accent", crosshair_accent_path(width))):
                    self.assertEqual(root.find(f".//*[@id='{layer}']").get("d"), path)
                    heads = [e for e in group.findall(f"{SVG}use")
                             if e.get("{http://www.w3.org/1999/xlink}href") == "#" + layer]
                    self.assertEqual([e.get("transform") for e in heads],
                                     [f"rotate({a}) translate(0 3.5)" for a in range(0, 360, 90)])

    def test_crosshair_accent_uses_the_upright_disc_inside_the_face(self):
        base = build.ARTWORK / "Poise"
        disc = ET.parse(base / "center_ptr.svg").find(".//*[@id='accent']")
        radius = float(disc.get("r"))
        # The 60° T2 head has a shorter tip than the 45° upright pointer.
        shortening = 3.225 * (1 / math.tan(math.pi / 8) - math.sqrt(3))
        cy = float(disc.get("cy")) - shortening
        source = (base / "crosshair.svg").read_text(encoding="utf-8")
        for width in (.5, .875, 1):
            with self.subTest(width=width):
                svg = ET.fromstring(PoiseOutline(width).apply(source))
                accent = svg.find(".//*[@id='accent']")
                self.assertEqual(accent.get("fill"), "#ffb900")
                self.assertIsNone(accent.get("stroke"))
                path = accent.get("d").split()
                x, y = map(float, path[9:11])
                self.assertAlmostEqual(math.hypot(x, y - cy), radius, places=9)
                self.assertAlmostEqual(math.hypot(x, y - (1.7 + 6.45 * math.sqrt(3))),
                                       4.75 + width, places=9)
                self.assertEqual(path[4:9], ["2.5", "2.5", "0", str(int(y > cy)), "1"])
                self.assertEqual(path[12:17], [str(4.75 + width)] * 2 + ["0", "0", "0"])
                self.assertEqual(path[1:3], path[17:19])
                self.assertEqual(float(path[1]), -x)

    def test_crosshair_hotspot_pixel_at_all_export_sizes(self):
        inkscape = shutil.which(os.environ.get("INKSCAPE", "inkscape"))
        if not inkscape:
            self.skipTest("Inkscape is required for crosshair raster verification")
        config = build.load_theme()
        name = "crosshair.svg"
        sizes = {33, 165}  # Odd canvases already have a central pixel.
        for platform in build.PLATFORMS:
            theme = build.edition_theme(config, "poise", platform=platform)
            plan = sorted(build.render_plan(theme, (platform,))[name])
            self.assertEqual(cursor_hotspots(theme, "crosshair", plan), [(n // 2, n // 2) for n in plan])
            sizes.update(plan)
        base = build.ARTWORK / "Poise"
        with tempfile.TemporaryDirectory() as directory:
            render = build.InkscapeFrames(inkscape, base, Path(directory) / "crosshair",
                                          {name: sizes}, outline=PoiseOutline(.875))
            vector = ET.parse(render.svg_sources[name])
            self.assertEqual(vector.find(f"{SVG}g").get("transform"), "translate(16 16)")
            for n in sorted(sizes):
                with self.subTest(size=n):
                    frame = render(base / name, n)
                    center = n // 2
                    pad = 1 - n % 2
                    self.assertEqual(frame.size, (n, n))
                    self.assertEqual(frame.getpixel((center, center))[3], 0)
                    self.assertGreater(frame.getbbox()[0], 0)
                    self.assertGreater(frame.getbbox()[1], 0)
                    tile = frame.crop((pad, pad, n, n))
                    for op in (Image.Transpose.ROTATE_90, Image.Transpose.FLIP_LEFT_RIGHT):
                        self.assertEqual(tile.tobytes(), tile.transpose(op).tobytes())
                    # Each circular segment is inside the notch, with the outline still exposed.
                    offset = round(9.75 * n / 32)
                    pixel = frame.getpixel((center, center + offset))
                    # On a small grid the sample can straddle the disc or notch.
                    # Bound its color by the covered part of the centerline.
                    axis = 3.5 + 1.7 + 6.45 * math.sqrt(3)
                    disc = axis - 4.75 * math.sqrt(3) / 2 - math.sqrt(2.5**2 - 2.375**2)
                    start = (disc - 2.5) * n / 32
                    end = (axis - 4.75 - .875) * n / 32
                    if start <= offset - .6 and end >= offset + .6:
                        self.assertEqual(pixel, (255, 185, 0, 255))
                    else:
                        covered = min(offset + .5, end) - max(offset - .5, start)
                        self.assertGreater(covered, .5)
                        self.assertEqual(pixel[3], 255)
                        for channel, accent in zip(pixel[:3], (255, 185, 0), strict=True):
                            self.assertLessEqual(abs(channel - accent), 255 * (1 - covered) + 16)
                    if n == 32:
                        self.assertIsNone(frame.getchannel("A").crop((13, 13, 20, 20)).getbbox())
                        self.assertGreaterEqual(frame.getpixel((16, 12))[3], 245)

    def test_edge_and_corner_contact_geometry(self):
        theme = build.edition_theme(build.load_theme(), "poise")
        for family in (build.POISE_SIDES, build.POISE_CORNERS):
            for name in family:
                with self.subTest(name=name):
                    cursor = theme["cursors"][Path(name).stem]
                    self.assertEqual(cursor["hotspots"], [[n // 2] * 2 for n in theme["pixel_sizes"]])
                    source = (build.ARTWORK / "Poise" / name).read_text(encoding="utf-8")
                    root = ET.fromstring(PoiseOutline(.875).apply(source))
                    self.assertEqual(root.find(".//*[@id='outline']").get("d"), resize_path(0))
                    self.assertEqual(root.find(".//*[@id='face']").get("d"), resize_path(.875))
                    head = root.find(".//{*}use")
                    x, y, angle = map(float, re.findall(r"-?[0-9.]+", head.get("transform")))
                    self.assertAlmostEqual(math.hypot(x - 16, y - 16), 4)
                    accent = root.find(".//*[@id='accent']")
                    if name.endswith("_side.svg"):
                        self.assertEqual((x, y, angle), (16, 20, 0))
                        self.assertEqual([accent.get(k) for k in ("x", "y", "width", "height", "rx")],
                                         ["9", "14.75", "14", "2.5", "1.25"])
                    else:
                        self.assertEqual((x, angle), (y, -45))
                        self.assertEqual(accent.get("stroke-width"), "2.5")
                        self.assertEqual(accent.get("stroke-linecap"), "round")
                        # The midline of the quarter circle passes through (16, 16).
                        a = 16 + 5.75 / math.sqrt(2)
                        b = a - 5.75
                        c = b + 11.5 / math.sqrt(2)
                        self.assertEqual(accent.get("d"), f"M {b:.10f} {c:.10f} V {a:.10f} "
                                         f"A 5.75 5.75 0 0 1 {a:.10f} {b:.10f} H {c:.10f}")

    def test_directional_pixels_and_hotspots(self):
        inkscape = shutil.which(os.environ.get("INKSCAPE", "inkscape"))
        if not inkscape:
            self.skipTest("Inkscape is required for edge raster verification")
        base = build.ARTWORK / "Poise"
        sizes = build.load_theme()["pixel_sizes"]
        plan = dict.fromkeys(build.POISE_EDGES, sizes)
        with tempfile.TemporaryDirectory() as directory:
            render = build.InkscapeFrames(inkscape, base, Path(directory) / "edges", plan,
                                          outline=PoiseOutline(.875))
            for n in sizes:
                for family in (build.POISE_SIDES, build.POISE_CORNERS):
                    with self.subTest(size=n, family=family):
                        frame = self.hotspot_tile(render(base / family[0], n))
                        mirror = (Image.Transpose.FLIP_TOP_BOTTOM if family[0] == "right_side.svg"
                                  else Image.Transpose.TRANSVERSE)
                        self.assertEqual(frame.tobytes(), frame.transpose(mirror).tobytes())
                        for name in family:
                            actual = render(base / name, n)
                            self.assertEqual(self.hotspot_tile(actual).tobytes(), frame.tobytes())
                            r, g, b, alpha = actual.getpixel((n // 2, n // 2))
                            self.assertEqual((r, g, b), (255, 185, 0))
                            self.assertGreaterEqual(alpha, 248)
                            frame = frame.transpose(Image.Transpose.ROTATE_90)

    def test_resize_pixels_at_shared_sizes(self):
        inkscape = shutil.which(os.environ.get("INKSCAPE", "inkscape"))
        if not inkscape:
            self.skipTest("Inkscape is required for resize raster verification")
        base = build.ARTWORK / "Poise"
        sizes = build.load_theme()["pixel_sizes"]
        plan = dict.fromkeys(build.POISE_RESIZE, sizes)
        with tempfile.TemporaryDirectory() as directory:
            render = build.InkscapeFrames(inkscape, base, Path(directory) / "pairs", plan,
                                          outline=PoiseOutline(.875))
            for n in sizes:
                with self.subTest(size=n):
                    frames = {name: self.hotspot_tile(render(base / name, n)) for name in plan}
                    c = (n - 1) // 2
                    for target, source in build.RESIZE_TURNS.items():
                        turned = frames[source].transpose(Image.Transpose.ROTATE_90)
                        self.assertEqual(turned.tobytes(), frames[target].tobytes())
                    for frame in frames.values():
                        self.assertEqual(frame.tobytes(), frame.transpose(Image.Transpose.ROTATE_180).tobytes())
                    horizontal = frames["size_hor.svg"]
                    diagonal = frames["size_fdiag.svg"]
                    self.assertEqual(diagonal.tobytes(), diagonal.transpose(Image.Transpose.TRANSPOSE).tobytes())
                    edge = (n - 1) * 27 // 64
                    dot = (edge, edge, n - 1 - edge, n - 1 - edge)
                    self.assertEqual(horizontal.crop(dot).tobytes(), diagonal.crop(dot).tobytes())
                    for image in (horizontal, frames["col-resize.svg"]):
                        self.assertEqual(image.getpixel((c, c)), (255, 185, 0, 255))
                        self.assertEqual(image.getpixel((edge - 1, c))[3], 0)
                    # Integrate the two antialiased edges across the bar at the hotspot.
                    bar = frames["col-resize.svg"].getchannel("A")
                    coverage = sum(bar.getpixel((x, c)) for x in range(edge, n - 1 - edge))
                    self.assertAlmostEqual(coverage / 255, 2.5 * n / 32, delta=1 / 255)
                    head = (0, 0, edge, n - 1)
                    self.assertEqual(horizontal.crop(head).tobytes(), frames["col-resize.svg"].crop(head).tobytes())
                    if n == 32:
                        self.assertEqual([horizontal.getpixel((x, c))[3] for x in (11, 12)], [0, 0])

    def test_diagonal_tip_contrast_at_centered_pixel(self):
        inkscape = shutil.which(os.environ.get("INKSCAPE", "inkscape"))
        if not inkscape:
            self.skipTest("Inkscape is required for diagonal pixel verification")
        base = build.ARTWORK / "Poise"
        plan = {"size_fdiag.svg": [32], "top_right_corner.svg": [32]}
        for variant in (self.palettes[0], self.palettes[3]):
            with self.subTest(palette=variant.name), tempfile.TemporaryDirectory() as directory:
                render = build.InkscapeFrames(inkscape, variant, Path(directory) / "tips", plan,
                                              outline=PoiseOutline(.875))
                # The new apex spans two opaque outline pixels and a partly covered outer pixel.
                for name, x, y, dx in (("size_fdiag.svg", 7, 7, 1), ("top_right_corner.svg", 13, 19, -1)):
                    frame = render(base / name, 32)
                    self.assertGreaterEqual(frame.getpixel((x, y))[3], 150)
                    flank = frame.getpixel((x + dx, y))
                    self.assertEqual(flank, frame.getpixel((x, y + 1)))
                    self.assertEqual(flank[3], 255)
                    self.assertGreater(abs(flank[0] - frame.getpixel((x + dx, y + 1))[0]), 150)

    def test_logo_discs_and_x_gap_at_xcursor_sizes(self):
        theme = build.edition_theme(build.load_theme(), "poise", platform="Linux")
        sizes = theme["pixel_sizes"]
        base = build.ARTWORK / "Poise"
        plan = {}
        for role in ("wayland-cursor", "x-cursor"):
            cursor = theme["cursors"][role]
            self.assertEqual(cursor["hotspots"], [[n // 2] * 2 for n in sizes])
            name, = cursor["frames"]
            face = ET.parse(base / name).find(".//*[@id='badge-face']")
            self.assertEqual(tuple(float(face.get(k)) for k in ("cx", "cy", "r")), (16, 16, 11))
            plan[name] = sizes

        inkscape = shutil.which(os.environ.get("INKSCAPE", "inkscape"))
        if not inkscape:
            self.skipTest("Inkscape is required for logo raster verification")
        with tempfile.TemporaryDirectory() as directory:
            render = build.InkscapeFrames(inkscape, base, Path(directory) / "logos", plan,
                                          outline=PoiseOutline(.875))
            for n in sizes:
                with self.subTest(size=n):
                    wayland, x = (render(base / name, n) for name in plan)
                    alpha = x.getchannel("A")
                    self.assertEqual(alpha.tobytes(), wayland.getchannel("A").tobytes())
                    self.assertEqual(alpha.tobytes(), alpha.transpose(Image.Transpose.FLIP_LEFT_RIGHT).tobytes())
                    self.assertEqual(x.tobytes(), x.transpose(Image.Transpose.ROTATE_180).tobytes())
                    # The amber disc has no blue, the white mark has 244. Check
                    # the slit through the center and the solid stroke beside it.
                    mid = n // 2
                    # On odd canvases the gap runs through the center pixel.
                    slit = x.getpixel((mid, mid if n % 2 else mid - 1))[2]
                    self.assertLess(slit, 48 if n >= 32 else 122)
                    stroke = 14 * n // 32
                    if n >= 32:
                        self.assertEqual(x.getpixel((stroke, stroke)), (248, 247, 244, 255))
                    else:
                        self.assertGreater(x.getpixel((stroke, stroke))[2], 220)

    def test_pirate_symmetry_and_tooth_gaps_at_xcursor_sizes(self):
        theme = build.edition_theme(build.load_theme(), "poise", platform="Linux")
        sizes = theme["pixel_sizes"]
        self.assertEqual(theme["cursors"]["pirate"]["hotspots"], [[n // 2] * 2 for n in sizes])
        inkscape = shutil.which(os.environ.get("INKSCAPE", "inkscape"))
        if not inkscape:
            self.skipTest("Inkscape is required for pirate raster verification")
        base = build.ARTWORK / "Poise"
        with tempfile.TemporaryDirectory() as directory:
            render = build.InkscapeFrames(inkscape, base, Path(directory) / "pirate",
                                          {"pirate.svg": sizes}, outline=PoiseOutline(.875))
            for n in sizes:
                with self.subTest(size=n):
                    image = render(base / "pirate.svg", n)
                    self.assertEqual(image.tobytes(), image.transpose(Image.Transpose.FLIP_LEFT_RIGHT).tobytes())
                    margin = 6 * n // 32
                    self.assertEqual(image.getbbox(), (margin, margin, n - margin, n - margin))
                    center = image.getpixel((n // 2, n // 2))
                    nose = image.getpixel((n // 2, 20 * n // 32))
                    if n >= 32:
                        self.assertEqual(center, (230, 50, 47, 255))
                        self.assertEqual(nose, (248, 247, 244, 255))
                    else:
                        # The eye and nose edges share pixels with the face below 32 px.
                        self.assertLess(center[1], 110)
                        self.assertGreater(nose[1], 170)
                    bottom = n - margin - 1
                    alpha = image.getchannel("A")
                    row = [alpha.getpixel((x, bottom)) for x in range(n)]
                    # At 40 px the jaw ends on a half pixel. Compare relative coverage.
                    threshold = max(row) * .6
                    teeth = sum(a < threshold <= b for a, b in zip(row, row[1:]))
                    if n == 16:
                        # At half scale both gaps are subpixel and meet in the last row.
                        self.assertEqual(teeth, 1)
                        self.assertTrue(0 < row[n // 2] < 255)
                    else:
                        self.assertEqual(teeth, 3)
                        self.assertLess(row[14 * n // 32], 80)

    def test_cell_outline_and_accent_anchors(self):
        theme = build.load_theme()
        for variant in build.edition_variants(theme, "poise"):
            base, _ = build.edition_artwork(theme, "poise")
            source = (base / "cell.svg").read_text(encoding="utf-8")
            if "accent" in variant:
                source = build.apply_palette(source, variant)
            for width in (0.5, 0.875, 1):
                with self.subTest(variant=variant["name"], width=width):
                    svg = ET.fromstring(PoiseOutline(width).apply(source))
                    outline = svg.find("./*[@id='outline']")
                    face = svg.find(".//*[@id='inside']/*[@id='face']")
                    self.assertEqual(" ".join(outline.get("d").split()), cell_path(0))
                    path = " ".join(face.get("d").split())
                    self.assertEqual(path, cell_path(width))
                    self.assertIn(f"18.3125 {13 + width:g} L 20.4494897428 {13 + width:g}", path)
                    self.assertEqual(path.count(f"A {4 - width:g} "), 4)
                    self.assertEqual(path.count(f"A {1.25 - width:g} "), 8)
                    self.assertEqual(path.count(f"A {0.3125 + width:g} "), 4)
                    accent = svg.find("./*[@clip-path='url(#inside)']/*[@id='accent']")
                    x, y, r = (float(accent.get(key)) for key in ("cx", "cy", "r"))
                    self.assertEqual((x - r, r), (15.5, 5.5))
                    self.assertGreater(y, 15.5)
                    self.assertAlmostEqual(math.hypot(x - 18.3125, y - 13 - width), r, places=9)

    def test_cell_center_and_raster_coverage(self):
        theme = build.edition_theme(build.load_theme(), "poise")
        cell = theme["cursors"]["cell"]
        self.assertEqual(cell["hotspot_32"], [15.5, 15.5])
        self.assertEqual(cell["hotspots"], [[15, 15], [19, 19], [23, 23], [31, 31]])
        inkscape = shutil.which(os.environ.get("INKSCAPE", "inkscape"))
        if not inkscape:
            self.skipTest("Inkscape is required for cell raster verification")
        base = build.ARTWORK / "Poise"
        sizes = sorted(set(theme["pixel_sizes"]) | set(theme["windows"]["static_sizes"]))
        with tempfile.TemporaryDirectory() as directory:
            render = build.InkscapeFrames(inkscape, base, Path(directory) / "cell",
                                          {"cell.svg": sizes}, outline=PoiseOutline(.875))
            vector = ET.parse(render.svg_sources["cell.svg"])
            self.assertEqual(vector.getroot().get("viewBox"), "0 0 32 32")
            for n in sizes:
                with self.subTest(size=n):
                    image = render(base / "cell.svg", n)
                    alpha = image.getchannel("A")
                    center = int(15.5 * n / 32)
                    self.assertEqual(cursor_hotspots(theme, "cell", [n]), [(center, center)])
                    left, top, right, bottom = alpha.getbbox()
                    self.assertEqual(left + right, 2 * center + 1)
                    self.assertEqual(top + bottom, 2 * center + 1)
                    # Only the silhouette is symmetric. The accent follows the lower right arm.
                    tile = alpha.crop((left, top, right, bottom))
                    for op in (Image.Transpose.TRANSPOSE, Image.Transpose.FLIP_LEFT_RIGHT,
                               Image.Transpose.FLIP_TOP_BOTTOM):
                        self.assertLessEqual(ImageChops.difference(tile, tile.transpose(op)).getextrema()[1], 2)
                    self.assertEqual(image.getpixel((center, center)), (248, 247, 244, 255))
                    if n == 32:
                        self.assertEqual(alpha.getbbox(), (9, 9, 22, 22))
                        self.assertEqual(image.getpixel((19, 15)), (255, 185, 0, 255))

    def test_hand_contours_match_across_palettes_and_badges_and_share_the_wrist(self):
        root = build.ARTWORK / "Poise"
        for roles in (
            ("pointer", "pointer-pin", "pointer-person"),
            ("openhand",),
            ("dnd-move", "dnd-no-drop"),
        ):
            plain = ET.parse(root / f"{roles[0]}.svg")
            for base in self.palettes:
                for role in roles:
                    with self.subTest(base=base, role=role):
                        svg = ET.parse(base / f"{role}.svg")
                        for part in ("outline", "face"):
                            query = f".//*[@id='{part}']"
                            self.assertEqual(svg.find(query).get("d").split(), plain.find(query).get("d").split())
                        self.assertIn("20.5 24 L 14 24", " ".join(svg.find(".//*[@id='outline']").get("d").split()))

    def test_open_and_closed_crowns_and_wrist_are_concentric(self):
        # Recover each circular crown from its chord and SVG arc flags.
        def arcs(role, part):
            path = ET.parse(build.ARTWORK / "Poise" / f"{role}.svg").find(f".//*[@id='{part}']")
            result = []
            for segment in re.findall(r"[MLACZ][^MLACZ]*", path.get("d")):
                if segment[0] == "Z":
                    break
                args = list(map(float, segment[1:].split()))
                end = complex(*args[-2:])
                if segment[0] == "A":
                    r, ry, rotation, large, sweep = args[:5]
                    self.assertEqual((ry, rotation), (r, 0))
                    chord = end - start
                    rise = math.sqrt(r**2 - abs(chord)**2 / 4)
                    sign = 1 if large != sweep else -1
                    center = (start + end) / 2 + sign * 1j * chord / abs(chord) * rise
                    result.append((center, r, start, end))
                start = end
            return result

        crowns = {}
        for role in ("openhand", "dnd-move"):
            outer = [arc for arc in arcs(role, "outline") if 1.9 < arc[1] < 2.1]
            inner = [arc for arc in arcs(role, "face") if 1 < arc[1] < 1.2]
            self.assertEqual((len(outer), len(inner)), (4, 8))
            for i, (center, radius, _, _) in enumerate(outer):
                for c, r, _, _ in inner[2*i:2*i+2]:
                    self.assertLess(abs(center - c), 1e-7)
                    self.assertAlmostEqual(radius - r, .875)
            crowns[role] = inner[::2]
        # The closed hand keeps the open hand's finger widths to 0.001 px.
        centers = (12.017481703 + 12.048713j, 15 + 11.1j, 18 + 11.46j, 20.955528053 + 12.975980679j)
        for palm, fist, expected, angle in zip(crowns["openhand"], crowns["dnd-move"], centers,
                                               (-4, 0, 4.5, 10.5), strict=True):
            normal = complex(math.cos(math.radians(angle)), math.sin(math.radians(angle)))
            self.assertLess(abs(palm[2] - palm[0] + normal * palm[1]), 1e-7)
            self.assertLess(abs(palm[3] - palm[0] + 1j * normal * palm[1]), 1e-7)
            self.assertLess(abs(fist[0] - expected), 1e-7)
            self.assertLess(abs(fist[3] - fist[0] + 1j * fist[1]), 1e-7)
            self.assertAlmostEqual(2 * palm[1], 2 * fist[1], delta=.001)

        # The thumb crease follows the wrist in the path. Each tip uses two quarter arcs.
        tips = [a for a in arcs("dnd-move", "face") if a[1] == .045]
        self.assertEqual(len(tips), 8)
        for left, right in zip(tips[::2], tips[1::2]):
            self.assertLess(abs(left[0] - right[0]), 1e-7)
            self.assertLess(abs(left[2] - left[0] + .045), 1e-7)
            self.assertLess(abs(left[3] - left[0] - .045j), 1e-7)
            self.assertLess(abs(right[3] - right[0] - .045), 1e-7)

        for part, radius in (("outline", 39.453789561), ("face", 38.578789561)):
            contour = arcs("dnd-move", part)
            index, = (i for i, arc in enumerate(contour) if arc[1] > 30)
            finger, wall, wrist = contour[index-1:index+2]
            self.assertAlmostEqual(wall[1], radius)
            self.assertLess(abs(wall[0] - complex(-16.532280829, 12.975980679)), 1e-7)
            self.assertAlmostEqual(wall[2].imag, wall[0].imag)
            self.assertAlmostEqual(wrist[3].real, wrist[0].real)
            for a, b in ((finger, wall), (wall, wrist)):
                self.assertLess(abs((a[3] - a[0]) / a[1] - (b[2] - b[0]) / b[1]), 1e-7)

    def test_counting_hands_preserve_raised_fingers_and_folded_knuckles(self):
        def contour(role, part):
            tree = ET.parse(build.ARTWORK / "Poise" / f"{role}.svg")
            path = tree.find(f".//*[@id='{part}']").get("d")
            return [cmd.split() for cmd in re.findall(r"[MLACZ][^MLACZ]*", path)]

        palm = contour("openhand", "face")
        fist = contour("dnd-move", "outline")
        thumb = contour("counting-1", "face")[-6:]
        for count, role in enumerate(COUNTING_POSES, 1):
            with self.subTest(role=role):
                face = contour(role, "face")
                outline = contour(role, "outline")
                # Each open finger has two sides and two cap arcs, followed by
                # a crease. Only the last crease can meet a folded knuckle.
                stop = 5 * count - 1
                self.assertEqual(face[:stop], palm[:stop])
                self.assertEqual(face[-6:], thumb)
                # The closing edge of the raised index must be collinear
                # with its open counterpart, even with the thumb tucked in.
                tip = complex(*map(float, face[0][-2:]))
                side = complex(*map(float, face[-2][-2:])) - tip
                reference = complex(*map(float, palm[-2][-2:])) - tip
                self.assertAlmostEqual((side / reference).imag, 0)
                self.assertGreater((side / reference).real, 0)
                if count < 4:
                    # The remaining outer arcs and wrist belong to the fist.
                    tail = fist[2 * count + 1:-1]
                    self.assertEqual(outline[-len(tail)-2:-2], tail)
                else:
                    self.assertEqual(outline[:12], contour("openhand", "outline")[:12])

    def test_light_and_dark_hand_silhouettes_match_at_every_size(self):
        inkscape = shutil.which(os.environ.get("INKSCAPE", "inkscape"))
        if not inkscape:
            self.skipTest("Inkscape is required for hand raster verification")
        root = build.ARTWORK / "Poise"
        theme = build.load_theme()
        sizes = sorted(set(theme["windows"]["static_sizes"]) | set(theme["pixel_sizes"]))
        roles = ("pointer", "openhand", "dnd-move", "pointer-pin", "pointer-person", "dnd-no-drop", *COUNTING_POSES)
        plan = {f"{role}.svg": sizes for role in roles}
        outline = PoiseOutline(theme["editions"]["poise"]["outline_width"])
        with tempfile.TemporaryDirectory() as directory:
            light, dark = (
                build.InkscapeFrames(inkscape, root, Path(directory) / variant["id"], plan, variant=variant, outline=outline)
                for variant in build.edition_variants(theme, "poise")[:2]
            )
            for role in roles:
                for size in sizes:
                    with self.subTest(role=role, size=size):
                        path = Path(f"{role}.svg")
                        actual = light(path, size)
                        alpha = actual.getchannel("A")
                        self.assertIsNotNone(alpha.getbbox())
                        self.assertEqual(alpha.tobytes(), dark(path, size).getchannel("A").tobytes())
                        if size == 32 and role in ("dnd-move", "dnd-no-drop"):
                            # A crease must retain at least a quarter of the face/outline contrast
                            # against both adjacent fingers, even after antialiasing.
                            red = actual.getchannel("R")
                            for x in (13, 16, 19):
                                neighbors = min(red.getpixel((x + dx, 12)) for dx in (-1, 1))
                                self.assertGreaterEqual(neighbors - red.getpixel((x, 12)), (248 - 24) // 4)

    def test_only_plain_hands_have_the_shared_theme_sector(self):
        theme = build.load_theme()
        for variant in build.edition_variants(theme, "poise"):
            base, _ = build.edition_artwork(theme, "poise")
            badge = ET.parse(base / "pointer-person.svg").find(".//*[@id='badge-face']")
            accent = variant.get("accent", badge.get("fill")).lower()
            for role in ("pointer", "openhand", "dnd-move", "pointer-pin", "pointer-person", "dnd-no-drop", *COUNTING_POSES):
                with self.subTest(variant=variant["name"], role=role):
                    art = (base / f"{role}.svg").read_text(encoding="utf-8")
                    if "accent" in variant:
                        art = build.apply_palette(art, variant)
                    hand = ET.fromstring(art)
                    if role in ("pointer-pin", "pointer-person", "dnd-no-drop"):
                        self.assertIsNone(hand.find(".//*[@id='accent']"))
                        self.assertIsNone(hand.find(f".//{SVG}mask"))
                        continue
                    layer = hand.find("./*[@mask='url(#palm)']")
                    circle, = layer.iter(SVG + "circle")
                    self.assertEqual(circle.attrib, {"id": "accent", "cx": "23", "cy": "23",
                                                     "r": "7.25", "fill": accent})
                    face, = hand.find(".//*[@id='palm']").iter(SVG + "path")
                    self.assertEqual(face.get("data-poise-outline"), "hand")
                    self.assertEqual(face.get("transform"), hand.find(SVG + "path").get("transform"))

    def test_hand_sector_only_recolors_the_face_inside_the_circle(self):
        inkscape = shutil.which(os.environ.get("INKSCAPE", "inkscape"))
        if not inkscape:
            self.skipTest("Inkscape is required for sector verification")
        theme = build.load_theme()
        sizes = sorted(set(theme["windows"]["static_sizes"]) | set(theme["pixel_sizes"]))
        base = build.ARTWORK / "Poise"
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            outline = PoiseOutline(theme["editions"]["poise"]["outline_width"])
            roles = ("openhand", "pointer", "dnd-move")
            samples = {}
            for role in roles:
                hand = ET.parse(base / f"{role}.svg").getroot()
                samples[f"{role}.svg"] = ET.tostring(hand, encoding="unicode")
                layer = hand.find("./*[@mask='url(#palm)']")
                circle = layer.find(SVG + "circle")
                layer.remove(circle)
                samples[f"{role}-plain.svg"] = ET.tostring(hand, encoding="unicode")
                layer.find(SVG + "rect").set("fill", circle.get("fill"))
                samples[f"{role}-solid.svg"] = ET.tostring(hand, encoding="unicode")
            render = build.InkscapeFrames(inkscape, base, work / "renders", dict.fromkeys(samples, sizes),
                                          generated=samples, outline=outline)
            for size in sizes:
                # Compare only whole pixels on either side of the antialiased circular edge.
                scale = size / 32
                distances = [math.hypot(x + .5 - 23 * scale, y + .5 - 23 * scale)
                             for y in range(size) for x in range(size)]
                for role in roles:
                    with self.subTest(role=role, size=size):
                        actual = render(Path(f"{role}.svg"), size)
                        plain = render(Path(f"{role}-plain.svg"), size)
                        solid = render(Path(f"{role}-solid.svg"), size)
                        self.assertEqual(actual.getchannel("A").tobytes(), plain.getchannel("A").tobytes())
                        self.assertNotEqual(actual.tobytes(), plain.tobytes())
                        for reference, sign in ((plain, 1), (solid, -1)):
                            delta = ImageChops.difference(actual, reference).convert("RGB")
                            mask = Image.new("L", actual.size)
                            mask.putdata([255 if sign * (d - 7.25 * scale) > math.sqrt(.5) else 0 for d in distances])
                            self.assertIsNone(Image.composite(delta, Image.new("RGB", actual.size), mask).getbbox())

    def test_closed_finger_faces_keep_a_visible_border_at_the_shoulders(self):
        inkscape = shutil.which(os.environ.get("INKSCAPE", "inkscape"))
        if not inkscape:
            self.skipTest("Inkscape is required for finger outline verification")
        artwork = build.ARTWORK / "Poise"
        roles = ("dnd-move.svg", "dnd-no-drop.svg")
        size = 256
        scale = size // 32
        default_width = build.load_theme()["editions"]["poise"]["outline_width"]
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            for width in (0.5, default_width):
                outline = PoiseOutline(width)
                render = build.InkscapeFrames(inkscape, artwork, work / f"render-{width}",
                                              dict.fromkeys(roles, [size]), outline=outline)
                for role in roles:
                    with self.subTest(width=width, role=role):
                        image = render(Path(role), size)
                        alpha = image.getchannel("A").point(lambda a: 255 if a >= 128 else 0)
                        face = ImageChops.multiply(image.getchannel("R"), alpha).point(lambda r: 255 if r > 136 else 0)
                        caps = (0, 0, size, 12 * scale)
                        self.assertIsNotNone(face.crop(caps).getbbox())
                        # Measure in a disk so diagonal and horizontal shoulders get the same clearance.
                        clearance = 2 * width * scale / 3
                        offsets = range(-math.floor(clearance), math.floor(clearance) + 1)
                        for dx in offsets:
                            for dy in offsets:
                                if math.hypot(dx, dy) <= clearance:
                                    inside = ImageChops.offset(alpha, dx, dy)
                                    self.assertIsNone(ImageChops.subtract(face, inside).crop(caps).getbbox())

    def test_prohibition_sectors_are_opaque_off_white_even_over_the_closed_hand(self):
        inkscape = shutil.which(os.environ.get("INKSCAPE", "inkscape"))
        if not inkscape:
            self.skipTest("Inkscape is required for prohibition fill verification")
        theme = build.load_theme()
        bases = self.palettes
        badge = (23, 23, 13)
        cases = {
            "not-allowed": (16, 16, 22),
            "no-drop": badge,
            "dnd-no-drop": badge,
        }
        sizes = theme["pixel_sizes"]
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            generated = {}
            samples = []
            for width in (0.5, theme["editions"]["poise"]["outline_width"], 1):
                outline = PoiseOutline(width)
                for base in sorted(bases):
                    for role in cases:
                        name = f"{base.name}-{role}-{width}.svg"
                        generated[name] = outline.apply((base / f"{role}.svg").read_text(encoding="utf-8"))
                        samples.append((name, role))
            render = build.InkscapeFrames(
                inkscape, work, work / "rendered", dict.fromkeys(generated, sizes), generated=generated,
            )
            for name, role in samples:
                cx, cy, diameter = cases[role]
                radius = diameter / 2
                stroke = 2.25 * diameter / 13
                pixel_radius = math.sqrt(0.5)
                for size in sizes:
                    with self.subTest(artwork=name, size=size):
                        scale = size / 32
                        x_center, y_center = cx * scale, cy * scale
                        inner_radius = (radius - stroke) * scale - pixel_radius
                        diagonal_clearance = (stroke * scale / 2 + pixel_radius) * math.sqrt(2)
                        image = render(Path(name), size)
                        # Sample full pixel squares away from the antialiased ring and slash.
                        for direction in (-1, 1):
                            colors = {
                                image.getpixel((x, y))
                                for x in range(size)
                                for y in range(size)
                                if math.hypot(x + 0.5 - x_center, y + 0.5 - y_center) < inner_radius
                                and direction * (x + y + 1 - x_center - y_center) > diagonal_clearance
                            }
                            self.assertEqual(colors, {(248, 247, 244, 255)}, f"sector {direction}")

    def test_width_stays_within_the_supported_layered_geometry_range(self):
        for width in (0.499, 1.001, float("nan"), True):
            with self.subTest(width=width), self.assertRaisesRegex(ValueError, "between 0.5 and 1 px"):
                PoiseOutline(width)

    def test_prohibition_overlays_the_complete_hand(self):
        for base in self.palettes:
            svg = ET.parse(base / "dnd-no-drop.svg").getroot()
            self.assertEqual([layer.get("id") for layer in svg], ["hand", "badge"])
            self.assertIsNone(svg.find(".//*[@clip-path]"))
            hand = svg[0]
            self.assertEqual([path.get("id") for path in hand], ["outline", "face"])

    def test_hand_placement_and_grab_hotspots(self):
        manifest = build.load_theme()
        for base in self.palettes:
            theme = build.edition_theme(manifest, "poise")
            for role in ("openhand", "dnd-move", "dnd-no-drop"):
                with self.subTest(base=base, role=role):
                    cursor = theme["cursors"][role]
                    self.assertEqual(cursor["hotspot_32"], [16, 16])
                    self.assertEqual(cursor["hotspots"], [[n // 2, n // 2] for n in theme["pixel_sizes"]])

    def test_hand_silhouettes_keep_their_wrist_and_palm_sections(self):
        inkscape = shutil.which(os.environ.get("INKSCAPE", "inkscape"))
        if not inkscape:
            self.skipTest("Inkscape is required for hand placement verification")
        artwork = build.ARTWORK / "Poise"
        theme = build.edition_theme(build.load_theme(), "poise")
        scale = 32
        size = 32 * scale
        # The badge obscures the right edge, so measure each plain silhouette.
        names = ("openhand.svg", "pointer.svg", "dnd-move.svg")
        with tempfile.TemporaryDirectory() as directory:
            render = build.InkscapeFrames(inkscape, artwork, Path(directory) / "hands",
                                          dict.fromkeys(names, [size]))
            for name, midpoint in zip(names, (15.0718, 14.9804, 15.0691)):
                with self.subTest(name=name):
                    alpha = render(Path(name), size).getchannel("A").point(lambda a: 255 if a >= 128 else 0)
                    _, top, _, bottom = alpha.getbbox()
                    self.assertEqual(bottom, 24 * scale)
                    y = 18 * scale
                    left, _, right, _ = alpha.crop((0, y - 1, size, y + 1)).getbbox()
                    self.assertAlmostEqual((left + right) / (2 * scale), midpoint, delta=1 / scale)
                    if name == "pointer.svg":
                        x, y = theme["cursors"]["pointer"]["hotspot_32"]
                        left, _, right, _ = alpha.crop((0, top, size, top + 2)).getbbox()
                        self.assertAlmostEqual((left + right) / (2 * scale), x, delta=1 / scale)
                        self.assertEqual(top + scale, y * scale)

    def test_arrow_follows_the_approved_tangencies(self):
        # Independent points on the approved default arrow in canvas coordinates.
        expected = [(2, 4.0625), (2, 18.9375), (5.7366881, 20.1420748),
                    (8.3134797, 16.5606999), (9.8941654, 15.9059584),
                    (14.2486466, 16.6163061), (16.0391211, 13.1223056),
                    (5.5209077, 2.6040923), (2, 4.0625)]
        source = ET.parse(build.ARTWORK / "Poise/default.svg")
        self.assertEqual(source.find(".//*[@id='body']").get("d"), arrow_path(0))
        self.assertEqual(source.find(".//*[@id='face']").get("d"), arrow_path(1))
        for inset in (0, 0.5, 0.875, 1):
            path = arrow_path(inset).split()
            points = []
            for i, command in enumerate(path):
                if command in ("M", "L", "A"):
                    start = i + (6 if command == "A" else 1)
                    points.append(complex(*map(float, path[start:start + 2])))
            self.assertEqual(len(points), len(expected))
            for point, (x, y) in zip(points, expected, strict=True):
                canvas = point * complex(math.cos(math.pi / 8), -math.sin(math.pi / 8)) + (4.0625 + 4.0625j)
                self.assertAlmostEqual(abs(canvas - complex(x, y)), inset, delta=1e-7)

    def test_arrow_rasters_align_with_the_tip_and_stay_clear_of_badges(self):
        inkscape = shutil.which(os.environ.get("INKSCAPE", "inkscape"))
        if not inkscape:
            self.skipTest("Inkscape is required for cursor placement verification")
        theme = build.edition_theme(build.load_theme(), "poise")
        artwork = build.ARTWORK / "Poise"
        sizes = sorted(set(cursor_sizes(theme, "default")) | {32, 40, 48, 64, 96, 128})
        roles = ("default", "right_ptr", "center_ptr", "help", "alias", "context-menu", "copy", "no-drop", "poof")
        with tempfile.TemporaryDirectory() as directory:
            render = build.InkscapeFrames(inkscape, artwork, Path(directory) / "frames",
                                          {role + ".svg": sizes for role in roles}, outline=PoiseOutline(.875))
            for role in roles:
                for size, (x, y) in zip(sizes, cursor_hotspots(theme, role, sizes), strict=True):
                    with self.subTest(role=role, size=size):
                        image = render(Path(role + ".svg"), size)
                        if role == "center_ptr":
                            self.assertEqual(x, size // 2)
                            self.assertEqual(y, next(i for i in range(size) if image.getpixel((x, i))[3] >= 128))
                            tile = self.hotspot_tile(image)
                            self.assertEqual(tile.tobytes(), tile.transpose(Image.Transpose.FLIP_LEFT_RIGHT).tobytes())
                            continue
                        self.assertEqual(image.getpixel((x, y))[3], 255)
                        if role == "right_ptr":
                            image = image.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
                        left, top, _, _ = image.getchannel("A").point(lambda a: 255 if a >= 128 else 0).getbbox()
                        self.assertAlmostEqual(left, size / 16, delta=.5)
                        self.assertAlmostEqual(top, size / 16, delta=.5)
                        if role not in ("default", "right_ptr"):
                            plain = render(Path("default.svg"), size)
                            change = ImageChops.difference(plain, image).getchannel("A")
                            self.assertIsNone(ImageChops.multiply(plain.getchannel("A"), change).getbbox())

    def test_progress_reuses_the_exact_pointer_pixels_and_keeps_a_complete_svg(self):
        inkscape = shutil.which(os.environ.get("INKSCAPE", "inkscape"))
        if not inkscape:
            self.skipTest("Inkscape is required for animation frame comparison")
        theme = build.load_theme()
        variant = build.edition_variants(theme, "poise")[0]
        artwork, _ = build.edition_artwork(theme, "poise")
        config = build.edition_theme(theme, "poise")
        generated = build.animation_sources(theme["editions"]["poise"]["loader"], [config], variant, artwork)
        names = config["cursors"]["progress"]["frames"]
        plan = {names[i]: [32, 48, 64] for i in (0, 32, 64, 128)}
        with tempfile.TemporaryDirectory() as directory:
            render = build.InkscapeFrames(inkscape, artwork, Path(directory) / "progress", plan,
                                          outline=PoiseOutline(.875), generated=generated)
            for name, sizes in plan.items():
                svg = ET.parse(render.svg_sources[name])
                self.assertIsNotNone(svg.find("./*[@id='arrow']"))
                self.assertIsNotNone(svg.find("./*[@id='spinner']"))
                for size in sizes:
                    pointer = render(Path("default.svg"), size)
                    frame = render(Path(name), size)
                    diff = ImageChops.difference(pointer, frame)
                    mask = pointer.getchannel("A").point(lambda a: 255 if a else 0)
                    self.assertIsNotNone(diff.getbbox())
                    for channel in diff.split():
                        self.assertIsNone(ImageChops.multiply(channel, mask).getbbox())

    def test_build_exports_the_selected_width_and_preserves_fixed_geometry(self):
        inkscape = shutil.which(os.environ.get("INKSCAPE", "inkscape"))
        if not inkscape:
            self.skipTest("Inkscape is required for SVG package verification")
        theme = build.load_theme()
        amber = next(v for v in build.edition_variants(theme, "poise") if v["id"] == "poise_amber")
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            with patch.object(build, "edition_variants", return_value=[amber]):
                for width in (1, 0.875):
                    build.build_distributions(
                        "0.0.0", output / str(width), ("Linux",), inkscape, ["poise"],
                        poise_outline_width=width,
                        poise_linux_sizes=[24],
                    )

            def cursor(width, role):
                archive = output / str(width) / "Poise" / "Poise_Linux_0.0.0.tar.gz"
                with tarfile.open(archive, "r:gz") as package:
                    credits = package.extractfile("Poise-Amber/Credits.txt").read().decode()
                    self.assertEqual(credits.splitlines(), ["Poise Cursor 0.0.0", "", "By Constantine Travkin."])
                    notice = package.extractfile("Poise-Amber/NOTICE").read().decode()
                    self.assertIn("Inspired by Future Cursors by yeyushengfan258", notice)
                    self.assertIn("Lucide", notice)
                    self.assertNotIn("Capitaine", notice)
                    self.assertNotIn("Derived", notice)
                    root = f"Poise-Amber/cursors_scalable/{role}"
                    svg = package.extractfile(f"{root}/{role}.svg").read()
                    metadata = package.extractfile(f"{root}/metadata.json").read()
                self.assertNotIn(b"data-poise-", svg)
                return ET.fromstring(svg), metadata

            original_arrow, original_metadata = cursor(1, "default")
            narrower_arrow, narrower_metadata = cursor(0.875, "default")
            self.assertEqual(original_metadata, narrower_metadata)
            arrow_entry, = json.loads(narrower_metadata)
            self.assertEqual((arrow_entry["hotspot_x"], arrow_entry["hotspot_y"]), (4, 4))
            self.assertEqual(narrower_arrow.find(".//*[@id='arrow']").get("transform"),
                             "translate(4.0625 4.0625) rotate(-22.5) translate(-14 -7)")
            for pointer in (original_arrow, narrower_arrow):
                accent, = pointer.iter(f"{SVG}circle")
                self.assertEqual(accent.attrib,
                                 {"id": "accent-face", "cx": "0", "cy": "13.74270804611",
                                  "r": "4", "fill": amber["accent"]})

            original, original_metadata = cursor(1, "context-menu")
            narrower, narrower_metadata = cursor(0.875, "context-menu")
            self.assertEqual(original_metadata, narrower_metadata)
            self.assertEqual(narrower.find(".//*[@id='body']").attrib,
                             original.find(".//*[@id='body']").attrib)
            for svg, width in ((narrower, .875), (original, 1)):
                self.assertEqual(svg.find(".//*[@id='face']").get("d"), arrow_path(width))
            self.assertEqual([el.get("r") for el in narrower.find(".//*[@id='badge']").iter(f"{SVG}circle")],
                             ["6.5"])
            bars = narrower.find(".//*[@id='menu-bars']")
            self.assertEqual(bars.get("stroke-width"), "1.25")
            self.assertEqual(bars.get("transform"), "translate(0 .1875)")
            self.assertEqual(bars.attrib, original.find(".//*[@id='menu-bars']").attrib)

            original_warning, _ = cursor(1, "no-drop")
            narrower_warning, _ = cursor(0.875, "no-drop")
            self.assertEqual(ET.tostring(original_warning[-1]), ET.tostring(narrower_warning[-1]))

            original_crosshair, original_metadata = cursor(1, "crosshair")
            narrower_crosshair, narrower_metadata = cursor(0.875, "crosshair")
            self.assertEqual(original_metadata, narrower_metadata)
            entry, = json.loads(narrower_metadata)
            self.assertEqual((entry["hotspot_x"], entry["hotspot_y"]), (16, 16))
            for svg, width in ((original_crosshair, 1), (narrower_crosshair, .875)):
                self.assertEqual(svg.find(f"{SVG}g").get("transform"), "translate(16 16)")
                self.assertEqual(svg.find(".//*[@id='outline']").get("d"), resize_path(0))
                self.assertEqual(svg.find(".//*[@id='face']").get("d"), resize_path(width))
                self.assertEqual(svg.find(".//*[@id='accent']").get("d"), crosshair_accent_path(width))
                self.assertEqual(svg.find(".//*[@id='face']").get("fill"), "#f8f7f4")

            for role in ("zoom-in", "zoom-out"):
                for width in (1, 0.875):
                    zoom, metadata = cursor(width, role)
                    entry, = json.loads(metadata)
                    for key in ("hotspot_x", "hotspot_y"):
                        self.assertAlmostEqual(entry[key], 16 - (15 / math.sqrt(2) + 2.5 - 8) / 2)
                    self.assertEqual(float(zoom.find(".//*[@id='lens']").get("r")), 8 - width)
                    handle = zoom.find(".//*[@id='handle']")
                    self.assertEqual(float(handle.get("width")), 17.5 - width)
                    self.assertEqual(float(handle.get("rx")), 2.5 - width)
                    accent = zoom.find(".//*[@id='accent']")
                    end = float(handle.get("width")) - float(handle.get("rx"))
                    self.assertAlmostEqual(end, 15)
                    dx = float(accent.get("cx")) - end
                    dy = float(accent.get("cy"))
                    self.assertAlmostEqual(math.degrees(math.atan2(dy, dx)), 45)
                    depth = float(handle.get("rx")) + float(accent.get("r")) - math.hypot(dx, dy)
                    self.assertAlmostEqual(depth, 3.5)

            for role in ("pointer", "openhand", "dnd-move"):
                with self.subTest(role=role):
                    original_hand, original_metadata = cursor(1, role)
                    narrower_hand, narrower_metadata = cursor(0.875, role)
                    self.assertEqual(original_metadata, narrower_metadata)
                    original_outer, original_face = list(original_hand.iter(f"{SVG}path"))
                    outer, face = list(narrower_hand.iter(f"{SVG}path"))
                    self.assertEqual(outer.attrib, original_outer.attrib)
                    self.assertEqual(face.get("d"), original_face.get("d"))
                    self.assertEqual(original_face.get("stroke-width"), "0.25")
                    self.assertIsNone(face.get("stroke"))

            tip = 16 - ((27.5 - 2.5 - 0.85) / math.sqrt(2) + 2.5 - 0.85) / 2
            original_tool, original_metadata = cursor(1, "color-picker")
            narrower_tool, metadata = cursor(0.875, "color-picker")
            self.assertEqual(metadata, original_metadata)
            entry, = json.loads(metadata)
            self.assertAlmostEqual(entry["hotspot_x"], tip)
            self.assertAlmostEqual(entry["hotspot_y"], 32 - tip)
            for name in ("contour", "outline", "face"):
                key = f".//*[@id='{name}']"
                self.assertEqual(original_tool.find(key).attrib, narrower_tool.find(key).attrib)
            self.assertEqual(narrower_tool.find(".//*[@id='scale']").get("stroke-width"), "0.875")

            for width in (1, 0.875):
                pencil, metadata = cursor(width, "pencil")
                entry, = json.loads(metadata)
                self.assertAlmostEqual(entry["hotspot_x"], tip)
                self.assertAlmostEqual(entry["hotspot_y"], 32 - tip)
                face = pencil.find(".//*[@id='face']").get("d")
                self.assertIn(f"A {2.5-width} {2.5-width} ", face)
                accent = pencil.find(".//*[@id='accent']")
                self.assertEqual(accent.get("clip-path"), "url(#inside)")
                self.assertEqual(float(accent.get("r")), 7)
                u = float(accent.get("cx")) - 25
                v = float(accent.get("cy"))
                angle = math.radians(-75)
                self.assertAlmostEqual(u * math.cos(angle) + v * math.sin(angle), 2.5 - width + 7 - 3.4)
                self.assertAlmostEqual(v * math.cos(angle) - u * math.sin(angle), 0.9)

            original_pen, original_metadata = cursor(1, "draft")
            narrower_pen, narrower_metadata = cursor(0.875, "draft")
            self.assertEqual(original_metadata, narrower_metadata)
            pen_entry, = json.loads(narrower_metadata)
            self.assertAlmostEqual(pen_entry["hotspot_x"], tip)
            self.assertAlmostEqual(pen_entry["hotspot_y"], 32 - tip)
            for name in ("contour", "outline", "hole", "slit"):
                key = f".//*[@id='{name}']"
                self.assertEqual(original_pen.find(key).attrib, narrower_pen.find(key).attrib)

            for role in ("text", "vertical-text"):
                with self.subTest(role=role):
                    original_text, original_metadata = cursor(1, role)
                    text_cursor, narrower_metadata = cursor(0.875, role)
                    self.assertEqual(original_metadata, narrower_metadata)
                    entry, = json.loads(narrower_metadata)
                    self.assertEqual((entry["hotspot_x"], entry["hotspot_y"]), (16, 16))
                    for root, width in ((original_text, 1), (text_cursor, 0.875)):
                        outer = float(root.find(".//*[@id='outline']").get("stroke-width"))
                        inner = float(root.find(".//*[@id='inner-edge']").get("stroke-width"))
                        self.assertEqual(outer, width)
                        self.assertAlmostEqual(1.25 * (outer + inner) / 2, width)

    def test_poof_badge_keeps_alert_colors(self):
        for art in self.palettes:
            poof = ET.parse(art / "poof.svg")
            self.assertEqual(poof.find(".//*[@id='badge-face']").get("fill"), "#e6322f")
            self.assertEqual(poof.find(".//*[@id='cross']").get("stroke"), "#f8f7f4")

    def test_camera_shoulder_flash_and_lens(self):
        for art in self.palettes:
            source = (art / "camera.svg").read_text(encoding="utf-8")
            badge = ET.parse(art / "copy.svg").find(".//*[@id='badge-face']")
            for inset in (0.5, 0.875, 1):
                with self.subTest(palette=art.name, inset=inset):
                    svg = ET.fromstring(PoiseOutline(inset).apply(source))
                    body, face, rim, lens, accent, flash = svg
                    self.assertEqual(body.get("d"), camera_path(0))
                    self.assertEqual(face.get("d"), camera_path(inset))
                    for circle, radius in ((rim, 8), (lens, 8 - inset), (accent, 5)):
                        self.assertEqual((circle.get("cx"), circle.get("cy")), ("16", "16"))
                        self.assertEqual(float(circle.get("r")), radius)
                    self.assertEqual(flash.get("fill"), rim.get("fill"))
                    self.assertEqual([flash.get(k) for k in ("width", "height", "rx")], ["2.5", "2.5", "1.25"])
                    top = float(flash.get("y")) - 7
                    right = 28 - float(flash.get("x")) - float(flash.get("width"))
                    self.assertEqual((top, right), (2, 2))
                    self.assertEqual(accent.get("fill"), badge.get("fill"))

    def test_magnifiers_share_the_handle_and_copy_sign(self):
        manifest = build.load_theme()
        for base in self.palettes:
            art = base
            config = build.edition_theme(manifest, "poise")
            copy = ET.parse(art / "copy.svg").find(".//*[@id='plus']")
            accent = ET.parse(art / "text.svg").find(".//*[@id='accent']").get("fill")
            handle = None
            for role, sign in (("zoom-in", "plus"), ("zoom-out", "minus")):
                with self.subTest(base=base, role=role):
                    group = ET.parse(art / f"{role}.svg").find("./*[@id='magnifier']")
                    center = 16 - (15 / math.sqrt(2) + 2.5 - 8) / 2
                    self.assertEqual(group.get("transform"), f"translate({center:.11f} {center:.11f})")
                    self.assertEqual(group[0].get("transform"), "rotate(45)")
                    if handle is None:
                        handle = ET.tostring(group[0])
                    self.assertEqual(ET.tostring(group[0]), handle)
                    outer = group.find(".//*[@id='outline']")
                    self.assertEqual(outer[0].get("r"), "8")
                    self.assertEqual([outer[1].get(k) for k in ("width", "height", "rx")], ["17.5", "5", "2.5"])
                    inset = group.find(".//*[@id='accent']")
                    self.assertEqual((inset.get("r"), inset.get("fill")), ("4.2", accent))
                    self.assertEqual(inset.get("clip-path"), "url(#inside)")
                    self.assertAlmostEqual(float(inset.get("cx")) - 15, 2.2 / math.sqrt(2))
                    self.assertAlmostEqual(float(inset.get("cy")), 2.2 / math.sqrt(2))
                    symbol = group.find(f"./*[@id='{sign}']")
                    for attr in ("stroke-linecap", "stroke-width"):
                        self.assertEqual(symbol.get(attr), copy.get(attr))
                    path = copy.get("d")
                    self.assertEqual(symbol.get("d"), path if sign == "plus" else path.split(" M ")[0])
                    for coord in config["cursors"][role]["hotspot_32"]:
                        self.assertAlmostEqual(coord, center)

    def test_text_marks_share_the_tangent_profile_and_center(self):
        manifest = build.load_theme()
        shape = None
        scale = 1.25
        half_stroke = manifest["editions"]["poise"]["outline_width"] / 2
        offset = 9 / 2 + scale * half_stroke
        placement = f"translate(0 -{offset}) scale({scale})"
        for base in self.palettes:
            config = build.edition_theme(manifest, "poise")
            for role, angle in (("text", 0), ("vertical-text", -90)):
                root = ET.parse(base / f"{role}.svg")
                with self.subTest(base=base, role=role):
                    marks = root.find(".//*[@id='text-marks']")
                    self.assertEqual(marks.get("transform"), f"translate(16 16) rotate({angle})")
                    self.assertEqual([m.get("transform") for m in marks],
                                     [placement, f"rotate(180) {placement}"])
                    accent = root.find(".//*[@id='accent']")
                    self.assertEqual(float(accent.get("cx")), 0)
                    radius = float(accent.get("r"))
                    self.assertEqual(2 * radius * scale, 5)
                    mark = root.find(".//*[@id='mark']")
                    self.assertEqual([e.get("id") for e in mark], ["outline", None, "accent", "inner-edge"])
                    outer = float(mark[0].get("stroke-width"))
                    inner = float(mark[-1].get("stroke-width"))
                    self.assertAlmostEqual(scale * (outer + inner) / 2, 1)
                    self.assertEqual(mark[0].get("stroke"), mark[-1].get("stroke"))
                    inner_back = -5.125 + inner * half_stroke
                    self.assertAlmostEqual((float(accent.get("cy")) + radius - inner_back) * scale, 2.84375)
                    self.assertEqual(accent.get("clip-path"), "url(#inside)")
                    path = root.find(".//*[@id='shape']").get("d").split()
                    if shape is None:
                        shape = path
                    self.assertEqual(path, shape)
                    self.assertEqual(config["cursors"][role]["hotspot_32"], [16, 16])
                    sizes = config["windows"]["static_sizes"]
                    self.assertEqual(cursor_hotspots(config, role, sizes), [(n // 2, n // 2) for n in sizes])

        self.assertEqual(shape[:4], ["M", "0", "0", "C"])
        self.assertEqual(shape[10], "L")
        self.assertEqual(shape[13:19], ["A", "2.0625", "2.0625", "0", "1", "0"])
        self.assertEqual(shape[21], "L")
        self.assertEqual(shape[24], "C")
        control, start, end = (complex(*map(float, shape[i:i+2])) for i in (6, 8, 11))
        flank = end - start
        self.assertAlmostEqual(math.degrees(math.atan2(flank.real, -flank.imag)), 23.203402062)
        self.assertAlmostEqual((flank / (start - control)).imag, 0)
        spoke = end + 3.0625j
        self.assertAlmostEqual(abs(spoke), 2.0625)
        self.assertAlmostEqual((flank / spoke).real, 0)
        for right, left in ((4, 27), (6, 25), (8, 22), (11, 19)):
            self.assertEqual(float(shape[right]), -float(shape[left]))
            self.assertEqual(shape[right + 1], shape[left + 1])

    def test_nib_shoulder_and_axis_tangency(self):
        source = (build.ARTWORK / "Poise/draft.svg").read_text(encoding="utf-8")
        for width in (0.5, 0.875, 1):
            with self.subTest(width=width):
                root = ET.fromstring(PoiseOutline(width).apply(source))
                nib = root.find(".//*[@id='nib']")
                translation, rotation = nib.get("transform").split(") ")
                self.assertEqual(rotation, "rotate(-45)")
                ox, oy = map(float, translation.removeprefix("translate(").split())
                self.assertAlmostEqual(ox + oy, 32)
                outer = float(nib.find(".//*[@id='outline']").get("stroke-width"))
                inner = float(nib.find(".//*[@id='edge']").get("stroke-width"))
                self.assertAlmostEqual((outer + inner) / 2, width)
                hole = nib.find(".//*[@id='hole']")
                self.assertAlmostEqual(ox + float(hole.get("cx")) / math.sqrt(2), 14)
                self.assertEqual((hole.get("cy"), hole.get("r")), ("0", "1.5"))
                slit = nib.find(".//*[@id='slit']").get("d").split()
                self.assertEqual((float(slit[2]), float(slit[6])), (-0.625, 0.625))
                accent = nib.find(".//*[@id='accent']")
                x, y, r = (float(accent.get(key)) for key in ("cx", "cy", "r"))
                self.assertAlmostEqual(y, -r)
                self.assertAlmostEqual(ox + x / math.sqrt(2), 22)
                self.assertAlmostEqual(math.hypot(x - 12.75, y + 5.625 - width), r)

    def test_pipette_scale_and_circular_accent(self):
        for base in self.palettes:
            art = base
            source = (art / "color-picker.svg").read_text(encoding="utf-8")
            # The apex stays registered across tools despite the different painted bounds.
            placement = ET.fromstring(source).find(".//*[@id='pipette']").get("transform")
            for filename, group in (("pencil.svg", "pencil"), ("draft.svg", "nib")):
                self.assertEqual(placement, ET.parse(art / filename).find(f".//*[@id='{group}']").get("transform"))
            for width in (0.5, 0.875, 1):
                with self.subTest(base=base, width=width):
                    root = ET.fromstring(PoiseOutline(width).apply(source))
                    tool = root.find(".//*[@id='pipette']")
                    translation, rotation = tool.get("transform").split(") ")
                    self.assertEqual(rotation, "rotate(-45)")
                    ox, oy = map(float, translation.removeprefix("translate(").split())
                    self.assertAlmostEqual(ox + oy, 32)
                    outer = float(tool.find(".//*[@id='outline']").get("stroke-width"))
                    inner = float(tool.find(".//*[@id='edge']").get("stroke-width"))
                    self.assertAlmostEqual((outer + inner) / 2, width)
                    scale = tool.find(".//*[@id='scale']")
                    self.assertEqual(float(scale.get("stroke-width")), width)
                    self.assertEqual(scale.get("stroke-linecap"), "round")
                    _, a, _, _, b = scale.get("d").split()
                    left, right = float(a), float(b)
                    self.assertAlmostEqual(right - left + width, 8.2)
                    self.assertAlmostEqual(ox + (left + right) / (2 * math.sqrt(2)), 13.5)
                    accent, = tool.iter(f"{SVG}circle")
                    x, y, r = (float(accent.get(key)) for key in ("cx", "cy", "r"))
                    self.assertEqual((x, r), (18.5, 7))
                    self.assertAlmostEqual(math.hypot(x - 13.75, y - (2.5 - width)), r)
                    gap = math.hypot(x - right, y) - r - width / 2
                    self.assertGreater(gap, 0)
                    if width == 0.875:
                        self.assertAlmostEqual(gap, 0.56989526)

    def test_drawing_tool_and_magnifier_pixels_and_hotspots(self):
        inkscape = shutil.which(os.environ.get("INKSCAPE", "inkscape"))
        if not inkscape:
            self.skipTest("Inkscape is required for drawing tool and magnifier raster verification")
        theme = build.edition_theme(build.load_theme(), "poise")
        sizes = sorted(set(theme["windows"]["static_sizes"] + theme["pixel_sizes"] + theme["macos"]["pixel_sizes"]))
        names = ("zoom-in.svg", "zoom-out.svg", "pencil.svg", "draft.svg", "color-picker.svg")
        art = build.ARTWORK / "Poise"
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            outline = PoiseOutline(0.875)
            render = build.InkscapeFrames(inkscape, art, work / "frames", dict.fromkeys(names, sizes), outline=outline)
            for n in sizes:
                with self.subTest(size=n):
                    plus, minus, pencil, nib, picker = (render(art / name, n) for name in names)
                    for frame in (plus, minus, pencil, nib):
                        alpha = frame.getchannel("A")
                        for mask in (alpha, alpha.point(lambda a: 255 if a >= 128 else 0)):
                            left, top, right, bottom = mask.getbbox()
                            if frame is plus or frame is minus:
                                self.assertEqual(left + right, top + bottom)
                                self.assertLessEqual(abs(left + right - n), 1)
                            else:
                                self.assertEqual((left + right, top + bottom), (n, n))
                            self.assertGreater(min(left, top), 0)
                    x, y = cursor_hotspots(theme, "pencil", [n])[0]
                    self.assertEqual(cursor_hotspots(theme, "draft", [n])[0], (x, y))
                    self.assertEqual(cursor_hotspots(theme, "color-picker", [n])[0], (x, y))
                    self.assertGreaterEqual(picker.getpixel((x, y))[3], 250)
                    # Check symmetry about the tool axis independently of the canvas margins.
                    mask = picker.getchannel("A")
                    mirror = mask.transpose(Image.Transpose.TRANSVERSE)
                    self.assertLessEqual(ImageChops.difference(mask, mirror).getextrema()[1], 3)
                    left, top, right, bottom = mask.getbbox()
                    self.assertGreater(min(left, top, n - right, n - bottom), 0)
                    self.assertEqual(x + y, n - 1)
                    self.assertEqual(x, math.floor(6.6366856172 * n / 32))
                    for tool in (pencil, nib):
                        self.assertGreaterEqual(tool.getpixel((x, y))[3], 240)
                        self.assertLess(tool.getpixel((x, y))[0], 32)
                    if n == 32:
                        # Five uniform pixels on the scale, equal caps and a light gap before the accent.
                        line = [picker.getpixel((i, 31 - i))[0] for i in range(10, 17)]
                        self.assertLessEqual(abs(line[0] - line[-1]), 2)
                        self.assertTrue(all(50 <= v <= 65 for v in line[1:-1]))
                        self.assertGreater(line[-1], 185)
                        self.assertGreater(picker.getpixel((17, 15))[0] - picker.getpixel((17, 15))[2], 150)
                        # A pair of half-covered pixels makes the tip look forked.
                        for tool in (pencil, nib):
                            for neighbor in ((x - 1, y), (x, y + 1)):
                                self.assertLessEqual(tool.getpixel(neighbor)[3], 45)
                            self.assertEqual(tool.getpixel((x - 1, y + 1))[3], 0)
                        self.assertEqual(nib.crop((13, 17, 15, 19)).getcolors(), [(4, (24, 24, 24, 255))])
                        # The accent tapers into the shoulder and reaches full color near the axis.
                        self.assertGreater(nib.getpixel((14, 13))[0] - nib.getpixel((14, 13))[2], 100)
                        self.assertLessEqual(nib.getpixel((21, 9))[2], 3)
                    center = (16 - (15 / math.sqrt(2) + 2.5 - 8) / 2) * n / 32
                    if n in theme["pixel_sizes"]:
                        index = theme["pixel_sizes"].index(n)
                        self.assertEqual(theme["cursors"]["pencil"]["hotspots"][index], [x, y])
                        self.assertEqual(theme["cursors"]["draft"]["hotspots"][index], [x, y])
                        self.assertEqual(theme["cursors"]["color-picker"]["hotspots"][index], [x, y])
                        for role in ("zoom-in", "zoom-out"):
                            self.assertEqual(theme["cursors"][role]["hotspots"][index], [int(center)] * 2)
                    mirrored = plus.transpose(Image.Transpose.TRANSPOSE)
                    self.assertEqual(plus.getchannel("A").tobytes(), mirrored.getchannel("A").tobytes())
                    # Only the colored tip can break diagonal symmetry.
                    diff = ImageChops.difference(plus, mirrored).getbbox(alpha_only=False)
                    self.assertIsNotNone(diff)
                    self.assertGreaterEqual(min(diff[:2]), center + math.floor(6 * n / 32))
                    # The turned sector reaches farther below the diagonal.
                    # Weight partial coverage too, especially at 32 px.
                    moment = sum((i // n - i % n) * (r - b) * a
                                 for i, (r, _, b, a) in enumerate(plus.get_flattened_data()))
                    self.assertGreater(moment, 0)
                    self.assertEqual(plus.getchannel("A").tobytes(), minus.getchannel("A").tobytes())
                    # The sign should be centered in the active pixel at every density.
                    center = int(center) + .5
                    for frame in (plus, minus):
                        mass = mx = my = 0
                        lo, hi = round(center - 4.9 * n / 32), round(center + 4.9 * n / 32)
                        for y in range(lo, hi):
                            for x in range(lo, hi):
                                weight = 248 - frame.getpixel((x, y))[0]
                                mass += weight
                                mx += (x + 0.5) * weight
                                my += (y + 0.5) * weight
                        self.assertAlmostEqual(mx / mass, center, delta=0.05)
                        self.assertAlmostEqual(my / mass, center, delta=0.05)
                    self.assertLess(plus.getpixel((int(center), int(center - 3 * n / 32)))[0], 100)
                    self.assertGreater(minus.getpixel((int(center), int(center - 3 * n / 32)))[0], 230)
                    tip = int(center + 15 * n / (32 * math.sqrt(2)))
                    self.assertEqual(plus.getpixel((tip, tip)), (255, 185, 0, 255))

    def test_text_rasters_are_pixel_symmetric_at_all_native_sizes(self):
        inkscape = shutil.which(os.environ.get("INKSCAPE", "inkscape"))
        if not inkscape:
            self.skipTest("Inkscape is required for text raster verification")
        theme = build.load_theme()
        sizes = sorted(set(theme["windows"]["static_sizes"] + theme["pixel_sizes"] + theme["macos"]["pixel_sizes"]))
        names = ("text.svg", "vertical-text.svg")
        art = build.ARTWORK / "Poise"
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            outline = PoiseOutline(theme["editions"]["poise"]["outline_width"])
            render = build.InkscapeFrames(inkscape, art, work / "frames", dict.fromkeys(names, sizes), outline=outline)
            # Reconstruct the previous single-stroke artwork independently.
            reference = ET.fromstring(outline.apply((art / names[0]).read_text(encoding="utf-8")))
            mark = reference.find(".//*[@id='mark']")
            mark[:] = [mark[1], mark[2], mark[0]]
            masks = {}
            for n in sizes:
                offset = -16 / n
                reference.set("viewBox", f"{offset} {offset} 32 32")
                masks[f"prior-{n}.svg"] = ET.tostring(reference, encoding="unicode")
            previous = build.InkscapeFrames(inkscape, art, work / "previous",
                                             {f"prior-{n}.svg": [n] for n in sizes}, generated=masks)
            for n in sizes:
                with self.subTest(size=n):
                    upright, sideways = (render(art / name, n) for name in names)
                    tile = self.hotspot_tile(upright)
                    self.assertEqual(tile.transpose(Image.Transpose.ROTATE_90).tobytes(),
                                     self.hotspot_tile(sideways).tobytes())
                    for op in (Image.Transpose.FLIP_LEFT_RIGHT, Image.Transpose.FLIP_TOP_BOTTOM):
                        self.assertEqual(tile.tobytes(), tile.transpose(op).tobytes())
                    alpha = upright.getchannel("A")
                    prior = previous(art / f"prior-{n}.svg", n)
                    quadrant = (1, 1, n // 2 + 1, n // 2 + 1)
                    self.assertEqual(alpha.crop(quadrant).tobytes(), prior.getchannel("A").crop(quadrant).tobytes())
                    diff = ImageChops.difference(upright, prior).crop(quadrant)
                    self.assertIsNotNone(diff.getbbox(alpha_only=False))
                    diff.paste((0, 0, 0, 0), mask=alpha.crop(quadrant).point(lambda a: 255 if a else 0))
                    self.assertIsNone(diff.getbbox(alpha_only=False))
                    self.assertIsNone(alpha.crop((0, n // 2 - 1, n, n // 2 + 1)).getbbox())
                    left, top, right, bottom = alpha.point(lambda a: 255 if a >= 128 else 0).getbbox()
                    self.assertEqual((left + right, top + bottom), (n + 1, n + 1))
                    self.assertLessEqual(abs(top - .5 - 4 * n / 32), 0.5)
                    # Measure the width by coverage to allow for fractional flanks.
                    width = max(sum(alpha.crop((0, y, n, y + 1)).get_flattened_data()) / 255
                                for y in range(top, n // 2))
                    self.assertAlmostEqual(width, 6.25 * n / 32, delta=.2)
                    tip = alpha.crop((0, 0, n, n // 2)).point(lambda a: 255 if a >= 128 else 0).getbbox()[3]
                    self.assertLessEqual(abs(tip - .5 - 11.5 * n / 32), 0.5)
                    if n == 32:
                        self.assertGreaterEqual(alpha.getpixel((16, 11)), 245)
                        self.assertIsNone(alpha.crop((0, 12, 32, 21)).getbbox())
                    accent = upright.getpixel((n // 2, int(6.4 * n / 32 + .5)))
                    self.assertEqual(accent[3], 255)
                    for actual, channel in zip(accent[:3], (255, 185, 0)):
                        self.assertAlmostEqual(actual, channel, delta=3)
