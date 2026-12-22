import plistlib
from collections.abc import Callable
from io import BytesIO
from pathlib import Path

from PIL import Image

from Source.Poise.arrows import single_direction
from Source.Poise.counting import stabilize_hands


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
            strip.paste(single_direction(frame, direction) if direction else frame, (0, index * size))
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

    # All representations share a single hotspot in points.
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
    *,
    version: str | None = None,
) -> None:
    """Write a Mousecape v2 cape from the variant's original artwork."""
    macos = theme["macos"]
    pixel_sizes = macos["pixel_sizes"]
    if not pixel_sizes or pixel_sizes[0] <= 0 or pixel_sizes not in (
        [pixel_sizes[0] * scale for scale in (1, 2)],
        [pixel_sizes[0] * scale for scale in (1, 2, 5, 10)],
    ):
        raise ValueError("Expected Mousecape scales 1x, 2x with optional 5x and 10x")
    base_index = theme["pixel_sizes"].index(pixel_sizes[0])

    directions = macos.get("directions", {})
    roles = {key: (source, directions.get(key)) for key, source in macos["roles"].items()}
    hands = {}
    counting = macos.get("counting")
    if counting and not counting["sequences"].keys().isdisjoint(macos["roles"].values()):
        paths = [artwork / name for name in counting["frames"]]
        for size in pixel_sizes:
            poses = stabilize_hands([render(path, size) for path in paths])
            hands.update({(path, size): pose for path, pose in zip(paths, poses, strict=True)})

    def render_frame(path, size):
        if (path, size) in hands:
            return hands[path, size]
        return render(path, size)

    definitions = {
        (source, direction): _cursor_data(
            source, theme["cursors"][source], pixel_sizes, base_index, artwork, render_frame, direction,
        )
        for source, direction in dict.fromkeys(roles.values())
    }
    prefix = macos.get("identifier_prefix", "com.github.ctravkin.future-cursors")
    # Mousecape reads a decimal number. Keep X.Y.Z and the build in Credits.txt.
    major, minor, _ = (version or theme["release"]["version"]).split(".")
    cape = {
        "Author": variant.get("author", "yeyushengfan258"),
        "CapeName": variant["name"],
        "CapeVersion": float(f"{major}.{minor}"),
        "Cloud": False,
        "Cursors": {identifier: definitions[key] for identifier, key in roles.items()},
        "HiDPI": True,
        "Identifier": f"{prefix}.{variant['id']}" if prefix else variant["id"],
        "MinimumVersion": 2.0,
        "Version": 2.0,
    }
    data = plistlib.dumps(cape, fmt=plistlib.FMT_BINARY)
    destination.mkdir(parents=True, exist_ok=True)
    (destination / f"{variant['name']}.cape").write_bytes(data)
