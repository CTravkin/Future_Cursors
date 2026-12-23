"""Build Linux cursor themes with Xcursor and KDE scalable cursors."""

import errno
import json
import shutil
import xml.etree.ElementTree as ET
from collections.abc import Callable, Mapping
from pathlib import Path
from struct import Struct

from PIL.Image import Image

from Source.Poise.arrows import single_direction, single_svg


FILE_HEADER = Struct("<4s3I")
TOC_ENTRY = Struct("<3I")
IMAGE_HEADER = Struct("<9I")
IMAGE_TYPE = 0xFFFD0002
COMMENT_HEADER = Struct("<5I")
COMMENT_TYPE = 0xFFFE0001
FILE_VERSION = 0x00010000
IMAGE_VERSION = 1
STATIC_DELAY = 50  # xcursorgen's default when the delay is omitted.
THUMBNAIL_SOURCE_SIZE = 128
THUMBNAIL_SIZE = 96  # Cinnamon displays the thumbnail at 32 logical pixels.

RDF = "http://www.w3.org/1999/02/22-rdf-syntax-ns#"
DC = "http://purl.org/dc/elements/1.1/"
TERMS = "http://purl.org/dc/terms/"
OWL = "http://www.w3.org/2002/07/owl#"
for prefix, uri in (("rdf", RDF), ("dc", DC), ("dcterms", TERMS), ("owl", OWL)):
    ET.register_namespace(prefix, uri)


def _thumbnail(arrow: Image) -> Image:
    # Center the solid silhouette, keeping the shadow and the original antialiasing.
    alpha = arrow.getchannel("A")
    bounds = alpha.point(lambda a: 255 if a >= 128 else 0).getbbox()
    if not bounds:
        raise ValueError("The Cinnamon thumbnail has no visible pointer")
    left, top, right, bottom = bounds
    x = (left + right - THUMBNAIL_SIZE) // 2
    y = (top + bottom - THUMBNAIL_SIZE) // 2
    preview = arrow.crop((x, y, x + THUMBNAIL_SIZE, y + THUMBNAIL_SIZE))
    if preview.getchannel("A").histogram()[1:] != alpha.histogram()[1:]:
        raise ValueError("The Cinnamon thumbnail would clip the pointer")
    return preview


def _write_cursor(
    output: Path,
    theme: dict,
    cursor: dict,
    artwork: Path,
    render: Callable[[Path, int], Image],
    comments: tuple[bytes, ...] = (),
) -> None:
    frames = list(zip(cursor["frames"], cursor["delays"], strict=True))
    if not frames:
        raise ValueError(f"{output.name} has no cursor frames")

    count = len(theme["pixel_sizes"]) * len(frames) + len(comments)
    offset = FILE_HEADER.size + TOC_ENTRY.size * count
    table = []
    chunks = []
    for pixel_size, nominal_size, (x, y) in zip(
        theme["pixel_sizes"], theme["nominal_sizes"], cursor["hotspots"], strict=True,
    ):
        if not (0 <= x < pixel_size and 0 <= y < pixel_size):
            raise ValueError(f"{output.name} hotspot {(x, y)} is outside the {pixel_size} px canvas")
        for frame, delay in frames:
            if len(frames) == 1 and delay == 0:
                delay = STATIC_DELAY

            image = render(artwork / frame, pixel_size)
            if direction := cursor.get("direction"):
                image = single_direction(image, direction)
            if image.size != (pixel_size, pixel_size):
                raise ValueError(f"{frame} rendered to {image.size}, expected {pixel_size} px square")

            # Antialiasing can put the theoretical tip just below half coverage.
            step = cursor.get("tip_step")
            if direction or "raster_hotspots" in cursor:
                step = {"w": (1, 0), "e": (-1, 0), "n": (0, 1), "s": (0, -1)}[direction or "n"]
            if step and image.getpixel((x, y))[3] < 128:
                x, y = x + step[0], y + step[1]

            # Xcursor stores premultiplied ARGB integers in little-endian order.
            pixels = image.convert("RGBA").convert("RGBa").tobytes("raw", "BGRa")
            table.append(TOC_ENTRY.pack(IMAGE_TYPE, nominal_size, offset))
            chunks.append(IMAGE_HEADER.pack(
                IMAGE_HEADER.size, IMAGE_TYPE, nominal_size, IMAGE_VERSION,
                image.width, image.height, x, y, delay,
            ))
            chunks.append(pixels)
            offset += IMAGE_HEADER.size + len(pixels)

    # Xcursor comment subtypes are copyright, license and other, in that order.
    for subtype, payload in enumerate(comments, 1):
        table.append(TOC_ENTRY.pack(COMMENT_TYPE, subtype, offset))
        chunks.append(COMMENT_HEADER.pack(COMMENT_HEADER.size, COMMENT_TYPE, subtype, 1, len(payload)))
        chunks.append(payload)
        offset += COMMENT_HEADER.size + len(payload)

    with output.open("wb") as file:
        file.write(FILE_HEADER.pack(b"Xcur", FILE_HEADER.size, FILE_VERSION, count))
        file.writelines(table)
        file.writelines(chunks)


def _alias_source(alias: str, aliases: dict[str, str], cursors: Path) -> Path:
    seen = set()
    target = alias
    while target in aliases:
        if target in seen:
            raise ValueError(f"Cyclic Xcursor alias: {alias}")
        seen.add(target)
        target = aliases[target]

    source = cursors / target
    if not source.is_file():
        raise ValueError(f"Xcursor alias {alias} has a missing target: {target}")
    return source


def _credit_svg(path: Path, variant: dict, version: str, copyright_text: str) -> None:
    """Describe each exported frame without changing the shared rendering source."""
    tree = ET.parse(path)
    metadata = ET.SubElement(tree.getroot(), "{http://www.w3.org/2000/svg}metadata")
    rdf = ET.SubElement(metadata, f"{{{RDF}}}RDF")
    item = ET.SubElement(rdf, f"{{{RDF}}}Description", {f"{{{RDF}}}about": ""})
    fields = {
        "title": f"{variant['name']} / {path.stem}",
        "creator": variant["author"],
        "identifier": f"{variant['id']}/{path.parent.name}/{path.name}",
        "format": "image/svg+xml",
        "source": variant["repository"],
        "rights": copyright_text,
    }
    if fork_author := variant.get("fork_author"):
        fields.update({
            "source": variant["upstream"],
            "contributor": fork_author,
            "relation": variant["repository"] + "/releases",
        })
    for key, value in fields.items():
        ET.SubElement(item, f"{{{DC}}}{key}").text = value
    ET.SubElement(item, f"{{{OWL}}}versionInfo").text = version
    ET.SubElement(item, f"{{{TERMS}}}license", {f"{{{RDF}}}resource": "https://www.gnu.org/licenses/gpl-3.0.html"})
    tree.write(path, encoding="utf-8")


def _write_scalable_cursors(destination: Path, theme: dict, svg_sources: Mapping[str, Path],
                            variant: dict, version: str | None, copyright_text: str | None) -> None:
    # The artwork uses a 32 px canvas for the 24 px nominal cursor size.
    nominal_size = 24
    for role, cursor in theme["cursors"].items():
        directory = destination / role
        directory.mkdir(parents=True)
        if "hotspot_32" in cursor:
            x, y = cursor["hotspot_32"]
        else:
            x, y = cursor["hotspots"][theme["pixel_sizes"].index(32)]
        animated = len(cursor["frames"]) > 1
        metadata = []
        for filename, delay in zip(cursor["frames"], cursor["delays"], strict=True):
            if direction := cursor.get("direction"):
                source = svg_sources[filename]
                filename = f"{role}.svg"
                single_svg(source, directory / filename, direction)
            else:
                shutil.copyfile(svg_sources[filename], directory / filename)
            if copyright_text and version:
                _credit_svg(directory / filename, variant, version, copyright_text)
            frame = {"filename": filename, "nominal_size": nominal_size, "hotspot_x": x, "hotspot_y": y}
            if animated:
                frame["delay"] = delay
            metadata.append(frame)
        (directory / "metadata.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8", newline="\n")


def build_variant(
    theme: dict,
    variant: dict,
    artwork: Path,
    destination: Path,
    render: Callable[[Path, int], Image],
    *,
    svg_sources: Mapping[str, Path] | None = None,
    version_label: str | None = None,
) -> dict[str, str]:
    """Write one theme and return relative alias paths for the tar writer."""
    theme_name = variant["name"]
    output = destination / theme_name.replace(" ", "-")
    cursors = output / "cursors"
    cursors.mkdir(parents=True)
    index = f"[Icon Theme]\nName={theme_name}\n"
    comments = ()
    copyright_text = None
    if author := variant.get("author"):
        if version_label is None:
            release = theme["release"]
            version_label = f"{release['version']} (build {release['build']})"
        version = version_label.split()[0]
        repository = variant["repository"]
        if fork_author := variant.get("fork_author"):
            comment = f"Future Cursors {version} by {author}, fork by {fork_author}"
            copyright_text = f"Original cursors by {author}. Changes copyright (c) 2026 {fork_author}."
            credit = (
                f"{theme_name} {version_label}\n"
                f"cursors by {author}\n"
                f"Source: {variant['upstream']}\n"
                f"fork by {fork_author}\n"
                f"Updates: {repository}/releases"
            )
        else:
            comment = f"Poise Cursor {version} by {author}"
            copyright_text = f"Copyright (c) 2026 {author}"
            credit = f"{theme_name} {version_label} by {author}\n{repository}"
        index += f"Comment={comment}\nExample=left_ptr\nHidden=false\n"
        comments = (
            copyright_text.encode(),
            b"GNU General Public License, version 3. See LICENSE and NOTICE.",
            credit.encode(),
        )
    (output / "index.theme").write_text(index, encoding="utf-8", newline="\n")

    for name, cursor in theme["cursors"].items():
        _write_cursor(cursors / name, theme, cursor, artwork, render, comments)
        if name == "default":
            arrow = render(artwork / cursor["frames"][0], THUMBNAIL_SOURCE_SIZE)
            _thumbnail(arrow).save(cursors / "thumbnail.png")

    archive_aliases = {}
    aliases = theme["aliases"]
    for alias, target in aliases.items():
        path = cursors / alias
        source = _alias_source(alias, aliases, cursors)
        try:
            path.symlink_to(target)
        except OSError as error:
            # A restricted host can still stage usable cursors. The tar writer
            # restores the original relative symlinks from archive_aliases.
            if error.errno not in (errno.EACCES, errno.EPERM, errno.ENOTSUP) and getattr(
                error, "winerror", None,
            ) not in (1, 50, 1314):
                raise
            shutil.copyfile(source, path)
        archive_aliases[path.relative_to(destination).as_posix()] = target

    if svg_sources is not None:
        scalable = output / "cursors_scalable"
        _write_scalable_cursors(scalable, theme, svg_sources, variant, version_label, copyright_text)
        # These links target directories. Write them directly into the tar so
        # packaging also works on Windows without symlink privileges.
        archive_aliases.update({
            (scalable / alias).relative_to(destination).as_posix(): target
            for alias, target in aliases.items()
        })
    return archive_aliases
