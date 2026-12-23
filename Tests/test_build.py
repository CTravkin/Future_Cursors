import math
import os
import plistlib
import re
import shutil
import tarfile
import tempfile
import unittest
import xml.etree.ElementTree as ET
from io import BytesIO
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
        self.assertEqual(len(variants), 10)
        for edition, settings in theme["editions"].items():
            generated = settings.get("loader", {}).get("roles", {})
            frames = {
                frame for role, cursor in theme["cursors"].items()
                if role not in generated and role not in settings.get("omit_cursors", ())
                for frame in cursor["frames"]
            }
            frames.update(settings.get("windows", {}).get("role_artwork", {}).values())
            frames.update(f"{name}.svg" for name in settings.get("macos", {}).get("static", {}))
            frames.update(settings.get("macos", {}).get("counting", {}).get("frames", ()))
            if "progress" not in generated:
                frames.add(build.PROGRESS_ARROW)
            base, overrides = build.edition_artwork(theme, edition)
            self.assertEqual(set(overrides), set(settings.get("overrides", ())))
            self.assertTrue(overrides.keys() <= frames)
            for frame in frames:
                path = overrides.get(frame, base / frame)
                self.assertTrue(path.is_file(), path)
            files = {p.name for p in (build.ARTWORK / settings["name"]).glob("*.svg")}
            self.assertEqual(files, set(overrides) if overrides else frames)

    def test_all_historical_frames_share_geometry_across_palettes(self):
        theme = build.load_theme()
        frames = {f for role in theme["cursors"].values() for f in role["frames"]}
        for edition in ("original", "legacy"):
            base, overrides = build.edition_artwork(theme, edition)
            sources = dict(build.frame_sources(base, frames, overrides))
            self.assertEqual(sources.keys(), frames)
            arrow = list(ET.parse(base / build.PROGRESS_ARROW).getroot())
            for name in theme["cursors"]["progress"]["frames"]:
                layers = list(ET.fromstring(sources[name]))
                self.assertEqual(list(map(ET.tostring, layers[:len(arrow)])), list(map(ET.tostring, arrow)), name)
                self.assertTrue(layers[len(arrow):], name)
            for variant in build.edition_variants(theme, edition):
                ramp = build.edition_loader_colors(theme, edition, variant)
                for name, svg in sources.items():
                    with self.subTest(edition=edition, variant=variant["id"], frame=name):
                        colors = ramp if name.startswith(("progress-", "wait-")) else None
                        painted = build.apply_palette(svg, variant, colors)
                        self.assertEqual(self.geometry(painted), self.geometry(svg))

    @staticmethod
    def geometry(svg):
        root = ET.fromstring(svg)
        for element in root.iter():
            element.attrib.pop("data-fixed", None)
            for key in ("fill", "stroke", "style"):
                if key in element.attrib:
                    element.set(key, re.sub(r"#[0-9a-fA-F]{3,6}\b", "#color", element.get(key)))
        return ET.tostring(root)

    def test_directional_families_rotate_around_the_same_center(self):
        theme = build.load_theme()
        groups = (
            (("up-arrow", "right-arrow", "down-arrow", "left-arrow"), (16, 10)),
            (("top_side", "right_side", "bottom_side", "left_side"), (16, 4)),
            (("top_left_corner", "top_right_corner", "bottom_right_corner", "bottom_left_corner"), (5, 5)),
        )
        for edition in theme["editions"]:
            base, overrides = build.edition_artwork(theme, edition)
            cursors = build.edition_theme(theme, edition)["cursors"]
            for roles, (x, y) in groups:
                if edition == "poise" and roles[0] == "up-arrow":
                    continue
                edge = edition == "poise"
                if edge:
                    x = y = 16
                for quarter, role in enumerate(roles):
                    with self.subTest(edition=edition, role=role):
                        name = role + ".svg"
                        root = ET.parse(overrides.get(name, base / name))
                        group = root.find("./*[@id='geometry']")
                        self.assertTrue(group.get("transform").startswith(f"rotate({90 * quarter} 16 16)"))
                        self.assertEqual(len(group.findall("{*}circle")), 0 if edition == "legacy" or edge else 2)
                        self.assertEqual(cursors[role]["hotspot_32"], [x, y])
                        if quarter == 0:
                            reference = list(map(ET.tostring, group))
                        self.assertEqual(list(map(ET.tostring, group)), reference)
                        x, y = 32 - y, x

    def test_all_editions_distinguish_edge_and_axis_aliases(self):
        theme = build.load_theme()
        aliases = build.edition_theme(theme, "poise")["aliases"]
        for direction, edge in (("n", "top"), ("s", "bottom"), ("w", "left"), ("e", "right")):
            axis = "ns" if direction in "ns" else "ew"
            self.assertEqual(aliases[f"{direction}-resize"], f"{edge}_side")
            self.assertEqual(aliases[f"{axis}-resize"], "size_ver" if axis == "ns" else "size_hor")
            for edition in ("legacy", "original"):
                original = build.edition_theme(theme, edition)["aliases"]
                self.assertEqual(original[f"{direction}-resize"], aliases[f"{direction}-resize"])
                self.assertEqual(original[f"{axis}-resize"], aliases[f"{axis}-resize"])

    def test_legacy_resize_arrows_have_comparable_contrast_in_both_orientations(self):
        inkscape = shutil.which(os.environ.get("INKSCAPE", "inkscape"))
        if not inkscape:
            self.skipTest("Inkscape is required for resize arrow comparison")
        theme = build.load_theme()
        base, overrides = build.edition_artwork(theme, "legacy")
        plan = dict.fromkeys(("col-resize.svg", "row-resize.svg"), theme["pixel_sizes"])
        with tempfile.TemporaryDirectory() as folder:
            variants = {item["id"]: item for item in build.edition_variants(theme, "legacy")}
            for variant in (variants["legacy.amber"], variants["legacy.black"]):
                render = build.InkscapeFrames(inkscape, base, Path(folder) / variant["id"], plan, variant, overrides)
                for size in theme["pixel_sizes"]:
                    with self.subTest(variant=variant["id"], size=size):
                        # Missing paints default to black, even on a dark cursor.
                        counts = []
                        for name in plan:
                            image = render(Path(name), size)
                            ink = sum(1 for light, alpha in image.convert("LA").get_flattened_data()
                                      if alpha > 160 and (light > 160 if variant["dark"] else light < 96))
                            counts.append(ink)
                        self.assertGreater(min(counts), 0.7 * max(counts))

    def test_crosshair_has_contrast_in_every_palette(self):
        manifest = build.load_theme()
        source = (build.ARTWORK / "Future Original" / "crosshair.svg").read_text(encoding="utf-8")
        for variant in manifest["variants"]:
            themed = ET.fromstring(build.apply_palette(source, variant))
            for element in ("path1010", "path1016", "path1022", "path1028"):
                path = themed.find(f".//*[@id='{element}']")
                self.assertIn("fill:" + ("#fefefe" if variant["dark"] else "#151515"), path.get("style"))

    def test_poise_badges_keep_white_symbols_on_the_palette_accent(self):
        variants = build.edition_variants(build.load_theme(), "poise")
        for name, symbol in (("pointer-person", "badge"), ("pointer-pin", "location"),
                             ("wayland-cursor", "wayland"), ("x-cursor", "x")):
            source = (build.ARTWORK / "Poise" / f"{name}.svg").read_text(encoding="utf-8")
            for variant in variants:
                with self.subTest(name=name, accent=variant["accent"]):
                    svg = ET.fromstring(build.apply_palette(source, variant))
                    face = svg.find(".//*[@id='badge-face']")
                    self.assertEqual(face.get("fill"), variant["accent"].lower())
                    self.assertEqual(svg.find(f".//*[@id='{symbol}']").get("fill"), "#f8f7f4")

    def test_one_archive_per_platform_and_edition(self):
        for edition in ("Future Original", "Future Legacy", "Poise"):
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
            self.assertEqual(old["dark"], base["dark"])
            self.assertEqual(old.get("accent"), base.get("accent"))
            self.assertEqual(old["name"], base["name"].replace("Future", "Future Legacy", 1))
            self.assertEqual(old["id"], f"legacy.{base['id']}")
            self.assertFalse(old.get("windows_reuses_name"))

    def test_poise_pairs_use_their_own_spectral_palette_and_shadowless_artwork(self):
        theme = build.load_theme()
        variants = build.edition_variants(theme, "poise")
        expected = [
            ("Crimson", "#d90813"), ("Copper", "#dc6c25"), ("Amber", "#f09c00"),
            ("Peridot", "#819548"), ("Emerald", "#009473"), ("Viridian", "#009499"),
            ("Azure", "#0077cf"), ("Amethyst", "#6e5aae"), ("Slate", "#646673"),
        ]
        self.assertEqual(len(variants), 18)
        for poise, (name, accent, dark) in zip(
            variants, ((n, a, d) for n, a in expected for d in (False, True)), strict=True
        ):
            with self.subTest(variant=poise["id"]):
                self.assertEqual(poise["name"], f"Poise {name}" + (" Dark" if dark else ""))
                self.assertEqual(poise["id"], "poise_" + name.lower() + ("_dark" if dark else ""))
                self.assertEqual(poise["dark"], dark)
                self.assertEqual(poise["accent"], accent)
                self.assertFalse(poise.get("windows_reuses_name"))
                self.assertEqual(build.edition_loader_ramp(theme, "poise", poise), {})
                artwork, overrides = build.edition_artwork(theme, "poise")
                self.assertEqual(artwork, self.root / "Source" / "Artwork" / "Poise")
                self.assertEqual(overrides, {})

        loader_roles = theme["editions"]["poise"]["loader"]["roles"]
        cursors = build.edition_theme(theme, "poise", platform="Linux")["cursors"]
        used_frames = {frame for role, cursor in cursors.items() if role not in loader_roles
                       for frame in cursor["frames"]}
        artwork = build.ARTWORK / "Poise"
        for frame in used_frames:
            with self.subTest(artwork=artwork.name, frame=frame):
                source = (artwork / frame).read_text(encoding="utf-8")
                self.assertNotRegex(source, r"<(?:\w+:)?filter\b|\bfilter\s*[:=]")

    def test_legacy_preserves_classic_shapes(self):
        theme = build.load_theme()
        expected = {
            "col-resize", "crosshair", "fleur", "pencil", "row-resize",
            "size_bdiag", "size_fdiag", "size_hor", "size_ver", "text", "vertical-text",
            "up-arrow", "right-arrow", "down-arrow", "left-arrow",
            "top_side", "right_side", "bottom_side", "left_side",
            "top_left_corner", "top_right_corner", "bottom_right_corner", "bottom_left_corner",
        }
        base, overrides = build.edition_artwork(theme, "legacy")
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

    def test_shared_hotspots_follow_the_pointer_tips(self):
        theme = build.load_theme()
        from Source.Platforms.windows import cursor_hotspots

        for edition in theme["editions"]:
            config = build.edition_theme(theme, edition)
            self.assertEqual(config["cursors"]["copy"]["hotspots"][0], [4, 4] if edition == "poise" else [6, 5])
            up = config["windows"]["roles"]["up"]
            tips = ([(16, 4), (64, 13), (128, 26)] if edition == "poise"
                    else [(16, 10), (64, 40), (128, 80)])
            self.assertEqual(cursor_hotspots(config, up, [32, 128, 256]), tips)

    def test_poise_platform_roles_and_aliases(self):
        manifest = build.load_theme()
        linux = build.edition_theme(manifest, "poise", platform="Linux")
        windows = build.edition_theme(manifest, "poise", platform="Windows")
        mac = build.edition_theme(manifest, "poise", platform="macOS")
        historical = {"up-arrow", "down-arrow", "left-arrow", "right-arrow"}
        self.assertEqual(set(manifest["cursors"]) - set(linux["cursors"]), historical)
        self.assertEqual(historical.intersection(linux["aliases"]), {"up-arrow"})
        self.assertFalse(linux["aliases"].keys() & linux["cursors"].keys())
        self.assertTrue(set(linux["aliases"].values()) <= linux["cursors"].keys() | linux["aliases"].keys())
        for name in ("up-arrow", "up_arrow"):
            self.assertEqual(linux["aliases"][name], "center_ptr")
        self.assertEqual(windows["windows"]["roles"]["up"], "center_ptr")
        self.assertEqual(windows["windows"]["roles"].keys(), manifest["windows"]["roles"].keys())
        roles = mac["macos"]["roles"]
        extra = {f"com.apple.cursor.{i}" for i in (9, 10, 14, 15, 16, 25)}
        self.assertEqual(roles.keys(), manifest["macos"]["roles"].keys() | extra)
        for i in (7, 8, 20):
            self.assertEqual(roles[f"com.apple.cursor.{i}"], "crosshair")
        for i in (9, 10):
            self.assertEqual(roles[f"com.apple.cursor.{i}"], "camera")
        self.assertEqual(roles["com.apple.cursor.25"], "poof")
        counting = {"counting-up", "counting-down", "counting-both"}
        for config in (linux, windows):
            self.assertTrue(({"camera", "poof"} | counting).isdisjoint(config["cursors"]))
        self.assertEqual(roles["com.apple.cursor.41"], "cell")
        self.assertEqual(roles["com.apple.cursor.39"], roles["com.apple.coregraphics.Move"])
        self.assertEqual(roles["com.apple.cursor.39"], "fleur")
        for target, config in (("Linux", linux), ("Windows", windows), ("macOS", mac)):
            self.assertTrue({name + ".svg" for name in historical}.isdisjoint(build.render_plan(config, [target])))
        for edition in ("original", "legacy"):
            future_roles = build.edition_theme(manifest, edition, platform="macOS")["macos"]["roles"]
            self.assertTrue(extra.isdisjoint(future_roles))
            self.assertEqual(future_roles["com.apple.cursor.39"], "fleur")
            self.assertEqual(build.edition_theme(manifest, edition)["windows"]["roles"]["up"], "up-arrow")
            self.assertTrue(historical <= build.edition_theme(manifest, edition)["cursors"].keys())

    def test_poise_selection_roles_inherit_the_hand_hotspot_on_windows(self):
        from Source.Platforms.windows import cursor_hotspots, cursor_sizes

        manifest = build.load_theme()
        artwork, _ = build.edition_artwork(manifest, "poise")
        for platform in ("Windows", "Linux", "macOS"):
            config = build.edition_theme(manifest, "poise", platform=platform)
            plan = build.render_plan(config, (platform,))
            with self.subTest(artwork=artwork.name, platform=platform):
                for role in ("pin", "person"):
                    frame = f"pointer-{role}.svg"
                    if platform != "Windows":
                        self.assertNotIn(frame, plan)
                        self.assertEqual(config["windows"]["roles"][role], "pointer")
                        continue
                    source = config["windows"]["roles"][role]
                    self.assertEqual(config["cursors"][source]["frames"], [frame])
                    sizes = cursor_sizes(config, "pointer")
                    self.assertEqual(set(sizes), plan[frame])
                    self.assertEqual(cursor_hotspots(config, source, sizes),
                                     cursor_hotspots(config, "pointer", sizes))
                    svg = ET.parse(artwork / frame).getroot()
                    hand = ET.parse(artwork / "pointer.svg").getroot()
                    # The plain pointer paints its face through a mask. Badge roles
                    # retain the same two contours and use a solid face instead.
                    self.assertIsNone(svg.find(".//*[@id='accent']"))
                    self.assertIsNone(svg.find(".//{*}mask"))
                    for part in ("outline", "face"):
                        plain = hand.find(f".//*[@id='{part}']")
                        marked = svg.find(f".//*[@id='{part}']")
                        self.assertEqual(marked.get("d").split(), plain.get("d").split())
                        self.assertEqual(svg.find("./{*}g").get("transform"), plain.get("transform"))
                        for attr in ("data-poise-outline", "data-poise-face-width"):
                            self.assertEqual(marked.get(attr), plain.get(attr))
                    badge = svg.find("./*[@id='badge']")
                    self.assertEqual(badge.get("transform"), "translate(23 23)")
                    circle = badge.find("./*[@id='badge-face']")
                    self.assertEqual(circle.get("r"), "6.5")

        for edition in ("original", "legacy"):
            config = build.edition_theme(manifest, edition, platform="Windows")
            self.assertEqual([config["windows"]["roles"][role] for role in ("pin", "person")], ["pointer", "pointer"])

    def test_poise_arrow_variants_have_hotspots_at_their_tips(self):
        theme = build.load_theme()
        roles = ("alias", "context-menu", "copy", "help", "no-drop", "poof", "progress")
        cursors = build.edition_theme(theme, "poise")["cursors"]
        self.assertEqual(cursors["default"]["hotspot_32"], [4, 4])
        self.assertEqual(cursors["default"]["hotspots"], [[4, 4], [5, 5], [6, 6], [8, 8]])
        self.assertEqual(cursors["right_ptr"]["hotspot_32"], [28, 4])
        self.assertEqual(cursors["center_ptr"]["hotspot_32"], [16, 3.5])
        self.assertEqual(cursors["center_ptr"]["hotspots"], [[16, 4], [20, 4], [24, 5], [32, 7]])
        for role in roles:
            with self.subTest(role=role):
                self.assertEqual(cursors[role]["hotspot_32"], [4, 4])
                self.assertEqual(cursors[role]["hotspots"], cursors["default"]["hotspots"])

    def test_poise_arrow_variants_preserve_the_approved_geometry(self):
        theme = build.edition_theme(build.load_theme(), "poise", platform="macOS")
        pointer_with_indicator = ("alias", "context-menu", "copy", "help", "no-drop", "poof")
        artwork, _ = build.edition_artwork(theme, "poise")

        def arrow(filename):
            return ET.parse(artwork / filename).find("{http://www.w3.org/2000/svg}g")

        default = arrow("default.svg")
        for role in pointer_with_indicator:
            for filename in theme["cursors"][role]["frames"]:
                with self.subTest(artwork=artwork.name, frame=filename):
                    self.assertEqual(ET.tostring(arrow(filename)).strip(), ET.tostring(default).strip())
        right = arrow("right_ptr.svg")
        self.assertEqual(right.get("transform"), "translate(32 0) scale(-1 1)")
        self.assertEqual(ET.tostring(right[0]).strip(), ET.tostring(default).strip())

    def test_poise_badges_preserve_layout_and_stroke_weights(self):
        theme = build.edition_theme(build.load_theme(), "poise", platform="macOS")
        expected = tuple(theme["editions"]["poise"]["loader"]["roles"]["progress"]["center"])
        roles = ("alias", "context-menu", "copy", "help", "no-drop", "poof", "dnd-no-drop", "not-allowed")
        prohibition_roles = {"no-drop", "dnd-no-drop", "not-allowed"}
        strokes = {"help": ("question", "1.5"), "copy": ("plus", "1.5"),
                   "context-menu": ("menu-bars", "1.25"), "poof": ("cross", "1.5")}
        artwork = build.ARTWORK / "Poise"
        for role in roles:
            with self.subTest(artwork=artwork.name, role=role):
                frame, = theme["cursors"][role]["frames"]
                svg = ET.parse(artwork / frame)
                badge = svg.find("./*[@id='badge']")
                if role == "dnd-no-drop":
                    arrow_badge = ET.parse(artwork / "no-drop.svg").find("./*[@id='badge']")
                    self.assertEqual(ET.tostring(badge).strip(), ET.tostring(arrow_badge).strip())
                circle = badge.find("./*[@id='badge-face']")
                outer_diameter = 22 if role == "not-allowed" else 13
                width = 0
                if role in prohibition_roles:
                    self.assertIsNone(circle)
                    symbol = badge.find("./*[@id='prohibition']")
                    self.assertEqual(symbol.get("fill"), "none")
                    self.assertEqual(symbol.get("stroke"), "#e6322f")
                    self.assertEqual(symbol.find("./*[@id='prohibition-ring']").get("data-fixed"), "true")
                    width = float(symbol.get("stroke-width"))
                    self.assertAlmostEqual(width, 2.25 * outer_diameter / 13)
                    ring, slash = symbol
                    self.assertEqual(ring.get("fill"), "#f8f7f4")
                    circle = ring
                    _, x1, y1, _, x2, y2 = slash.get("d").split()
                    reach = float(ring.get("r")) / math.sqrt(2)
                    for actual, coordinate in zip((x1, y1, x2, y2), (-reach, reach, reach, -reach), strict=True):
                        self.assertAlmostEqual(float(actual), coordinate)
                self.assertAlmostEqual(2 * float(circle.get("r")) + width, outer_diameter)
                dx, dy = map(float, badge.get("transform").removeprefix("translate(").removesuffix(")").split())
                center = (float(circle.get("cx")) + dx, float(circle.get("cy")) + dy)
                self.assertEqual(center, (16, 16) if role == "not-allowed" else expected)
                if role in strokes:
                    glyph, width = strokes[role]
                    mark = badge.find(f"./*[@id='{glyph}']")
                    self.assertIsNotNone(mark)
                    self.assertEqual(mark.get("stroke-width"), width)
                if role == "poof":
                    self.assertEqual(circle.get("fill"), "#e6322f")
                    plus = ET.parse(artwork / "copy.svg").find(".//*[@id='plus']")
                    self.assertEqual(mark.attrib, {**plus.attrib, "id": "cross", "transform": "rotate(45)"})
                if role == "alias":
                    shortcut = badge.find("./*[@id='shortcut']")
                    self.assertIsNotNone(shortcut)
                    self.assertIsNone(shortcut.get("stroke"))
                    path = shortcut.get("d")
                    outer_x, outer_top = map(float, path.split()[1:3])
                    inner_top, inner_x = map(float, re.search(r" V (\S+) H (\S+) A ", path).groups())
                    arcs = re.findall(r"\bA (\S+) (\S+) 0 0 ([01]) (\S+) (\S+)", path)
                    self.assertEqual(len(arcs), 3)
                    self.assertEqual([int(arc[2]) for arc in arcs], [0, 1, 1])
                    inner, cap, outer = [tuple(map(float, arc[:2] + arc[3:])) for arc in arcs]
                    self.assertEqual([inner_x, inner[2], cap[2], outer[2]], [outer_x] * 4)
                    self.assertEqual(outer[3], outer_top)
                    for (rx, ry, _, _), diameter in (
                        (inner, inner[3] - inner_top), (cap, cap[3] - inner[3]), (outer, cap[3] - outer_top),
                    ):
                        self.assertEqual(rx, ry)
                        self.assertAlmostEqual(2 * rx, diameter)
                    self.assertAlmostEqual(outer[0] - inner[0], 1.5)

    def test_shortcut_arrowhead_joins_are_tangent(self):
        path = build.ARTWORK / "Poise" / "alias.svg"
        glyph = ET.parse(path).find(".//*[@id='shortcut']").get("d")
        # From the top of the shaft to its underside, the head has three rounded corners.
        head = glyph.split(" H ", 2)[1].split()
        x, _, y, *commands = head
        point = complex(float(x), float(y))
        tangents = [(-1j, -1j)]
        tokens = iter(commands)
        for command in tokens:
            if command == "V":
                direction = complex(0, float(next(tokens)) - point.imag)
                tangents.append((direction, direction))
                break
            self.assertIn(command, ("L", "Q"))
            target = complex(float(next(tokens)), float(next(tokens)))
            start = end = target - point
            if command == "Q":
                control = target
                target = complex(float(next(tokens)), float(next(tokens)))
                end = target - control
            tangents.append((start, end))
            point = target
        self.assertEqual(len(tangents), 7)
        for (_, left), (right, _) in zip(tangents, tangents[1:]):
            alignment = (left.conjugate() * right) / (abs(left) * abs(right))
            self.assertAlmostEqual(alignment.imag, 0, places=6)
            self.assertGreater(alignment.real, 0)

    def test_poise_visible_white_uses_the_outline_color(self):
        theme = build.load_theme()
        base = build.ARTWORK / "Poise"
        for path in sorted(base.glob("*.svg")):
            svg = ET.parse(path)
            # White in a luminance mask means full coverage, not visible paint.
            masked = {node for mask in svg.iter("{http://www.w3.org/2000/svg}mask") for node in mask.iter()}
            for node in svg.iter():
                if node in masked:
                    continue
                style = dict(item.split(":", 1) for item in node.get("style", "").split(";") if ":" in item)
                for key in ("fill", "stroke", "stop-color", "color"):
                    paint = style.get(key, node.get(key, "")).strip().lower()
                    self.assertNotIn(paint, ("white", "#fff", "#ffffff"), str(path))

    def test_poise_pirate_has_one_silhouette_across_palettes(self):
        theme = build.load_theme()
        reference = ET.parse(build.ARTWORK / "Poise" / "pirate.svg")
        variants = build.edition_variants(theme, "poise")
        for variant in variants:
            with self.subTest(variant=variant["id"]):
                source = ET.tostring(reference.getroot(), encoding="unicode")
                svg = ET.fromstring(build.apply_palette(source, variant))
                self.assertEqual(ET.tostring(svg), ET.tostring(ET.fromstring(build.apply_palette(source, variants[0]))))
                self.assertEqual([part.get("id") for part in svg], ["skull", "left-eye", "right-eye", "nose"])
                self.assertEqual([part.get("fill") for part in svg], ["#e6322f"] + ["#f8f7f4"] * 3)
                self.assertEqual(svg[0].get("d").count("A 0.8125 1.25 "), 2)
                for eye, x in zip(svg[1:3], (12, 20), strict=True):
                    self.assertEqual(tuple(float(eye.get(k)) for k in ("cx", "cy", "r")), (x, 15.5, 3))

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
        manifest = build.load_theme()
        for edition in manifest["editions"]:
            for platform, sizes in (
                ("Linux", {16, 24, 32, 40, 43, 48, 56, 64, 72, 80, 85, 88, 96, 128}),
                ("macOS", {32, 64, 160, 320}),
            ):
                config = build.edition_theme(manifest, edition, platform=platform)
                plan = build.render_plan(config, [platform])
                with self.subTest(edition=edition, platform=platform):
                    self.assertEqual(plan["default.svg"], sizes)
                    for frame in config["cursors"]["wait"]["frames"]:
                        self.assertEqual(plan[frame], sizes)

    def test_linux_thumbnail_keeps_128px_arrow_with_custom_cursor_sizes(self):
        manifest = build.load_theme()
        manifest["linux"]["nominal_sizes"] = [36]
        manifest["editions"]["poise"]["linux"]["nominal_sizes"] = [36]
        for edition in manifest["editions"]:
            with self.subTest(edition=edition):
                config = build.edition_theme(manifest, edition, platform="Linux")
                plan = build.render_plan(config, ["Linux"])
                self.assertEqual(config["pixel_sizes"], [48])
                self.assertEqual(plan["default.svg"], {48, 128})
                self.assertEqual(plan["pointer.svg"], {48})

    def test_all_palettes_reach_static_and_animated_artwork(self):
        theme = build.load_theme()
        for edition in theme["editions"]:
            base, overrides = build.edition_artwork(theme, edition)
            for variant in build.edition_variants(theme, edition):
                with self.subTest(edition=edition, variant=variant["name"]):
                    accent = variant["accent"]
                    for name in ("default.svg", "right_ptr.svg", "copy.svg"):
                        svg = build.apply_palette((base / name).read_text(encoding="utf-8"), variant)
                        self.assertIn(accent, svg)
                    if edition == "poise":
                        continue
                    ramp = build.edition_loader_colors(theme, edition, variant)
                    self.assertEqual(len(set(ramp.values())), 1 if edition == "legacy" else 6)
                    expected = accent if edition == "legacy" else variant.get("loader", accent)
                    self.assertEqual(ramp["#a0a0a0"], expected)
                    _, source = next(build.frame_sources(base, ["progress-12.svg"], overrides))
                    frame = ET.fromstring(build.apply_palette(source, variant, ramp))
                    self.assertIn(accent, ET.tostring(frame.find(".//*[@id='g21']"), encoding="unicode"))
                    self.assertIn("fill:" + ramp["#787878"], frame.find(".//*[@id='g1897']").get("style"))

    def test_paint_mapping_preserves_metadata_masks_shadows_and_fixed_ink(self):
        variant = {"dark": True, "accent": "#7046fa"}
        svg = ('<svg pagecolor="#fff"><g filter="url(#a)" fill="#151515"/>'
               '<path data-fixed="true" fill="#f8f7f4"/><path style="fill:#ffb900;stroke:#151515"/>'
               '<mask xmlns="http://www.w3.org/2000/svg"><path fill="#fff"/></mask></svg>')
        root = ET.fromstring(build.apply_palette(svg, variant))
        self.assertEqual(root.get("pagecolor"), "#fff")
        self.assertEqual(root[0].get("fill"), "#151515")
        self.assertEqual(root[1].get("fill"), "#f8f7f4")
        self.assertEqual(root[2].get("style"), "fill:#7046fa;stroke:#fefefe")
        self.assertEqual(root[3][0].get("fill"), "#fff")

    def test_base_theme_name_reaches_the_three_platform_packages(self):
        theme = build.load_theme()
        amber = next(variant for variant in theme["variants"] if variant["id"] == "amber")
        artwork = self.root / "Source" / "Artwork" / "Future Original"

        def render(_source, size):
            image = Image.new("RGBA", (size, size))
            image.putpixel((0, 0), (0, 0, 0, 255))
            return image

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
            version = theme["release"]["version"]
            self.assertEqual(index.read_text(encoding="utf-8").splitlines(), [
                "[Icon Theme]", "Name=Future",
                f"Comment=Future Cursors {version} by yeyushengfan258, fork by Constantine Travkin",
                "Example=left_ptr", "Hidden=false",
            ])

            cape = plistlib.loads((root / "macOS" / "Future.cape").read_bytes())
            self.assertEqual(cape["CapeName"], "Future")
            self.assertEqual(cape["Identifier"], "com.github.ctravkin.future-cursors.amber")

    def test_mousecape_credits_the_author_of_each_edition(self):
        theme = build.load_theme()
        adapter = build.PLATFORMS["macOS"]
        authors = {"original": "yeyushengfan258", "legacy": "yeyushengfan258", "poise": "Constantine Travkin"}

        def render(_source, size):
            return Image.new("RGBA", (size, size))

        with tempfile.TemporaryDirectory() as workspace:
            for edition, author in authors.items():
                with self.subTest(edition=edition):
                    variant = build.edition_variants(theme, edition)[0]
                    artwork, _ = build.edition_artwork(theme, edition)
                    configuration = build.edition_theme(theme, edition, platform="macOS")
                    adapter.build_variant(configuration, variant, artwork, Path(workspace), render)
                    cape = plistlib.loads((Path(workspace) / f"{variant['name']}.cape").read_bytes())
                    self.assertEqual(cape["Author"], author)
                    self.assertEqual(cape["CapeVersion"], float(theme["release"]["version"].rsplit(".", 1)[0]))
                    self.assertEqual((cape["MinimumVersion"], cape["Version"]), (2.0, 2.0))
                    sizes = [32, 64, 160, 320]
                    self.assertEqual(configuration["macos"]["pixel_sizes"], sizes)
                    for cursor in cape["Cursors"].values():
                        self.assertEqual((cursor["PointsWide"], cursor["PointsHigh"]), (32, 32))
                        for size, png in zip(sizes, cursor["Representations"], strict=True):
                            with Image.open(BytesIO(png)) as strip:
                                self.assertEqual(strip.size, (size, size * cursor["FrameCount"]))
                    if edition == "poise":
                        self.assertEqual(cape["Identifier"], "poise_crimson")


if __name__ == '__main__':
    unittest.main()
