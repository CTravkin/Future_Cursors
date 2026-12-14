"""Build the Future cursor editions for Windows, Linux, and macOS."""

import argparse
import gzip
import importlib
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

from loader_colors import LOADER_GRAYS, apply_loader_ramp, loader_ramp
from poise_loader import animation_sources, animation_theme
from poise_outline import PoiseOutline
from Windows.build import cursor_sizes as windows_cursor_sizes


ROOT = Path(__file__).resolve().parent
ARTWORK = ROOT / "Source" / "Artwork"
PLATFORMS = ("Windows", "Linux", "macOS")
DETAIL_SAMPLES = 8
SVG_FILL = re.compile(r'''(?<![\w:-])(fill(?:\s*:\s*|\s*=\s*["']))(#[\da-fA-F]{6})(?![\w-])''')


def load_theme():
    with (ROOT / "Source" / "theme.toml").open("rb") as source:
        return tomllib.load(source)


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


def edition_artwork(theme, edition, variant):
    name = variant["artwork"]
    settings = theme["editions"][edition]
    base = ARTWORK / settings.get("artwork_base", theme["editions"]["original"]["name"]) / name
    overrides = {
        filename: ARTWORK / settings["name"] / name / filename
        for filename in settings.get("overrides", ())
    }
    return base, overrides


def edition_theme(theme, edition, artwork=None, *, platform=None):
    settings = theme["editions"][edition]
    if windows := settings.get("windows"):
        theme = {**theme, "windows": {**theme["windows"], **windows}}
    arrow_shifts = settings.get("arrow_shifts_32", {})
    hotspots = {
        **theme.get("hotspots_32", {}),
        **theme.get("artwork_hotspots_32", {}).get(artwork, {}),
        **settings.get("hotspots_32", {}),
    }
    if not hotspots:
        return theme
    cursors = theme["cursors"].copy()
    for role, (x, y) in hotspots.items():
        shift = arrow_shifts.get(role, 0)
        point = [x + shift, y]
        quantize = int if role in settings.get("pixel_center_roles", ()) else round
        cursors[role] = {
            **cursors[role],
            "hotspot_32": point,
            "hotspots": [[quantize(coord * size / 32) for coord in point] for size in theme["pixel_sizes"]],
        }
        if quantize is int:
            cursors[role]["pixel_center"] = True
        if shift:
            cursors[role]["authored_hotspot_x_32"] = x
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
    ramp_edition = theme["editions"][edition].get("loader_ramp_from", edition)
    settings = theme["editions"][ramp_edition].get("loader_ramp")
    if not settings:
        return {}
    accent = variant.get("accent", settings["accents"].get(variant["artwork"]))
    return loader_ramp(accent, settings["step"]) if accent else {}


def edition_loader_colors(theme, edition, variant):
    # Legacy shares source frames with six gray shades baked into the artwork.
    if edition == "legacy" and variant["artwork"] in {"Dark", "Black"}:
        return dict.fromkeys(LOADER_GRAYS, variant.get("accent", LOADER_GRAYS[0]).lower())
    return edition_loader_ramp(theme, edition, variant)


def render_plan(theme, platforms):
    cursors = theme["cursors"]
    plan = {}
    for platform in platforms:
        if platform == "Windows":
            sources = set(theme["windows"]["roles"].values())
            source_sizes = ((name, windows_cursor_sizes(theme, name)) for name in sources)
        elif platform == "Linux":
            source_sizes = ((name, theme["pixel_sizes"]) for name in cursors)
        else:
            sources = set(theme["macos"]["roles"].values())
            source_sizes = ((name, theme["macos"]["pixel_sizes"]) for name in sources)

        for name, sizes in source_sizes:
            for filename in cursors[name]["frames"]:
                plan.setdefault(filename, set()).update(sizes)
    return plan


def apply_accent(svg, variant):
    accent = variant["accent"].lower()
    if not re.fullmatch(r"#[0-9a-f]{6}", accent):
        raise ValueError(f"Invalid SVG accent: {accent}")

    # Include the stray legacy fills in the animated artwork.
    colors = dict.fromkeys(("#ffb900", "#ffba00", "#7bba00", "#f67400"), accent)
    if variant["artwork"] == "Black":
        colors.update(dict.fromkeys(LOADER_GRAYS, accent))

    return SVG_FILL.sub(lambda match: match[1] + colors.get(match[2].lower(), match[2]), svg)


def arrow_placements(theme):
    return {
        filename: (cursor["authored_hotspot_x_32"], cursor["hotspot_32"][0])
        for cursor in theme["cursors"].values()
        if "authored_hotspot_x_32" in cursor
        for filename in cursor["frames"]
    }


def _arrow_render_sources(target, sizes, placement):
    before, after = placement
    tree = ET.parse(target)
    arrows = [node for node in tree.getroot() if node.get("id") in {"arrow", "mirror", "pointer"}]
    if len(arrows) != 1:
        raise ValueError(f"{target.name}: expected one top-level arrow group")
    arrow = arrows[0]
    authored_transform = arrow.get("transform", "")

    def write_shifted(path, shift):
        arrow.set("transform", f"translate({shift:.12g} 0) {authored_transform}".rstrip())
        tree.write(path, encoding="utf-8")

    scalable_shift = after - before
    write_shifted(target, scalable_shift)
    names = {scalable_shift: target}
    sources = {}
    for size in sorted(sizes):
        density = size / 32
        # Match the integer hotspot displacement to keep the tip registered
        # when raster cursors switch roles.
        shift = (round(after * density) - round(before * density)) / density
        if shift not in names:
            names[shift] = target.with_stem(f"{target.stem}-raster-{len(names)}")
            write_shifted(names[shift], shift)
        sources.setdefault(names[shift], []).append(size)
    return sources


class _Magnifier(NamedTuple):
    center: float
    end: float
    half_width: float
    accent_x: float
    accent_y: float
    radius: float


def _lens_position(center, size):
    # At 32 px the last handle pixel has alpha 126. Shift by 1/64 px to
    # balance both margins at alpha 128 without changing the hotspot pixel.
    return center + 1 / 64 if size == 32 else center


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
        placements.setdefault(_lens_position(x, size), []).append(size)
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
    quarter = image.crop((0, 0, half, half))
    image.paste(quarter.transpose(Image.Transpose.FLIP_LEFT_RIGHT), (size - half, 0))
    top = image.crop((0, 0, size, half))
    image.paste(top.transpose(Image.Transpose.FLIP_TOP_BOTTOM), (0, size - half))


def _align_magnifier(path, body, size, geometry, plus):
    # Mirror the lens and handle across the diagonal. Keep the sign at the
    # fractional lens center rather than rounding it to a quadrant boundary.
    with Image.open(body) as source:
        # Average coverage in premultiplied alpha. Rendering directly at 1x
        # blends the face into the accent twice along the shared clip edge.
        image = source.convert("RGBA").resize((size, size), Image.Resampling.BOX)
    c = _lens_position(geometry.center, size) * size / 32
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


def _text_silhouette(target):
    # Keep the native coverage of the single outside stroke. Compositing
    # the inset stroke directly at 1x would darken partially covered edges.
    tree = ET.parse(target)
    mark = tree.find(".//*[@id='mark']")
    mark.remove(mark.find("./*[@id='inner-edge']"))
    outer = mark.find("./*[@id='outline']")
    mark.remove(outer)
    mark.append(outer)
    path = target.with_stem(f"{target.stem}-silhouette")
    tree.write(path, encoding="utf-8")
    return path


def _align_poise_text_frames(outputs, silhouettes):
    # Preserve the original alpha at native size while sampling the new
    # interior in detail. Reflect one quadrant for matching opposite marks.
    sizes = {size for name, size in outputs if name in ("text.svg", "vertical-text.svg")}
    for size in sizes:
        upright = outputs.get(("text.svg", size))
        sideways = outputs.get(("vertical-text.svg", size))
        path = upright or sideways
        with Image.open(path) as source, Image.open(silhouettes[path]) as mask:
            image = source.convert("RGBA").resize((size, size), Image.Resampling.BOX)
            coverage = mask.convert("RGBA")
            alpha = coverage.getchannel("A")
            # Keep native RGB too wherever either render has no coverage.
            overlap = ImageChops.darker(alpha, image.getchannel("A"))
            image.paste(coverage, mask=overlap.point(lambda a: 0 if a else 255))
            image.putalpha(alpha)
        if not upright:
            image = image.transpose(Image.Transpose.ROTATE_270)
        _mirror_quadrant(image)
        if upright:
            image.save(upright)
        if sideways:
            image.transpose(Image.Transpose.ROTATE_90).save(sideways)


class InkscapeFrames:
    def __init__(self, executable, artwork, working, plan, variant=None, overrides=None, ramp=None, outline=None,
                 placements=None, generated=None):
        working.mkdir()
        profile = working / "profile"
        profile.mkdir()
        self.svg_sources = {}
        self.outputs = {}
        magnifiers = {}
        bodies = {}
        silhouettes = {}
        commands = []
        for index, (filename, sizes) in enumerate(sorted(plan.items())):
            source_id = f"art-{index}"
            svg_name = f"{source_id}.svg"
            source = overrides.get(filename, artwork / filename) if overrides else artwork / filename
            target = working / svg_name
            self.svg_sources[filename] = target
            needs_accent = variant and "accent" in variant
            needs_ramp = ramp and filename.startswith(("wait-", "progress-"))
            svg = generated.get(filename) if generated else None
            if svg is not None or needs_accent or needs_ramp:
                if svg is None:
                    svg = source.read_text(encoding="utf-8")
                if needs_accent:
                    svg = apply_accent(svg, variant)
                if needs_ramp:
                    reference = artwork.parent / "Dark" / filename
                    svg = apply_loader_ramp(svg, reference.read_text(encoding="utf-8"), ramp)
                if outline is not None:
                    svg = outline.apply(svg)
                target.write_text(svg, encoding="utf-8")
            elif outline is not None:
                svg = outline.apply(source.read_bytes().decode("utf-8"))
                target.write_bytes(svg.encode("utf-8"))
            else:
                shutil.copyfile(source, target)
            render_sources = {target: sorted(sizes)}
            plain = {}
            silhouette = None
            if placements and filename in placements:
                render_sources = _arrow_render_sources(target, sizes, placements[filename])
            elif outline is not None and filename in ("zoom-in.svg", "zoom-out.svg"):
                render_sources, plain, magnifiers[filename] = _magnifier_render_sources(target, sizes)
                render_sources.update(plain)
            elif outline is not None and filename in ("text.svg", "vertical-text.svg"):
                silhouette = _text_silhouette(target)
                render_sources[silhouette] = sorted(sizes)
            for render_source, render_sizes in render_sources.items():
                actions = [f"file-open:{render_source.name}"]
                for size in render_sizes:
                    path = working / f"{source_id}-{size}.png"
                    pixels = size
                    if render_source in plain:
                        bodies[path] = working / f"{source_id}-body-{size}.png"
                        path = bodies[path]
                        pixels *= DETAIL_SAMPLES
                    elif render_source == silhouette:
                        silhouettes[path] = working / f"{source_id}-alpha-{size}.png"
                        path = silhouettes[path]
                    else:
                        self.outputs[(filename, size)] = path
                        if (filename in magnifiers or silhouette is not None
                                or (outline is not None and filename == "pencil.svg")):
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
                elif name == "pencil.svg":
                    with Image.open(path) as source:
                        image = source.convert("RGBA").resize((size, size), Image.Resampling.BOX)
                    image.save(path)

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


def build_distributions(version, output, platforms, inkscape, editions=None, *, poise_outline_width=None):
    theme = load_theme()
    release = theme["release"]
    if version is None:
        version = release["version"]
    packages = {
        edition: archive_names(version, theme["editions"][edition]["name"])
        for edition in editions or theme["editions"]
    }
    if poise_outline_width is not None and "poise" not in packages:
        raise ValueError("An outline width override requires the Poise edition")
    version_label = version
    if version == release["version"]:
        version_label += f" (build {release['build']})"
    renderer = shutil.which(inkscape)
    if renderer is None:
        raise FileNotFoundError("Inkscape CLI is required; put it on PATH or set --inkscape")
    renderer = str(Path(renderer).resolve())
    adapters = {platform: importlib.import_module(f"{platform}.build") for platform in platforms}
    output = output.resolve()
    output.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix=".future-", dir=output) as directory:
        working = Path(directory)
        for edition, names in packages.items():
            settings = theme["editions"][edition]
            edition_name = settings["name"]
            identity = f"Future Cursors {version_label}"
            authorship = f"{edition_name}\n\nFork by Constantine Travkin.\n"
            upstream_credit = "Future cursors by yeyushengfan258"
            outline = None
            if edition == "poise":
                identity = f"Poise Cursor {version_label}"
                authorship = f"\nPoise redesign by {settings['author']}.\n"
                upstream_credit = "Derived from Future Cursors by yeyushengfan258"
                width = settings["outline_width"] if poise_outline_width is None else poise_outline_width
                reference = ARTWORK / settings["artwork_base"] / "Amber" / "default.svg"
                outline = PoiseOutline(width, renderer, working / "poise-geometry", reference)
            stages = {platform: working / edition / platform / edition_name for platform in platforms}
            aliases = {platform: {} for platform in platforms}
            for platform, stage in stages.items():
                stage.mkdir(parents=True)
                for name in ("LICENSE", "NOTICE"):
                    shutil.copyfile(ROOT / name, stage / name)
                if edition == "poise" and platform == "Windows":
                    license_path = ARTWORK / settings["artwork_base"] / "Fluent-MIT.txt"
                    shutil.copyfile(license_path, stage / license_path.name)
                (stage / "Credits.txt").write_text(
                    f"{identity}\n"
                    "Build source: https://github.com/CTravkin/Future_Cursors\n"
                    f"{authorship}"
                    f"{upstream_credit}, based on Capitaine Cursors by Keefer Rourke.\n"
                    "Original source: https://github.com/yeyushengfan258/Future-cursors\n"
                    + (f"Poise outline width: {outline.width:g} px on the 32 px canvas\n"
                       if outline is not None and outline.width != 1 else ""),
                    encoding="utf-8",
                )

            for variant in edition_variants(theme, edition):
                print(f"{edition_name}: rendering {variant['name']}", flush=True)
                artwork, overrides = edition_artwork(theme, edition, variant)
                colors = edition_loader_colors(theme, edition, variant)
                configurations = {
                    platform: edition_theme(theme, edition, variant["artwork"], platform=platform)
                    for platform in platforms
                }
                plan = {}
                placements = {}
                for platform, configuration in configurations.items():
                    placements.update(arrow_placements(configuration))
                    for filename, sizes in render_plan(configuration, (platform,)).items():
                        plan.setdefault(filename, set()).update(sizes)
                generated = None
                if loader := settings.get("loader"):
                    generated = animation_sources(loader, configurations.values(), variant, artwork)
                render = InkscapeFrames(
                    renderer, artwork, working / variant["id"], plan, variant, overrides, ramp=colors, outline=outline,
                    placements=placements, generated=generated,
                )
                for platform, adapter in adapters.items():
                    options = {"svg_sources": render.svg_sources} if platform == "Linux" else {}
                    links = adapter.build_variant(
                        configurations[platform], variant, artwork, stages[platform], render, **options,
                    )
                    if links:
                        aliases[platform].update({f"{edition_name}/{name}": target for name, target in links.items()})

            for platform, stage in stages.items():
                pack(working / names[platform], stage.parent, aliases[platform])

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
    parser.add_argument("--edition", choices=tuple(load_theme()["editions"]), action="append", help="Default: all editions")
    parser.add_argument("--inkscape", default=os.environ.get("INKSCAPE", "inkscape"))
    parser.add_argument("--poise-outline-width", type=float, help="Override the Poise outline width on the 32 px canvas")
    args = parser.parse_args()
    platforms = tuple(dict.fromkeys(args.platform)) if args.platform else PLATFORMS
    try:
        build_distributions(
            args.version, args.output, platforms, args.inkscape, args.edition,
            poise_outline_width=args.poise_outline_width,
        )
    except (OSError, ValueError, RuntimeError, subprocess.TimeoutExpired) as exc:
        parser.exit(1, f"{exc}\n")


if __name__ == "__main__":
    main()
