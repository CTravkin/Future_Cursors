"""Build cursor themes for Windows, Linux, and macOS."""

import argparse
import gzip
import math
import os
import re
import shutil
import subprocess
import tarfile
import tempfile
import tomllib
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from typing import NamedTuple

from PIL import Image, ImageChops, ImageDraw

from Source.loader_colors import LOADER_GRAYS, loader_ramp
from Source.Platforms import linux, macos, windows
from Source.Poise.arrows import tip_cursor, tip_inset
from Source.Poise.loader import animation_sources, animation_theme
from Source.Poise.outline import CELL_CENTER, PoiseOutline


ET.register_namespace("", "http://www.w3.org/2000/svg")
ET.register_namespace("xlink", "http://www.w3.org/1999/xlink")

SOURCE = Path(__file__).resolve().parent
ROOT = SOURCE.parent
ARTWORK = SOURCE / "Artwork"
PLATFORMS = {"Windows": windows, "Linux": linux, "macOS": macos}
DETAIL_SAMPLES = 8
POISE_FOUR_WAY = {"fleur.svg", "all-scroll.svg"}
POISE_LOGOS = {"wayland-cursor.svg", "x-cursor.svg"}
RESIZE_TURNS = {"size_ver.svg": "size_hor.svg", "row-resize.svg": "col-resize.svg",
                "size_bdiag.svg": "size_fdiag.svg"}
POISE_RESIZE = set(RESIZE_TURNS) | set(RESIZE_TURNS.values())
POISE_SIDES = ("right_side.svg", "top_side.svg", "left_side.svg", "bottom_side.svg")
POISE_CORNERS = ("top_right_corner.svg", "top_left_corner.svg", "bottom_left_corner.svg", "bottom_right_corner.svg")
POISE_EDGES = set(POISE_SIDES + POISE_CORNERS)
POISE_CENTERED = POISE_RESIZE | POISE_EDGES | POISE_FOUR_WAY | {"crosshair.svg", "center_ptr.svg"}
QUARTER_TURNS = (Image.Transpose.ROTATE_90, Image.Transpose.ROTATE_180, Image.Transpose.ROTATE_270)
POISE_TURNS = {
    target: (source, Image.Transpose.ROTATE_90)
    for target, source in {**RESIZE_TURNS, "vertical-text.svg": "text.svg"}.items()
}
POISE_TURNS.update({
    target: (family[0], turn)
    for family in (POISE_SIDES, POISE_CORNERS)
    for target, turn in zip(family[1:], QUARTER_TURNS, strict=True)
})
PROGRESS_ARROW = "progress-arrow.svg"
STYLE_PAINT = re.compile(r"((?:^|;\s*)(?:fill|stroke)\s*:\s*)(#[\da-fA-F]{3,6})\b")


def load_theme():
    with (SOURCE / "theme.toml").open("rb") as source:
        theme = tomllib.load(source)
    with (SOURCE / "palettes.toml").open("rb") as palettes:
        colors = tomllib.load(palettes)
    theme["variants"] = [
        {**variant, **theme["future"], "repository": theme["release"]["repository"]}
        for variant in colors["variants"]
    ]
    theme["editions"]["poise"]["accents"] = colors["poise"]
    return theme


def archive_names(version, edition):
    if not re.fullmatch(r"(?:(?:0|[1-9][0-9]*)\.){2}(?:0|[1-9][0-9]*)", version):
        raise ValueError("Expected a version such as 0.1.0")
    return {
        platform: f"{edition.replace(' ', '_')}_{platform}_{version}." + ("tar.gz" if platform == "Linux" else "zip")
        for platform in PLATFORMS
    }


def edition_variants(theme, edition):
    if edition == "original":
        return theme["variants"]
    settings = theme["editions"][edition]
    prefix = settings["name"]
    attribution = {"author": settings["author"]} if "author" in settings else {}
    if edition == "poise":
        return [
            {
                **attribution,
                "id": f"poise_{color.lower()}{'_dark' if dark else ''}",
                "repository": theme["release"]["repository"],
                "name": f"{prefix} {color}" + (" Dark" if dark else ""),
                "dark": dark,
                "accent": accent,
                "windows_reuses_name": False,
            }
            for color, accent in settings["accents"].items()
            for dark in (False, True)
        ]
    return [
        {
            **variant,
            **attribution,
            "id": f"{edition}.{variant['id']}",
            "name": prefix + variant["name"].removeprefix("Future"),
            "windows_reuses_name": False,
        }
        for variant in theme["variants"]
    ]


def edition_artwork(theme, edition):
    settings = theme["editions"][edition]
    base = ARTWORK / settings["artwork_base"]
    overrides = {
        filename: ARTWORK / settings["name"] / filename
        for filename in settings.get("overrides", ())
    }
    return base, overrides


def edition_theme(theme, edition, *, platform=None):
    settings = theme["editions"][edition]
    linux_sizes = None
    if platform == "Linux":
        linux_sizes = settings.get("linux", {}).get("nominal_sizes", theme["linux"]["nominal_sizes"])
    if linux_sizes is not None:
        if not linux_sizes or any(type(n) is not int or not 12 <= n <= 240 for n in linux_sizes):
            raise ValueError("Expected Xcursor nominal sizes from 12 to 240")
        inherited_sizes = theme["pixel_sizes"]
        nominal = sorted(set(linux_sizes))
        theme = {**theme, "nominal_sizes": nominal, "pixel_sizes": [round(n * 32 / 24) for n in nominal]}
    if aliases := settings.get("aliases", theme["linux"]["future_aliases"]):
        theme = {**theme, "aliases": {**theme["aliases"], **aliases}}
    if windows := settings.get("windows"):
        roles = {**theme["windows"]["roles"], **windows.get("roles", {})}
        theme = {**theme, "windows": {**theme["windows"], **windows, "roles": roles}}
    if platform in (None, "macOS") and (macos := settings.get("macos")):
        roles = {**theme["macos"]["roles"], **macos.get("roles", {})}
        directions = {}
        for identifier, (pair, direction) in macos.get("single", {}).items():
            roles[identifier] = pair
            directions[identifier] = direction
        theme = {**theme, "macos": {**theme["macos"], **macos, "roles": roles, "directions": directions}}
    hotspots = {
        **theme.get("hotspots_32", {}),
        **settings.get("hotspots_32", {}),
    }
    cursors = theme["cursors"].copy()
    authored = {}
    if linux_sizes is not None:
        if edition != "poise":
            for role, point in theme["linux"]["future_anchors"].items():
                if role in cursors:
                    authored[role] = dict(zip(inherited_sizes, cursors[role]["hotspots"], strict=True))
                    hotspots[role] = point
        # The remaining inherited roles have centered hotspots at every size.
        for role, cursor in cursors.items():
            if role not in hotspots and role not in settings.get("omit_cursors", ()):
                if cursor["hotspots"] != [[n // 2] * 2 for n in inherited_sizes]:
                    raise ValueError(f"Missing scalable hotspot for {role}")
                hotspots[role] = [16, 16]
    for role, point in theme["macos"].get("static", {}).items():
        cursors[role] = {"frames": [f"{role}.svg"], "delays": [0]}
        hotspots[role] = point
    if counting := theme["macos"].get("counting"):
        for role, order in counting["sequences"].items():
            cursors[role] = {
                "frames": [counting["frames"][i] for i in order],
                "delays": [counting["frame_ms"]] * len(order),
            }
            hotspots[role] = hotspots["openhand"]
    for role, (x, y) in hotspots.items():
        point = [x, y]
        centered = linux_sizes and point == [16, 16]
        quantize = int if centered or role in settings.get("pixel_center_roles", ()) else round
        # A centered axis on an odd canvas falls in the middle pixel. Rounding
        # half to even can move a directional tip off its shaft.
        center_axis = linux_sizes is not None and edition != "poise"
        cursors[role] = {
            **cursors[role],
            "hotspot_32": point,
            "hotspots": [
                [size // 2 if center_axis and coord == 16 else quantize(coord * size / 32) for coord in point]
                for size in theme["pixel_sizes"]
            ],
        }
        if role in authored:
            cursors[role]["hotspots"] = [
                authored[role].get(size, point) for size, point in
                zip(theme["pixel_sizes"], cursors[role]["hotspots"], strict=True)
            ]
        if quantize is int:
            cursors[role]["pixel_center"] = True
    for role in settings.get("omit_cursors", ()):
        del cursors[role]
    if edition == "poise":
        sizes = set(theme["pixel_sizes"]) | set(theme["windows"]["static_sizes"])
        points = {n: (n // 2, tip_inset(n)) for n in sizes}
        cursors["center_ptr"]["raster_hotspots"] = points
        cursors["center_ptr"]["hotspots"] = [list(points[n]) for n in theme["pixel_sizes"]]
    if platform == "Linux":
        linux_settings = settings.get("linux", {})
        if edition != "poise":
            for role, step in theme["linux"]["future_tip_steps"].items():
                if role in cursors:
                    cursors[role] = {**cursors[role], "tip_step": step}
        for role in linux_settings.get("diagonal_tools", ()):
            cursors[role] = {**cursors[role], "tip_step": (1, -1)}
        for role, (pair, direction) in linux_settings.get("single", {}).items():
            cursors[role] = tip_cursor(cursors[pair], direction, theme["pixel_sizes"])
    if platform in (None, "Windows") and (role_artwork := theme["windows"].get("role_artwork")):
        roles = theme["windows"]["roles"].copy()
        for role, frame in role_artwork.items():
            cursors[role] = {**cursors[roles[role]], "frames": [frame]}
            roles[role] = role
        theme = {**theme, "windows": {**theme["windows"], "roles": roles}}
    themed = {**theme, "cursors": cursors}
    if settings.get("loader"):
        return animation_theme(themed, settings["loader"], platform)
    return themed


def edition_loader_ramp(theme, edition, variant):
    settings = theme["editions"][edition].get("loader_ramp")
    if not settings:
        return {}
    color = variant.get("loader", variant["accent"])
    if color == LOADER_GRAYS[3]:
        return dict(zip(LOADER_GRAYS, LOADER_GRAYS))
    return loader_ramp(color, settings["step"])


def edition_loader_colors(theme, edition, variant):
    if edition == "legacy":
        return dict.fromkeys(LOADER_GRAYS, variant["accent"])
    return edition_loader_ramp(theme, edition, variant)


def render_plan(theme, platforms):
    cursors = theme["cursors"]
    plan = {}
    for platform in platforms:
        if platform == "Windows":
            sources = set(theme["windows"]["roles"].values())
            source_sizes = ((name, windows.cursor_sizes(theme, name)) for name in sources)
        elif platform == "Linux":
            source_sizes = ((name, theme["pixel_sizes"]) for name in cursors)
            # Custom Xcursor sizes may omit the frame used by Cinnamon.
            if "default" in cursors:
                plan.setdefault(cursors["default"]["frames"][0], set()).add(linux.THUMBNAIL_SOURCE_SIZE)
        else:
            sources = set(theme["macos"]["roles"].values())
            source_sizes = ((name, theme["macos"]["pixel_sizes"]) for name in sources)

        for name, sizes in source_sizes:
            for filename in cursors[name]["frames"]:
                plan.setdefault(filename, set()).update(sizes)
    return plan


def frame_sources(artwork, filenames, overrides=None, generated=None):
    """Resolve each frame before coloring, including the shared historical arrow."""
    overrides = overrides or {}
    generated = generated or {}
    arrow = None
    for filename in filenames:
        if filename in generated:
            yield filename, generated[filename]
            continue
        source = overrides.get(filename, artwork / filename)
        if re.fullmatch(r"progress-\d{2}\.svg", filename):
            if arrow is None:
                arrow = ET.parse(artwork / PROGRESS_ARROW).getroot()
            frame = ET.parse(source).getroot()
            frame[:0] = list(arrow)
            yield filename, ET.tostring(frame, encoding="unicode")
        else:
            yield filename, source.read_text(encoding="utf-8")


def apply_palette(svg, variant, ramp=None):
    """Map the editable light SVG paints to a palette without switching geometry."""
    accent = variant["accent"].lower()
    if not re.fullmatch(r"#[0-9a-f]{6}", accent):
        raise ValueError(f"Invalid SVG accent: {accent}")
    colors = {"#ffb900": accent, **(ramp or {})}
    if accent not in ("#ffb900", "#23afc8"):
        colors["#f67400"] = accent
    if variant["dark"]:
        colors.update({
            "#151515": "#fefefe", "#ffffff": "#151515", "#fff": "#151515",
            "#fefefe": "#151515", "#fffffe": "#151515",
            "#181818": "#f8f7f4", "#f8f7f4": "#181818",
        })

    def paint(node):
        style = node.get("style", "")
        if node.tag.endswith("}mask") or node.get("filter") or "filter:" in style:
            return
        # Fixed group paint is inherited, but children can override it with an accent.
        if not node.attrib.pop("data-fixed", None):
            for key in ("fill", "stroke"):
                value = node.get(key, "").lower()
                if value in colors:
                    node.set(key, colors[value])
            if style:
                node.set("style", STYLE_PAINT.sub(lambda m: m[1] + colors.get(m[2].lower(), m[2]), style))
        for child in node:
            paint(child)

    root = ET.fromstring(svg)
    paint(root)
    return ET.tostring(root, encoding="unicode")


class _Magnifier(NamedTuple):
    center: float
    end: float
    half_width: float
    accent_x: float
    accent_y: float
    radius: float


def _pixel_center(center, size):
    # Return the center of the containing pixel in 32 px artwork coordinates.
    return (math.floor(center * size / 32) + .5) * 32 / size


def _cell_render_sources(target, sizes):
    # Move the whole cross before sampling, including the asymmetric clipped
    # accent. The original SVG and its fractional KDE hotspot stay together.
    tree = ET.parse(target)
    sources = {}
    for size in sorted(sizes):
        offset = CELL_CENTER - _pixel_center(CELL_CENTER, size)
        source = target
        if offset:
            source = target.with_stem(f"{target.stem}-raster-{size}")
            tree.getroot().set("viewBox", f"{offset} {offset} 32 32")
            tree.write(source, encoding="utf-8")
        sources.setdefault(source, []).append(size)
    return sources


def _magnifier_render_sources(target, sizes):
    tree = ET.parse(target)
    group = tree.find("./*[@id='magnifier']")
    x, y = map(float, group.get("transform").removeprefix("translate(").removesuffix(")").split())
    if x != y:
        raise ValueError("The Poise magnifier axis must follow the canvas diagonal")
    # The accent is off axis. Export a plain body for the symmetry pass,
    # including the same per-size hotspot adjustments as the colored SVG.
    face = group.find(".//*[@id='face']")
    handle = face.find("./*[@id='handle']")
    accent = face.find("./*[@id='accent']")
    half = float(handle.get("rx"))
    geometry = _Magnifier(x, float(handle.get("width")) - half, half,
                          *(float(accent.get(k)) for k in ("cx", "cy", "r")))
    placements = {}
    for size in sorted(sizes):
        placements.setdefault(_pixel_center(x, size), []).append(size)
    sources = {}
    bodies = {}
    for offset, group_sizes in placements.items():
        group.set("transform", f"translate({offset:.12g} {offset:.12g})")
        source = target
        if offset != x:
            source = target.with_stem(f"{target.stem}-raster-{group_sizes[0]}")
            tree.write(source, encoding="utf-8")
        sources[source] = group_sizes
        body = source.with_stem(f"{source.stem}-body")
        face.remove(accent)
        tree.write(body, encoding="utf-8")
        face.append(accent)
        bodies[body] = group_sizes
    return sources, bodies, geometry


def _mirror_quadrant(image):
    size = image.width
    half = size // 2
    # Include the middle row of odd-sized tiles in the horizontal pass.
    quarter = image.crop((0, 0, half, size - half))
    image.paste(quarter.transpose(Image.Transpose.FLIP_LEFT_RIGHT), (size - half, 0))
    top = image.crop((0, 0, size, half))
    image.paste(top.transpose(Image.Transpose.FLIP_TOP_BOTTOM), (0, size - half))


def _align_edge(image, name):
    # The stroke crosses the hotspot. Reflect only across the direction of travel.
    size = image.width
    if name.endswith("_side.svg"):
        if name in ("right_side.svg", "left_side.svg"):
            half = image.crop((0, 0, size, size // 2))
            image.paste(half.transpose(Image.Transpose.FLIP_TOP_BOTTOM), (0, size - size // 2))
        else:
            half = image.crop((0, 0, size // 2, size))
            image.paste(half.transpose(Image.Transpose.FLIP_LEFT_RIGHT), (size - size // 2, 0))
    else:
        last = size - 1
        mask = Image.new("1", image.size)
        ImageDraw.Draw(mask).polygon(((0, 0), (last, 0), (0, last)), 1)
        if name in ("top_right_corner.svg", "bottom_left_corner.svg"):
            image.paste(image.transpose(Image.Transpose.TRANSVERSE), mask=mask)
        else:
            image.paste(image.transpose(Image.Transpose.TRANSPOSE), mask=mask.transpose(Image.Transpose.FLIP_LEFT_RIGHT))


def _reflect_diagonally(tile):
    last = tile.width - 1
    triangle = Image.new("1", tile.size)
    ImageDraw.Draw(triangle).polygon(((0, 0), (0, last), (last, last)), 1)
    tile.paste(tile.transpose(Image.Transpose.TRANSPOSE), mask=triangle)
    return triangle


def _centered_tile(source, size):
    # Work on an odd square about the hotspot. For even canvases remove
    # half a pixel of transparent overscan on each side before sampling.
    side = size if size % 2 else size - 1
    edge = (size - side) * DETAIL_SAMPLES // 2
    tile = source.crop((edge, edge, source.width - edge, source.height - edge))
    return tile.convert("RGBA").resize((side, side), Image.Resampling.BOX)


def _place_tile(tile, size):
    # Restore the canvas after all reflections and rotations. The extra
    # pixel at the origin puts the axis at floor(size / 2) + 0.5.
    if size == tile.width:
        return tile
    image = Image.new("RGBA", (size, size))
    image.paste(tile, (1, 1))
    return image


def _centered_raster(source, size, name):
    tile = _centered_tile(source, size)
    if name == "center_ptr.svg":
        half = tile.width // 2
        left = tile.crop((0, 0, half, tile.height))
        tile.paste(left.transpose(Image.Transpose.FLIP_LEFT_RIGHT), (half + 1, 0))
    elif name in POISE_EDGES:
        _align_edge(tile, name)
    else:
        _align_resize(tile, name)
    image = _place_tile(tile, size)
    if name == "crosshair.svg":
        center = size // 2
        bounds = image.getbbox()
        if (not bounds or image.getpixel((center, center))[3]
                or bounds[0] + bounds[2] != 2 * center + 1
                or bounds[1] + bounds[3] != 2 * center + 1):
            raise ValueError(f"Poise crosshair does not surround the hotspot pixel at {size} px")
    return image


def _align_resize(image, name):
    if name in POISE_FOUR_WAY or name == "crosshair.svg":
        _reflect_diagonally(image)
        _mirror_quadrant(image)
        return

    # Use the same octant of the 5 px dot at every angle. Its bounding
    # square ends inside the clear gap, including at the smallest size.
    if name.startswith("size_"):
        start = image.width * 27 // 64
        end = image.width - start
        dot = image.crop((start, start, end, end))
        _reflect_diagonally(dot)
        _mirror_quadrant(dot)
        image.paste(dot, (start, start))
    if name in ("size_fdiag.svg", "size_bdiag.svg"):
        mask = _reflect_diagonally(image).transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        image.paste(image.transpose(Image.Transpose.ROTATE_180), mask=mask)
    else:
        _mirror_quadrant(image)


def _align_magnifier(path, body, size, geometry, plus):
    # Mirror the lens and handle across the diagonal through the sign.
    with Image.open(body) as source:
        # Average coverage in premultiplied alpha. Rendering directly at 1x
        # blends the face into the accent twice along the shared clip edge.
        image = source.convert("RGBA").resize((size, size), Image.Resampling.BOX)
    c = _pixel_center(geometry.center, size) * size / 32
    r = 4.1 * size / 32
    mask = Image.new("1", image.size)
    draw = ImageDraw.Draw(mask)
    draw.polygon([(0, 0), (size, 0), (size, size)], fill=1)
    if not plus:
        lo, hi = math.floor(c - r), math.ceil(c + r) - 1
        draw.rectangle((lo, lo, hi, hi), fill=0)
    image.paste(image.transpose(Image.Transpose.TRANSPOSE), mask=mask)
    # Keep the colored render only where pixels can touch both the accent
    # circle and its handle clip. Include half a pixel diagonal for coverage.
    with Image.open(path) as source:
        colored = source.convert("RGBA").resize((size, size), Image.Resampling.BOX)
    colored.putalpha(image.getchannel("A"))
    coverage = Image.new("1", image.size)
    unit = 32 / size / math.sqrt(2)
    for y in range(int(c), size):
        for x in range(int(c), size):
            u = (x + y + 1 - 2 * c) * unit
            v = (y - x) * unit
            if (math.hypot(u - geometry.accent_x, v - geometry.accent_y) <= geometry.radius + unit
                    and math.hypot(max(0, u - geometry.end), v) <= geometry.half_width + unit):
                coverage.putpixel((x, y), 1)
    image.paste(colored, mask=coverage)
    image.save(path)


def _text_silhouettes(target, sizes):
    # Keep the native coverage of the single outside stroke. Compositing
    # the inset stroke directly at 1x would darken partially covered edges.
    tree = ET.parse(target)
    mark = tree.find(".//*[@id='mark']")
    mark.remove(mark.find("./*[@id='inner-edge']"))
    outer = mark.find("./*[@id='outline']")
    mark.remove(outer)
    mark.append(outer)
    for size in sorted(sizes):
        # Match the half-pixel translation of the supersampled fill at 1x.
        offset = 0 if size % 2 else -16 / size
        tree.getroot().set("viewBox", f"{offset} {offset} 32 32")
        path = target.with_stem(f"{target.stem}-silhouette-{size}")
        tree.write(path, encoding="utf-8")
        yield path, [size]


def _align_poise_text_frames(outputs, silhouettes):
    # Preserve the original alpha at native size while sampling the new
    # interior in detail. Reflect one quadrant for matching opposite marks.
    sizes = {size for name, size in outputs if name in ("text.svg", "vertical-text.svg")}
    for size in sizes:
        upright = outputs.get(("text.svg", size))
        sideways = outputs.get(("vertical-text.svg", size))
        path = upright or sideways
        with Image.open(path) as source, Image.open(silhouettes[path]) as mask:
            image = _centered_tile(source, size)
            pad = size - image.width
            coverage = mask.convert("RGBA").crop((pad, pad, size, size))
            alpha = coverage.getchannel("A")
            # Keep native RGB too wherever either render has no coverage.
            overlap = ImageChops.darker(alpha, image.getchannel("A"))
            image.paste(coverage, mask=overlap.point(lambda a: 0 if a else 255))
            image.putalpha(alpha)
        if not upright:
            image = image.transpose(Image.Transpose.ROTATE_270)
        _mirror_quadrant(image)
        if upright:
            _place_tile(image, size).save(upright)
        if sideways:
            _place_tile(image.transpose(Image.Transpose.ROTATE_90), size).save(sideways)


class InkscapeFrames:
    def __init__(self, executable, artwork, working, plan, variant=None, overrides=None, ramp=None, outline=None,
                 generated=None):
        working.mkdir()
        profile = working / "profile"
        profile.mkdir()
        self.svg_sources = {}
        self.outputs = {}
        magnifiers = {}
        bodies = {}
        silhouettes = {}
        commands = []
        # Render the common pointer once per size, including animation-only sizes.
        # Keep the complete SVG for KDE and rasterize the separate overlay at native resolution.
        overlays = set()
        detail = set()
        if outline is not None:
            detail = {"cell.svg", "color-picker.svg", "draft.svg", "pencil.svg", "default.svg",
                      "right_ptr.svg", "pirate.svg", *POISE_LOGOS, *POISE_CENTERED}
            overlays = {name for name in plan if name.startswith("progress-") or name in
                        {"alias.svg", "context-menu.svg", "copy.svg", "help.svg", "no-drop.svg", "poof.svg"}}
            if overlays:
                sizes = set(plan.get("default.svg", ())).union(*(plan[name] for name in overlays))
                plan = {**plan, "default.svg": sizes}
        rotated = {}
        sources = frame_sources(artwork, sorted(plan), overrides, generated)
        for index, (filename, svg) in enumerate(sources):
            sizes = plan[filename]
            source_id = f"art-{index}"
            svg_name = f"{source_id}.svg"
            target = working / svg_name
            self.svg_sources[filename] = target
            if variant:
                svg = apply_palette(svg, variant, ramp if filename.startswith(("wait-", "progress-")) else None)
            if outline is not None:
                svg = outline.apply(svg)
            target.write_bytes(svg.encode("utf-8"))
            # Ship each SVG with KDE, but rotate the aligned pixels at shared sizes.
            if outline is not None and filename in POISE_TURNS:
                original, _ = POISE_TURNS[filename]
                shared = set(sizes).intersection(plan.get(original, ()))
                for size in shared:
                    rotated[filename, size] = working / f"{source_id}-{size}.png"
                sizes = set(sizes) - shared
                if not sizes:
                    continue
            render_sources = {target: sorted(sizes)}
            plain = {}
            masks = {}
            if filename in overlays:
                overlay = ET.parse(target)
                root = overlay.getroot()
                root.remove(root.find("./*[@id='arrow']"))
                layer = working / f"{source_id}-overlay.svg"
                overlay.write(layer, encoding="utf-8")
                render_sources = {layer: sorted(sizes)}
            elif outline is not None and filename == "cell.svg":
                render_sources = _cell_render_sources(target, sizes)
            elif outline is not None and filename in ("zoom-in.svg", "zoom-out.svg"):
                render_sources, plain, magnifiers[filename] = _magnifier_render_sources(target, sizes)
                render_sources.update(plain)
            elif outline is not None and filename in ("text.svg", "vertical-text.svg"):
                masks = dict(_text_silhouettes(target, sizes))
                render_sources.update(masks)
            for render_source, render_sizes in render_sources.items():
                actions = [f"file-open:{render_source.name}"]
                for size in render_sizes:
                    path = working / f"{source_id}-{size}.png"
                    pixels = size
                    if render_source in plain:
                        bodies[path] = working / f"{source_id}-body-{size}.png"
                        path = bodies[path]
                        pixels *= DETAIL_SAMPLES
                    elif render_source in masks:
                        silhouettes[path] = working / f"{source_id}-alpha-{size}.png"
                        path = silhouettes[path]
                    else:
                        self.outputs[(filename, size)] = path
                        if filename in magnifiers or masks or filename in detail:
                            pixels *= DETAIL_SAMPLES
                    actions.extend((
                        f"export-width:{pixels}",
                        f"export-height:{pixels}",
                        f"export-filename:{path.name}",
                        "export-do",
                    ))
                actions.append("file-close")
                commands.append(";".join(actions))

        completed = subprocess.run(
            [executable, "--shell"],
            input="\n".join(commands) + "\n",
            text=True,
            encoding="utf-8",
            errors="replace",
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            cwd=working,
            env={
                **os.environ,
                "INKSCAPE_PROFILE_DIR": str(profile),
                "XDG_CONFIG_HOME": str(profile),
                "XDG_DATA_HOME": str(profile),
            },
            timeout=420,
        )
        missing = [f"{name} @ {size}px" for (name, size), path in self.outputs.items() if not path.is_file()]
        missing.extend(path.name for path in silhouettes.values() if not path.is_file())
        missing.extend(path.name for path in bodies.values() if not path.is_file())
        if completed.returncode or missing:
            summary = ", ".join(missing[:8])
            raise RuntimeError(f"Inkscape rendering failed ({completed.returncode}); missing: {summary}\n"
                               f"{completed.stderr[-3000:]}")
        if outline is not None:
            _align_poise_text_frames(self.outputs, silhouettes)
            for (name, size), path in self.outputs.items():
                if name in magnifiers:
                    _align_magnifier(path, bodies[path], size, magnifiers[name], name == "zoom-in.svg")
                elif name in detail:
                    with Image.open(path) as source:
                        if name in POISE_CENTERED:
                            image = _centered_raster(source, size, name)
                        else:
                            image = source.convert("RGBA").resize((size, size), Image.Resampling.BOX)
                    if name in POISE_LOGOS:
                        # Both discs are symmetric. Only the X also has half-turn symmetry.
                        alpha = image.getchannel("A")
                        _mirror_quadrant(alpha)
                        image.putalpha(alpha)
                        if name == "x-cursor.svg":
                            top = image.crop((0, 0, size, size // 2))
                            image.paste(top.transpose(Image.Transpose.ROTATE_180), (0, size - size // 2))
                            if size % 2:
                                mid = size // 2
                                left = image.crop((0, mid, mid, mid + 1))
                                image.paste(left.transpose(Image.Transpose.FLIP_LEFT_RIGHT), (mid + 1, mid))
                    elif name == "pirate.svg":
                        # Keep both tooth gaps and the face symmetric after antialiasing.
                        half = size // 2
                        left = image.crop((0, 0, half, size))
                        image.paste(left.transpose(Image.Transpose.FLIP_LEFT_RIGHT), (size - half, 0))
                    image.save(path)
            for (name, size), path in rotated.items():
                original, turn = POISE_TURNS[name]
                image = self(Path(original), size)
                pad = 1 - size % 2
                tile = image.crop((pad, pad, size, size))
                _place_tile(tile.transpose(turn), size).save(path)
            self.outputs.update(rotated)
            for name in overlays:
                for size in plan[name]:
                    image = self(Path("default.svg"), size)
                    image.alpha_composite(self(Path(name), size))
                    image.save(self.outputs[name, size])

    def __call__(self, svg, size):
        with Image.open(self.outputs[(svg.name, size)]) as frame:
            if frame.size != (size, size):
                raise ValueError(f"{svg.name}: expected {size} × {size}, got {frame.size}")
            return frame.convert("RGBA")


def pack(archive, stage, aliases):
    paths = sorted(stage.rglob("*"))
    if archive.suffix == ".zip":
        if aliases:
            raise ValueError("Only the Linux archive can contain cursor aliases")
        with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED) as stream:
            for path in paths:
                if path.is_file():
                    member = zipfile.ZipInfo(path.relative_to(stage).as_posix())
                    member.compress_type = zipfile.ZIP_DEFLATED
                    member.external_attr = 0o100644 << 16
                    stream.writestr(member, path.read_bytes())
        return

    files = {path.relative_to(stage).as_posix(): path for path in paths if path.is_file()}
    with archive.open("wb") as raw, gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as compressed:
        with tarfile.open(fileobj=compressed, mode="w") as stream:
            for name in sorted(files.keys() | aliases.keys()):
                member = tarfile.TarInfo(name)
                if name in aliases:
                    member.type = tarfile.SYMTYPE
                    member.mode = 0o777
                    member.linkname = aliases[name]
                    stream.addfile(member)
                else:
                    path = files[name]
                    member.mode = 0o644
                    member.size = path.stat().st_size
                    with path.open("rb") as file:
                        stream.addfile(member, file)


def build_distributions(version, output, platforms, inkscape, editions=None, *, poise_outline_width=None,
                        poise_linux_sizes=None, linux_sizes=None):
    theme = load_theme()
    release = theme["release"]
    if version is None:
        version = release["version"]
    packages = {
        edition: archive_names(version, theme["editions"][edition]["name"])
        for edition in editions or ("original", "legacy")
    }
    if poise_outline_width is not None and "poise" not in packages:
        raise ValueError("An outline width override requires the Poise edition")
    if linux_sizes is not None:
        if "Linux" not in platforms:
            raise ValueError("Xcursor size overrides require Linux")
        theme["linux"]["nominal_sizes"] = linux_sizes
    if poise_linux_sizes is not None:
        if "poise" not in packages or "Linux" not in platforms:
            raise ValueError("Xcursor size overrides require Poise for Linux")
        theme["editions"]["poise"]["linux"]["nominal_sizes"] = poise_linux_sizes
    version_label = version
    if version == release["version"]:
        version_label += f" (build {release['build']})"
    renderer = shutil.which(inkscape)
    if renderer is None:
        raise FileNotFoundError("Inkscape CLI is required; put it on PATH or set --inkscape")
    renderer = str(Path(renderer).resolve())
    output = output.resolve()
    output.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix=".cursors-", dir=output) as directory:
        working = Path(directory)
        for edition, names in packages.items():
            settings = theme["editions"][edition]
            edition_name = settings["name"]
            outline = None
            if edition == "poise":
                notice = ARTWORK / settings["artwork_base"] / "NOTICE"
                credits = f"Poise Cursor {version_label}\nby {settings['author']}\n"
                width = settings["outline_width"] if poise_outline_width is None else poise_outline_width
                outline = PoiseOutline(width)
            else:
                notice = ROOT / "NOTICE"
                future = theme["future"]
                credits = (
                    f"{edition_name} {version_label}\n"
                    f"cursors by {future['author']}\n"
                    f"Source: {future['upstream']}\n"
                    f"fork by {future['fork_author']}\n"
                    f"Updates: {release['repository']}/releases\n"
                )
            stages = {platform: working / edition / platform for platform in platforms}
            aliases = {platform: {} for platform in platforms}
            for stage in stages.values():
                stage.mkdir(parents=True)

            for variant in edition_variants(theme, edition):
                print(f"{edition_name}: rendering {variant['name']}", flush=True)
                artwork, overrides = edition_artwork(theme, edition)
                colors = edition_loader_colors(theme, edition, variant)
                configurations = {
                    platform: edition_theme(theme, edition, platform=platform)
                    for platform in platforms
                }
                plan = {}
                for platform, configuration in configurations.items():
                    for filename, sizes in render_plan(configuration, (platform,)).items():
                        plan.setdefault(filename, set()).update(sizes)
                generated = None
                if loader := settings.get("loader"):
                    generated = animation_sources(loader, configurations.values(), variant, artwork)
                render = InkscapeFrames(
                    renderer, artwork, working / variant["id"], plan, variant, overrides, ramp=colors, outline=outline,
                    generated=generated,
                )
                for platform in platforms:
                    options = {}
                    if platform == "Linux":
                        options = {"svg_sources": render.svg_sources, "version_label": version_label}
                    elif platform == "macOS":
                        options = {"version": version}
                    links = PLATFORMS[platform].build_variant(
                        configurations[platform], variant, artwork, stages[platform], render, **options,
                    )
                    if links:
                        aliases[platform].update(links)

            for platform, stage in stages.items():
                # A cape is a single file. Linux and Windows themes travel as directories.
                folders = [stage] if platform == "macOS" else [p for p in stage.iterdir() if p.is_dir()]
                for folder in folders:
                    shutil.copyfile(ROOT / "LICENSE", folder / "LICENSE")
                    shutil.copyfile(notice, folder / "NOTICE")
                    (folder / "Credits.txt").write_text(credits, encoding="utf-8")
                pack(working / names[platform], stage, aliases[platform])

        for edition, names in packages.items():
            destination = output / theme["editions"][edition]["name"]
            destination.mkdir(exist_ok=True)
            for platform in platforms:
                print((working / names[platform]).replace(destination / names[platform]), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", metavar="X.Y.Z", help="Override the version in Source/theme.toml")
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--platform", choices=PLATFORMS, action="append", help="Default: all three platforms")
    parser.add_argument("--edition", choices=tuple(load_theme()["editions"]), action="append", help="Default: Original and Legacy")
    parser.add_argument("--inkscape", default=os.environ.get("INKSCAPE", "inkscape"))
    parser.add_argument("--poise-outline-width", type=float, help="Override the Poise outline width on the 32 px canvas")
    parser.add_argument("--linux-sizes", type=int, nargs="+", metavar="N",
                        help="Set Xcursor nominal sizes from 12 to 240 for all selected editions")
    parser.add_argument("--poise-linux-sizes", type=int, nargs="+", metavar="N",
                        help="Replace the Poise Xcursor sizes with nominal sizes from 12 to 240")
    args = parser.parse_args()
    platforms = tuple(dict.fromkeys(args.platform)) if args.platform else PLATFORMS
    try:
        build_distributions(
            args.version, args.output, platforms, args.inkscape, args.edition,
            poise_outline_width=args.poise_outline_width,
            poise_linux_sizes=args.poise_linux_sizes, linux_sizes=args.linux_sizes,
        )
    except (OSError, ValueError, RuntimeError, subprocess.TimeoutExpired) as exc:
        parser.exit(1, f"{exc}\n")


if __name__ == "__main__":
    main()
