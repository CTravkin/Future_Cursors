"""Build Linux cursor themes with Xcursor and KDE scalable cursors."""

import errno
import json
import shutil
from collections.abc import Callable, Mapping
from pathlib import Path
from struct import Struct

from PIL.Image import Image

from Source.Poise.arrows import single_direction, single_svg


FILE_HEADER = Struct("<4s3I")
TOC_ENTRY = Struct("<3I")
IMAGE_HEADER = Struct("<9I")
IMAGE_TYPE = 0xFFFD0002
FILE_VERSION = 0x00010000
IMAGE_VERSION = 1
STATIC_DELAY = 50  # xcursorgen's default when the delay is omitted.


def _write_cursor(
    output: Path,
    theme: dict,
    cursor: dict,
    artwork: Path,
    render: Callable[[Path, int], Image],
) -> None:
    frames = list(zip(cursor["frames"], cursor["delays"], strict=True))
    if not frames:
        raise ValueError(f"{output.name} has no cursor frames")

    image_count = len(theme["pixel_sizes"]) * len(frames)
    offset = FILE_HEADER.size + TOC_ENTRY.size * image_count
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

            # Xcursor stores premultiplied ARGB integers in little-endian order.
            pixels = image.convert("RGBA").convert("RGBa").tobytes("raw", "BGRa")
            table.append(TOC_ENTRY.pack(IMAGE_TYPE, nominal_size, offset))
            chunks.append(IMAGE_HEADER.pack(
                IMAGE_HEADER.size, IMAGE_TYPE, nominal_size, IMAGE_VERSION,
                image.width, image.height, x, y, delay,
            ))
            chunks.append(pixels)
            offset += IMAGE_HEADER.size + len(pixels)

    with output.open("wb") as file:
        file.write(FILE_HEADER.pack(b"Xcur", FILE_HEADER.size, FILE_VERSION, image_count))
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


def _write_scalable_cursors(destination: Path, theme: dict, svg_sources: Mapping[str, Path]) -> None:
    # The artwork uses a 32 px canvas for the 24 px nominal cursor size.
    base_index = theme["pixel_sizes"].index(32)
    nominal_size = theme["nominal_sizes"][base_index]
    for role, cursor in theme["cursors"].items():
        directory = destination / role
        directory.mkdir(parents=True)
        x, y = cursor.get("hotspot_32", cursor["hotspots"][base_index])
        animated = len(cursor["frames"]) > 1
        metadata = []
        for filename, delay in zip(cursor["frames"], cursor["delays"], strict=True):
            if direction := cursor.get("direction"):
                source = svg_sources[filename]
                filename = f"{role}.svg"
                single_svg(source, directory / filename, direction)
            else:
                shutil.copyfile(svg_sources[filename], directory / filename)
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
) -> dict[str, str]:
    """Write one theme and return relative alias paths for the tar writer."""
    theme_name = variant["name"]
    output = destination / theme_name.replace(" ", "-")
    cursors = output / "cursors"
    cursors.mkdir(parents=True)
    (output / "index.theme").write_text(f"[Icon Theme]\nName={theme_name}\n", encoding="utf-8", newline="\n")

    for name, cursor in theme["cursors"].items():
        _write_cursor(cursors / name, theme, cursor, artwork, render)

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
        _write_scalable_cursors(scalable, theme, svg_sources)
        # These links target directories. Write them directly into the tar so
        # packaging also works on Windows without symlink privileges.
        archive_aliases.update({
            (scalable / alias).relative_to(destination).as_posix(): target
            for alias, target in aliases.items()
        })
    return archive_aliases
