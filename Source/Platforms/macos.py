import math
import plistlib
from collections.abc import Callable
from io import BytesIO
from pathlib import Path

from PIL import Image


def _single_direction(frame: Image.Image, direction: str) -> Image.Image:
    """Keep the marker and the available head on the original hotspot grid."""
    dx, dy = {
        "w": (-1, 0), "e": (1, 0), "n": (0, -1), "s": (0, 1),
        "nw": (-1, -1), "ne": (1, -1), "sw": (-1, 1), "se": (1, 1),
    }[direction]
    size = frame.width
    center = size // 2
    # Bisect the gap from the 2.5 px dot radius to the head at 4 px.
    # The narrower divider fits inside the same cut on the horizontal/vertical axis.
    limit = -3.25 * size / 32 * math.hypot(dx, dy)
    mask = Image.frombytes("L", frame.size, bytes(
        255 if (x - center) * dx + (y - center) * dy < limit else 0
        for y in range(size) for x in range(size)
    ))
    result = frame.copy()
    result.paste((0, 0, 0, 0), mask=mask)
    return result


def _sprite(
    frames: list[Path],
    size: int,
    render: Callable[[Path, int], Image.Image],
    direction: str | None = None,
) -> bytes:
    # Mousecape takes one PNG per density and reads its frames from top to bottom.
    with Image.new("RGBA", (size, size * len(frames))) as strip, BytesIO() as png:
        for index, path in enumerate(frames):
            frame = render(path, size)
            if frame.mode != "RGBA" or frame.size != (size, size):
                raise ValueError(f"{path}: expected a {size}×{size} RGBA cursor frame")
            strip.paste(_single_direction(frame, direction) if direction else frame, (0, index * size))
        strip.save(png, format="PNG")
        return png.getvalue()


def _cursor_data(
    source: str,
    cursor: dict,
    pixel_sizes: list[int],
    base_index: int,
    artwork: Path,
    render: Callable[[Path, int], Image.Image],
    direction: str | None = None,
) -> dict:
    frames = [artwork / frame for frame in cursor["frames"]]
    frame_count = len(frames)
    if not 1 <= frame_count <= 24:
        raise ValueError(f"{source}: Mousecape accepts 1 to 24 frames")

    delays = cursor["delays"]
    if len(delays) != frame_count:
        raise ValueError(f"{source}: each cursor frame needs one frame delay")

    if frame_count == 1:
        duration = 1.0  # Mousecape's default for a static cursor.
    else:
        if delays[0] <= 0 or len(set(delays)) != 1:
            raise ValueError(f"{source}: Mousecape requires one positive frame delay for all frames")
        duration = delays[0] / 1000

    # The 1x hotspot is in points. Mousecape scales it for the 2x representation.
    hotspot_x, hotspot_y = cursor["hotspots"][base_index]
    if "hotspot_32" in cursor:
        hotspot_x, hotspot_y = (coord * pixel_sizes[0] / 32 for coord in cursor["hotspot_32"])
    return {
        "FrameCount": frame_count,
        "FrameDuration": duration,
        "HotSpotX": float(hotspot_x),
        "HotSpotY": float(hotspot_y),
        "PointsWide": float(pixel_sizes[0]),
        "PointsHigh": float(pixel_sizes[0]),
        "Representations": [_sprite(frames, size, render, direction) for size in pixel_sizes],
    }


def build_variant(
    theme: dict,
    variant: dict,
    artwork: Path,
    destination: Path,
    render: Callable[[Path, int], Image.Image],
) -> None:
    """Write a Mousecape v2 cape from the variant's original artwork."""
    macos = theme["macos"]
    pixel_sizes = macos["pixel_sizes"]
    if len(pixel_sizes) != 2 or pixel_sizes[0] <= 0 or pixel_sizes[1] != pixel_sizes[0] * 2:
        raise ValueError("Mousecape requires 1x and 2x cursor pixel sizes")
    base_index = theme["pixel_sizes"].index(pixel_sizes[0])

    directions = macos.get("directions", {})
    roles = {key: (source, directions.get(key)) for key, source in macos["roles"].items()}
    definitions = {
        (source, direction): _cursor_data(
            source, theme["cursors"][source], pixel_sizes, base_index, artwork, render, direction,
        )
        for source, direction in dict.fromkeys(roles.values())
    }
    cape = {
        "Author": variant.get("author", "yeyushengfan258"),
        "CapeName": variant["name"],
        "CapeVersion": 1.0,
        "Cloud": False,
        "Cursors": {identifier: definitions[key] for identifier, key in roles.items()},
        "HiDPI": True,
        "Identifier": f"com.github.ctravkin.future-cursors.{variant['id']}",
        "MinimumVersion": 2.0,
        "Version": 2.0,
    }
    data = plistlib.dumps(cape, fmt=plistlib.FMT_BINARY)
    destination.mkdir(parents=True, exist_ok=True)
    (destination / f"{variant['name']}.cape").write_bytes(data)
