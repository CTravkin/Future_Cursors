import json
import math
import os
import runpy
import shutil
import tarfile
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from unittest.mock import patch

from PIL import Image, ImageChops

import build
from poise_outline import PoiseOutline, arrow_path
from Windows.build import cursor_hotspots


SVG = "{http://www.w3.org/2000/svg}"


class PoiseOutlineTests(unittest.TestCase):
    def test_closed_knuckles_follow_the_tangent_construction(self):
        root = build.ARTWORK / "Poise"
        model = runpy.run_path(str(root / "Drafts/closed_fist.py"))
        for role, draft in model["REFERENCES"].items():
            expected = model["hand_paths"](ET.parse(root / "Drafts" / draft))
            contours = {}
            for name, path in expected.items():
                for base in ("Amber", "Black", "Cyan", "Dark"):
                    svg = ET.parse(root / base / role)
                    with self.subTest(role=role, path=name, base=base):
                        actual = svg.find(f".//*[@id='{name}']").get("d")
                        self.assertEqual(actual.split(), path.split())

                # Recover tangent directions and circle centers from the shipped arc flags.
                segments = [s.split() for s in path.splitlines()]
                start = complex(*map(float, segments[0][-2:]))
                little_join = max(i for i, s in enumerate(segments[:-2]) if s[0] == "C")
                palm = segments[little_join - 1]
                position = complex(*map(float, palm[-2:]))
                heading = position - complex(*map(float, segments[little_join - 2][-2:]))
                caps = []
                for offset, segment in enumerate(segments[little_join:]):
                    end = start if segment[0] == "Z" else complex(*map(float, segment[-2:]))
                    chord = end - position
                    entry = exit_tangent = chord
                    if segment[0] == "C":
                        entry = complex(*map(float, segment[1:3])) - position
                        exit_tangent = end - complex(*map(float, segment[3:5]))
                        if offset == 0:
                            # Both controls leave the wall vertically. The ordered control
                            # directions keep the transition convex up to the circular crown.
                            middle = (end - exit_tangent) - (position + entry)
                            self.assertAlmostEqual(entry.real, 0, places=5)
                            self.assertAlmostEqual(middle.real, 0, places=5)
                            self.assertLess(entry.imag, 0)
                            self.assertLess(middle.imag, 0)
                            self.assertLess(exit_tangent.real, 0)
                            self.assertLess(exit_tangent.imag, 0)
                            shoulder_curvature = (2 / 3) * (exit_tangent.conjugate() *
                                                            (-middle)).imag / abs(exit_tangent)**3
                    if segment[0] == "A":
                        rx, ry, rotation, large, sweep = map(float, segment[1:6])
                        self.assertEqual((rx, rotation), (ry, 0))
                        rise = math.sqrt(rx**2 - abs(chord)**2 / 4)
                        sign = 1 if large != sweep else -1
                        center = (position + end) / 2 + sign * 1j * chord / abs(chord) * rise
                        direction = 1j if sweep else -1j
                        entry = direction * (position - center)
                        exit_tangent = direction * (end - center)
                        if not sweep:
                            caps.append((center, rx))
                            if len(caps) == 1:
                                self.assertAlmostEqual(shoulder_curvature, -1 / rx, places=3)
                            if name == "hand-face":
                                # The little finger's outside shoulder blends into the palm
                                # earlier. Every crown shares the inner side taper.
                                left = (end - center) / rx
                                self.assertAlmostEqual(left.imag, -math.sin(math.radians(4.25)), places=4)
                                if len(caps) > 1:
                                    self.assertAlmostEqual((position + end).real / 2, center.real, places=4)
                                    self.assertAlmostEqual(position.imag, end.imag, places=4)
                    turn = entry / heading
                    with self.subTest(role=role, path=name, end=end):
                        self.assertLess(abs(math.degrees(math.atan2(turn.imag, turn.real))), .01)
                    position, heading = end, exit_tangent
                self.assertEqual(len(caps), 4)
                self.assertEqual(len({radius for _, radius in caps}), 1)
                contours[name] = caps
            for (outer, radius), (inner, face_radius) in zip(contours["hand-outline"], contours["hand-face"]):
                self.assertLess(abs(outer - inner), .0001)
                self.assertAlmostEqual(radius - face_radius, .70)

    def test_closed_hand_keeps_the_selected_wrist_and_thumb(self):
        inkscape = shutil.which(os.environ.get("INKSCAPE", "inkscape"))
        if not inkscape:
            self.skipTest("Inkscape is required for the approved-hand comparison")
        root = build.ARTWORK / "Poise"
        expected = {"dnd-move.svg": "closed-fist-vertical-125.svg",
                    "dnd-no-drop.svg": "closed-fist-vertical-125.svg"}
        sizes = [32, 48, 64, 96, 128]
        width = build.load_theme()["editions"]["poise"]["outline_width"]
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            outline = PoiseOutline(width)
            plan = dict.fromkeys([*expected, *expected.values()], sizes)
            references = {name: root / "Drafts" / name for name in expected.values()}
            # Compare the underlying contours against the unpainted approved draft.
            fist = ET.parse(root / "Amber/dnd-move.svg").getroot()
            face = fist.find(".//*[@id='hand-face']")
            face.set("fill", fist.find(f".//{SVG}rect").get("fill"))
            fist.remove(fist.find(SVG + "defs"))
            fist.remove(fist.find(SVG + "g"))
            fist.append(face)
            # Compare the same palm before clipping it under the moved prohibition ring.
            blocked = ET.parse(root / "Amber/dnd-no-drop.svg").getroot()
            blocked.remove(blocked.find("./*[@id='badge']"))
            del blocked.find(SVG + "g").attrib["clip-path"]
            hands = {"dnd-move.svg": fist, "dnd-no-drop.svg": blocked}
            render = build.InkscapeFrames(inkscape, root / "Amber", work / "renders", plan,
                                          overrides=references, outline=outline,
                                          generated={k: ET.tostring(v, encoding="unicode") for k, v in hands.items()})
            for name, draft in expected.items():
                for size in sizes:
                    with self.subTest(role=name, size=size):
                        reference = render(Path(draft), size)
                        actual = render(Path(name), size)
                        # The new shoulder runs into the straight side above this band.
                        band = (0, math.ceil(13 * size / 32), size, size)
                        self.assertEqual(actual.crop(band).tobytes(), reference.crop(band).tobytes())

    def test_only_plain_hands_have_the_shared_theme_sector(self):
        theme = build.load_theme()
        for variant in build.edition_variants(theme, "poise"):
            base, _ = build.edition_artwork(theme, "poise", variant)
            badge = ET.parse(base / "pointer-person.svg").find(".//*[@id='badge-face']")
            accent = variant.get("accent", badge.get("fill")).lower()
            for role in ("pointer", "openhand", "dnd-move", "pointer-pin", "pointer-person", "dnd-no-drop"):
                with self.subTest(variant=variant["name"], role=role):
                    art = (base / f"{role}.svg").read_text(encoding="utf-8")
                    if "accent" in variant:
                        art = build.apply_accent(art, variant)
                    hand = ET.fromstring(art)
                    if role in ("pointer-pin", "pointer-person", "dnd-no-drop"):
                        self.assertIsNone(hand.find(".//*[@id='accent']"))
                        self.assertIsNone(hand.find(f".//{SVG}mask"))
                        continue
                    layer = hand.find("./*[@mask='url(#palm)']")
                    circle, = layer.iter(SVG + "circle")
                    self.assertEqual(circle.attrib, {"id": "accent", "cx": "23", "cy": "23",
                                                     "r": "6.5", "fill": accent})
                    face, = hand.find(".//*[@id='palm']").iter(SVG + "path")
                    self.assertEqual(face.get("data-poise-outline"), "face")
                    self.assertEqual(face.get("transform"), hand.find(SVG + "path").get("transform"))

    def test_hand_sector_only_recolors_the_face_inside_the_circle(self):
        inkscape = shutil.which(os.environ.get("INKSCAPE", "inkscape"))
        if not inkscape:
            self.skipTest("Inkscape is required for sector verification")
        theme = build.load_theme()
        sizes = sorted(set(theme["windows"]["static_sizes"]) | set(theme["pixel_sizes"]))
        base = build.ARTWORK / "Poise" / "Amber"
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
                            mask.putdata([255 if sign * (d - 6.5 * scale) > math.sqrt(.5) else 0 for d in distances])
                            self.assertIsNone(Image.composite(delta, Image.new("RGB", actual.size), mask).getbbox())

    def test_closed_finger_faces_keep_a_visible_border_at_the_shoulders(self):
        inkscape = shutil.which(os.environ.get("INKSCAPE", "inkscape"))
        if not inkscape:
            self.skipTest("Inkscape is required for finger outline verification")
        artwork = build.ARTWORK / "Poise" / "Amber"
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

    def test_prohibition_sectors_are_transparent_even_over_the_closed_hand(self):
        inkscape = shutil.which(os.environ.get("INKSCAPE", "inkscape"))
        if not inkscape:
            self.skipTest("Inkscape is required for cursor transparency verification")
        theme = build.load_theme()
        bases = {build.edition_artwork(theme, "poise", variant)[0] for variant in theme["variants"]}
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
                            alphas = {
                                image.getpixel((x, y))[3]
                                for x in range(size)
                                for y in range(size)
                                if math.hypot(x + 0.5 - x_center, y + 0.5 - y_center) < inner_radius
                                and direction * (x + y + 1 - x_center - y_center) > diagonal_clearance
                            }
                            self.assertEqual(alphas, {0}, f"sector {direction}")

    def test_width_stays_within_the_supported_layered_geometry_range(self):
        for width in (0.499, 1.001, float("nan"), True):
            with self.subTest(width=width), self.assertRaisesRegex(ValueError, "between 0.5 and 1 px"):
                PoiseOutline(width)

    def test_hand_clip_tracks_the_prohibition_centerline(self):
        for base in ("Amber", "Black", "Cyan", "Dark"):
            svg = ET.parse(build.ARTWORK / "Poise" / base / "dnd-no-drop.svg")
            badge = svg.find("./*[@id='badge']")
            x, y = map(float, badge.get("transform").removeprefix("translate(").removesuffix(")").split())
            r = float(badge.find(".//*[@id='prohibition-ring']").get("r"))
            clip = svg.find(".//*[@id='outside-ring']")[0]
            self.assertEqual(clip.get("clip-rule"), "evenodd")
            self.assertEqual(clip.get("d"), (
                f"M 0 0 H 32 V 32 H 0 Z M {x-r:g} {y:g} a {r:g} {r:g} 0 1 0 {2*r:g} 0 "
                f"a {r:g} {r:g} 0 1 0 {-2*r:g} 0 Z"
            ))
            hand = svg.find("./*[@clip-path='url(#outside-ring)']/*[@id='hand']")
            self.assertEqual([path.get("id") for path in hand], ["hand-outline", "hand-face"])

    def test_hand_placement_and_grab_hotspots(self):
        manifest = build.load_theme()
        for base in ("Amber", "Black", "Cyan", "Dark"):
            theme = build.edition_theme(manifest, "poise", base)
            for role in ("openhand", "dnd-move", "dnd-no-drop"):
                with self.subTest(base=base, role=role):
                    cursor = theme["cursors"][role]
                    self.assertEqual(cursor["hotspot_32"], [16, 16])
                    self.assertEqual(cursor["hotspots"], [[n // 2, n // 2] for n in theme["pixel_sizes"]])

    def test_hand_silhouettes_share_a_palm_axis_and_wrist_baseline(self):
        inkscape = shutil.which(os.environ.get("INKSCAPE", "inkscape"))
        if not inkscape:
            self.skipTest("Inkscape is required for hand placement verification")
        artwork = build.ARTWORK / "Poise" / "Amber"
        theme = build.edition_theme(build.load_theme(), "poise", "Amber")
        scale = 32
        size = 32 * scale
        # The badge obscures the right edge, so measure each plain silhouette.
        names = ("openhand.svg", "pointer.svg", "dnd-move.svg")
        with tempfile.TemporaryDirectory() as directory:
            render = build.InkscapeFrames(inkscape, artwork, Path(directory) / "hands",
                                          dict.fromkeys(names, [size]))
            for name in names:
                with self.subTest(name=name):
                    alpha = render(Path(name), size).getchannel("A").point(lambda a: 255 if a >= 128 else 0)
                    _, top, _, bottom = alpha.getbbox()
                    self.assertEqual(bottom, 24 * scale)
                    y = 18 * scale
                    left, _, right, _ = alpha.crop((0, y - 1, size, y + 1)).getbbox()
                    self.assertAlmostEqual((left + right) / (2 * scale), 15.3544, delta=1 / scale)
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
        source = ET.parse(build.ARTWORK / "Poise/Amber/default.svg")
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
        theme = build.edition_theme(build.load_theme(), "poise", "Amber")
        artwork = build.ARTWORK / "Poise/Amber"
        sizes = sorted(set(build.windows_cursor_sizes(theme, "default")) | {32, 40, 48, 64, 96, 128})
        roles = ("default", "right_ptr", "center_ptr", "help", "alias", "context-menu", "copy", "no-drop")
        with tempfile.TemporaryDirectory() as directory:
            render = build.InkscapeFrames(inkscape, artwork, Path(directory) / "frames",
                                          {role + ".svg": sizes for role in roles}, outline=PoiseOutline(.875))
            for role in roles:
                for size, (x, y) in zip(sizes, cursor_hotspots(theme, role, sizes), strict=True):
                    with self.subTest(role=role, size=size):
                        image = render(Path(role + ".svg"), size)
                        self.assertEqual(image.getpixel((x, y))[3], 255)
                        if role == "center_ptr":
                            continue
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
        artwork, _ = build.edition_artwork(theme, "poise", variant)
        config = build.edition_theme(theme, "poise", variant["artwork"])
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
            self.assertEqual((arrow_entry["hotspot_x"], arrow_entry["hotspot_y"]), (4, 4))
            self.assertEqual(narrower_arrow.find(".//*[@id='arrow']").get("transform"),
                             "translate(4.0625 4.0625) rotate(-22.5) translate(-14 -7)")
            for pointer in (original_arrow, narrower_arrow):
                accent, = pointer.iter(f"{SVG}circle")
                self.assertEqual(accent.attrib,
                                 {"id": "accent-face", "cx": "0", "cy": "13.74270804611",
                                  "r": "4", "fill": "#ffb900"})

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
            self.assertEqual(narrower_crosshair.find(".//*[@id='top-outline']").attrib,
                             original_crosshair.find(".//*[@id='top-outline']").attrib)
            face = narrower_crosshair.find(".//*[@id='top-face']")
            self.assertEqual(face.get("d"), original_crosshair.find(".//*[@id='top-face']").get("d"))
            self.assertIn("stroke:#f8f7f4", face.get("style", ""))
            self.assertIn("stroke-width:0.25", face.get("style", ""))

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

    def test_magnifiers_share_the_handle_and_copy_sign(self):
        manifest = build.load_theme()
        for base in ("Amber", "Black", "Cyan", "Dark"):
            art = build.ARTWORK / "Poise" / base
            config = build.edition_theme(manifest, "poise", base)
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
        for base in ("Amber", "Black", "Cyan", "Dark"):
            config = build.edition_theme(manifest, "poise", base)
            for role, angle in (("text", 0), ("vertical-text", -90)):
                root = ET.parse(build.ARTWORK / "Poise" / base / f"{role}.svg")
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
        source = (build.ARTWORK / "Poise/Amber/draft.svg").read_text(encoding="utf-8")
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
        for base in ("Amber", "Black", "Cyan", "Dark"):
            art = build.ARTWORK / "Poise" / base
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
        theme = build.edition_theme(build.load_theme(), "poise", "Amber")
        sizes = sorted(set(theme["windows"]["static_sizes"] + theme["pixel_sizes"] + theme["macos"]["pixel_sizes"]))
        names = ("zoom-in.svg", "zoom-out.svg", "pencil.svg", "draft.svg", "color-picker.svg")
        art = build.ARTWORK / "Poise" / "Amber"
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
                    # A fractional center need not bisect the integer bounding box of
                    # the sign. Measure both axes by ink coverage inside the lens.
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
        art = build.ARTWORK / "Poise" / "Amber"
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            outline = PoiseOutline(theme["editions"]["poise"]["outline_width"])
            render = build.InkscapeFrames(inkscape, art, work / "frames", dict.fromkeys(names, sizes), outline=outline)
            # Reconstruct the previous single-stroke artwork independently.
            reference = ET.fromstring(outline.apply((art / names[0]).read_text(encoding="utf-8")))
            mark = reference.find(".//*[@id='mark']")
            mark[:] = [mark[1], mark[2], mark[0]]
            previous = build.InkscapeFrames(
                inkscape, art, work / "previous", {names[0]: sizes},
                generated={names[0]: ET.tostring(reference, encoding="unicode")},
            )
            for n in sizes:
                with self.subTest(size=n):
                    upright, sideways = (render(art / name, n) for name in names)
                    self.assertEqual(upright.transpose(Image.Transpose.ROTATE_90).tobytes(), sideways.tobytes())
                    for op in (Image.Transpose.FLIP_LEFT_RIGHT, Image.Transpose.FLIP_TOP_BOTTOM):
                        self.assertEqual(upright.tobytes(), upright.transpose(op).tobytes())
                    alpha = upright.getchannel("A")
                    prior = previous(art / names[0], n)
                    quadrant = (0, 0, n // 2, n // 2)
                    self.assertEqual(alpha.crop(quadrant).tobytes(), prior.getchannel("A").crop(quadrant).tobytes())
                    diff = ImageChops.difference(upright, prior).crop(quadrant)
                    self.assertIsNotNone(diff.getbbox(alpha_only=False))
                    diff.paste((0, 0, 0, 0), mask=alpha.crop(quadrant).point(lambda a: 255 if a else 0))
                    self.assertIsNone(diff.getbbox(alpha_only=False))
                    self.assertIsNone(alpha.crop((0, n // 2 - 1, n, n // 2 + 1)).getbbox())
                    left, top, right, bottom = alpha.point(lambda a: 255 if a >= 128 else 0).getbbox()
                    self.assertEqual((left + right, top + bottom), (n, n))
                    self.assertLessEqual(abs(top - 4 * n / 32), 0.5)
                    self.assertLessEqual(abs(right - left - 6.25 * n / 32), 1)
                    tip = alpha.crop((0, 0, n, n // 2)).point(lambda a: 255 if a >= 128 else 0).getbbox()[3]
                    self.assertLessEqual(abs(tip - 11.5 * n / 32), 0.5)
                    # Both tips partially cover the pixels bordering the 9 px opening.
                    if n == 32:
                        self.assertTrue(0 < alpha.getpixel((16, 11)) < 128)
                        self.assertIsNone(alpha.crop((0, 12, 32, 20)).getbbox())
                    accent = upright.getpixel((n // 2, int(6.4 * n / 32)))
                    self.assertEqual(accent[3], 255)
                    for actual, channel in zip(accent[:3], (255, 185, 0)):
                        self.assertAlmostEqual(actual, channel, delta=3)
