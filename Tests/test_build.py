import math
import plistlib
import re
import tarfile
import tempfile
import unittest
import xml.etree.ElementTree as ET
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
        sources = {v["artwork"] for v in variants if "accent" not in v}
        self.assertEqual({v["artwork"] for v in variants}, sources)
        for edition, settings in theme["editions"].items():
            generated = settings.get("loader", {}).get("roles", {})
            frames = {
                frame for role, cursor in theme["cursors"].items()
                if role not in generated for frame in cursor["frames"]
            }
            frames.update(settings.get("windows", {}).get("role_artwork", {}).values())
            for source in sources:
                with self.subTest(edition=edition, source=source):
                    base, overrides = build.edition_artwork(theme, edition, {"artwork": source})
                    self.assertEqual(set(overrides), set(settings.get("overrides", ())))
                    self.assertTrue(overrides.keys() <= frames)
                    for frame in frames:
                        path = overrides.get(frame, base / frame)
                        self.assertTrue(path.is_file(), path)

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
            self.assertEqual(old["artwork"], base["artwork"])
            self.assertEqual(old.get("accent"), base.get("accent"))
            self.assertEqual(old["name"], base["name"].replace("Future", "Future Legacy", 1))
            self.assertEqual(old["id"], f"legacy.{base['id']}")
            self.assertFalse(old.get("windows_reuses_name"))

    def test_poise_preserves_the_original_accents_and_uses_its_own_shadowless_artwork(self):
        theme = build.load_theme()
        self.assertIn("poise", theme["editions"])
        variants = build.edition_variants(theme, "poise")
        self.assertEqual(len(variants), 10)
        artwork_bases = set()
        for original, poise in zip(theme["variants"], variants, strict=True):
            with self.subTest(variant=poise["id"]):
                self.assertEqual(poise["name"], original["name"].replace("Future", "Poise", 1))
                self.assertEqual(poise["id"], f"poise.{original['id']}")
                self.assertEqual(poise.get("accent"), original.get("accent"))
                self.assertFalse(poise.get("windows_reuses_name"))
                self.assertEqual(build.edition_loader_ramp(theme, "poise", poise), {})
                artwork, overrides = build.edition_artwork(theme, "poise", poise)
                self.assertEqual(artwork, self.root / "Source" / "Artwork" / "Poise" / original["artwork"])
                self.assertEqual(overrides, {})
                artwork_bases.add(artwork)

        loader_roles = theme["editions"]["poise"]["loader"]["roles"]
        used_frames = {frame for role, cursor in theme["cursors"].items() if role not in loader_roles
                       for frame in cursor["frames"]}
        for artwork in artwork_bases:
            for frame in used_frames:
                with self.subTest(artwork=artwork.name, frame=frame):
                    source = (artwork / frame).read_text(encoding="utf-8")
                    self.assertNotRegex(source, r"<(?:\w+:)?filter\b|\bfilter\s*[:=]")

    def test_legacy_replaces_nine_static_frames_for_each_artwork_base(self):
        theme = build.load_theme()
        expected = {
            "col-resize", "crosshair", "fleur", "pencil", "row-resize",
            "size_bdiag", "size_fdiag", "size_hor", "size_ver",
        }
        for variant in build.edition_variants(theme, "legacy"):
            with self.subTest(variant=variant["id"]):
                base, overrides = build.edition_artwork(theme, "legacy", variant)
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
            dark = build.edition_theme(theme, edition, "Dark-Gray")
            light = build.edition_theme(theme, edition, "Light-Amber")
            expected_dark_copy = [4, 4] if edition == "poise" else [7, 5]
            self.assertEqual(dark["cursors"]["copy"]["hotspots"][0], expected_dark_copy)
            self.assertEqual(light["cursors"]["copy"]["hotspots"][0], [4, 4] if edition == "poise" else [6, 5])
            expected_up = [(16, 10), (64, 39), (128, 78)] if edition == "poise" else [(16, 9), (64, 35), (128, 70)]
            self.assertEqual(cursor_hotspots(dark, "up-arrow", [32, 128, 256]), expected_up)

    def test_poise_selection_roles_inherit_the_hand_hotspot_on_windows(self):
        from Source.Platforms.windows import cursor_hotspots, cursor_sizes

        manifest = build.load_theme()
        for variant in build.edition_variants(manifest, "poise"):
            artwork, _ = build.edition_artwork(manifest, "poise", variant)
            for platform in ("Windows", "Linux", "macOS"):
                config = build.edition_theme(manifest, "poise", variant["artwork"], platform=platform)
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
        roles = ("alias", "context-menu", "copy", "help", "no-drop", "progress")
        for artwork in {variant["artwork"] for variant in theme["variants"]}:
            cursors = build.edition_theme(theme, "poise", artwork)["cursors"]
            self.assertEqual(cursors["default"]["hotspot_32"], [4, 4])
            self.assertEqual(cursors["default"]["hotspots"], [[4, 4], [5, 5], [6, 6], [8, 8]])
            self.assertEqual(cursors["right_ptr"]["hotspot_32"], [28, 4])
            self.assertEqual(cursors["center_ptr"]["hotspot_32"], [14, 7])
            for role in roles:
                with self.subTest(artwork=artwork, role=role):
                    self.assertEqual(cursors[role]["hotspot_32"], [4, 4])
                    self.assertEqual(cursors[role]["hotspots"], cursors["default"]["hotspots"])

    def test_poise_arrow_variants_preserve_the_approved_geometry(self):
        theme = build.load_theme()
        pointer_with_indicator = ("alias", "context-menu", "copy", "help", "no-drop")
        for variant in {variant["artwork"]: variant for variant in theme["variants"]}.values():
            artwork, _ = build.edition_artwork(theme, "poise", variant)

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
            self.assertEqual(ET.tostring(arrow("center_ptr.svg")).strip(), ET.tostring(default[0]).strip())

    def test_poise_badges_preserve_layout_and_stroke_weights(self):
        theme = build.load_theme()
        expected = tuple(theme["editions"]["poise"]["loader"]["roles"]["progress"]["center"])
        roles = ("alias", "context-menu", "copy", "help", "no-drop", "dnd-no-drop", "not-allowed")
        prohibition_roles = {"no-drop", "dnd-no-drop", "not-allowed"}
        strokes = {"help": ("question", "1.5"), "copy": ("plus", "1.5"),
                   "context-menu": ("menu-bars", "1.25")}
        artwork_bases = {build.edition_artwork(theme, "poise", variant)[0] for variant in theme["variants"]}
        for artwork in sorted(artwork_bases):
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
                        self.assertEqual(symbol.get("stroke"), "#d90813")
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
        for path in (self.root / "Source/Artwork/Poise").glob("*/alias.svg"):
            with self.subTest(path=path):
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
        bases = {build.edition_artwork(theme, "poise", variant)[0] for variant in theme["variants"]}
        for base in sorted(bases):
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
        bases = {build.edition_artwork(theme, "poise", variant)[0] for variant in theme["variants"]}
        reference = ET.parse(build.ARTWORK / "Poise" / "Light-Amber" / "pirate.svg")
        for artwork in sorted(bases):
            with self.subTest(artwork=artwork.name):
                svg = ET.parse(artwork / "pirate.svg").getroot()
                self.assertEqual(ET.tostring(svg), ET.tostring(reference.getroot()))
                self.assertEqual([part.get("id") for part in svg], ["skull", "left-eye", "right-eye", "nose"])
                self.assertEqual([part.get("fill") for part in svg], ["#d90813"] + ["#f8f7f4"] * 3)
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
        plan = build.render_plan(build.load_theme(), ['Linux', 'macOS'])
        self.assertEqual(plan['default.svg'], {32, 40, 48, 64})
        self.assertEqual(plan['wait-23.svg'], {32, 40, 48, 64})
        self.assertNotIn(256, plan['default.svg'])

    def test_new_accents_reach_static_and_animated_artwork(self):
        theme = build.load_theme()
        names = {
            "black-amber", "black-cyan", "scarlet", "black-scarlet", "violet", "black-violet",
        }
        variants = {variant["id"]: variant for variant in theme["variants"] if "accent" in variant}
        self.assertEqual(set(variants), names)
        for name, variant in variants.items():
            with self.subTest(variant=name):
                artwork = self.root / "Source" / "Artwork" / "Future Original" / variant["artwork"]
                accent = variant["accent"].lower()
                for filename in ("default.svg", "progress-08.svg", "wait-08.svg", "fleur.svg"):
                    original = (artwork / filename).read_text(encoding="utf-8")
                    themed = build.apply_accent(original, variant)
                    self.assertIn(accent, themed)
                    self.assertNotIn("fill=\"#ffb900\"", themed)
                stop = (artwork / "not-allowed.svg").read_text(encoding="utf-8")
                self.assertEqual(build.apply_accent(stop, variant), stop)

    def test_dark_animation_uses_one_accent_without_recoloring_svg_metadata(self):
        variant = {"artwork": "Dark-Gray", "accent": "#7046FA"}
        svg = '<g pagecolor="#c8c8c8" style="fill:#c8c8c8;stroke:#000000" fill="#646464" />'
        themed = build.apply_accent(svg, variant)
        self.assertEqual(themed, '<g pagecolor="#c8c8c8" style="fill:#7046fa;stroke:#000000" fill="#7046fa" />')

    def test_only_colored_original_themes_receive_six_loader_steps(self):
        theme = build.load_theme()
        variants = build.edition_variants(theme, "original")
        colored = [variant for variant in variants if build.edition_loader_ramp(theme, "original", variant)]
        self.assertEqual(len(colored), 8)
        for variant in colored:
            ramp = build.edition_loader_ramp(theme, "original", variant)
            self.assertEqual(len(set(ramp.values())), 6)
            source = variant.get("accent", {"Light-Amber": "#FFBA00", "Light-Cyan": "#23AFC8"}.get(variant["artwork"]))
            self.assertEqual(ramp["#a0a0a0"], source.lower())
            self.assertFalse(build.edition_loader_ramp(theme, "legacy", variant))

    def test_loader_ramp_recolors_segments_without_touching_the_pointer(self):
        from Source.loader_colors import apply_loader_ramp

        theme = build.load_theme()
        cyan = next(variant for variant in theme["variants"] if variant["id"] == "cyan")
        artwork = self.root / "Source" / "Artwork" / "Future Original"
        source = (artwork / "Light-Cyan" / "progress-12.svg").read_text(encoding="utf-8")
        ref = (artwork / "Light-Graphite" / "progress-12.svg").read_text(encoding="utf-8")
        ramp = build.edition_loader_ramp(theme, "original", cyan)
        original = {node.get("id"): node for node in ET.fromstring(source).iter() if node.get("id")}
        recolored = {node.get("id"): node for node in ET.fromstring(apply_loader_ramp(source, ref, ramp)).iter() if node.get("id")}
        self.assertEqual(ET.tostring(original["g21"]), ET.tostring(recolored["g21"]))
        self.assertIn(f"fill:{ramp['#787878']}", recolored["g1897"].get("style"))
        self.assertIn("fill-opacity:1", recolored["g1897"].get("style"))

    def test_base_theme_name_reaches_the_three_platform_packages(self):
        theme = build.load_theme()
        amber = next(variant for variant in theme["variants"] if variant["id"] == "amber")
        artwork = self.root / "Source" / "Artwork" / "Future Original" / amber["artwork"]

        def render(_source, size):
            return Image.new("RGBA", (size, size))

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
            self.assertEqual(index.read_text(encoding="utf-8").splitlines(), ["[Icon Theme]", "Name=Future"])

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
                    artwork, _ = build.edition_artwork(theme, edition, variant)
                    configuration = build.edition_theme(theme, edition, variant["artwork"], platform="macOS")
                    adapter.build_variant(configuration, variant, artwork, Path(workspace), render)
                    cape = plistlib.loads((Path(workspace) / f"{variant['name']}.cape").read_bytes())
                    self.assertEqual(cape["Author"], author)


if __name__ == '__main__':
    unittest.main()
