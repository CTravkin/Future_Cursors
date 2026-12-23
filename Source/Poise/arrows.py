"""Derive one-way Poise cursors from the prepared resize pairs."""

import math
import xml.etree.ElementTree as ET

from PIL import Image


def single_direction(frame: Image.Image, direction: str) -> Image.Image:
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


def tip_inset(size: int) -> int:
    """First tip pixel on the centered raster, shared by the upright and T2 arrows."""
    tip = 16 - (1.7 + 6.45 * math.sqrt(3))
    return math.ceil(tip * size / 32 - (size % 2) / 2)


def tip_cursor(pair: dict, direction: str, sizes: list[int]) -> dict:
    """Anchor the T2 tip inside its outline, mirrored about the dot pixel."""
    def point(center, inset):
        tip = inset if direction in ("w", "n") else 2 * center - inset
        return [tip, center] if direction in ("w", "e") else [center, tip]

    # The scalable contact stays inside the outline. Reflect the raster
    # tip about the center pixel to keep opposite directions aligned.
    return {
        **pair,
        "direction": direction,
        "hotspot_32": point(16, 3.5),
        "hotspots": [point(size // 2, tip_inset(size)) for size in sizes],
    }


def single_svg(source, destination, direction: str) -> None:
    """Keep the original definitions, palette, rotation and accent disc."""
    tree = ET.parse(source)
    pair = tree.find("./*[@id='pair']")
    if pair is None or len(pair) != 2:
        raise ValueError(f"Expected a pair of resize heads in {source}")
    # The vertical pair rotates the west and east heads to north and south.
    pair.remove(pair[1 if direction in ("w", "n") else 0])
    tree.write(destination, encoding="utf-8")
