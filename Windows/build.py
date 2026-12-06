"""Build Windows cursor schemes from the shared theme and artwork."""

from collections.abc import Callable
from io import BytesIO
from pathlib import Path
import struct

from PIL import Image


# Mouse Properties reads the comma-delimited scheme in this fixed order.
SCHEME_ROLES = (
    "arrow", "helpsel", "working", "busy", "cross", "beam", "pen", "unavail",
    "ns", "ew", "nwse", "nesw", "move", "up", "link", "pin", "person",
)


def _encode_cur(images: list[tuple[Image.Image, tuple[int, int]]]) -> bytes:
    directory = bytearray(struct.pack("<3H", 0, 2, len(images)))
    offset = 6 + 16 * len(images)
    payload = bytearray()
    for image, (x, y) in images:
        size = image.width
        if image.height != size or not 1 <= size <= 256 or image.mode != "RGBA":
            raise ValueError("CUR images must be square RGBA images no larger than 256 px")
        if not (0 <= x < size and 0 <= y < size):
            raise ValueError(f"CUR hotspot {(x, y)} is outside the {size} px image")

        buffer = BytesIO()
        image.save(buffer, format="PNG")
        png = buffer.getvalue()
        # A zero width or height byte represents 256 px.
        dimension = size % 256
        directory.extend(struct.pack("<4B2H2I", dimension, dimension, 0, 0, x, y, len(png), offset))
        payload.extend(png)
        offset += len(png)
    return bytes(directory + payload)


def _riff_chunk(tag: bytes, data: bytes) -> bytes:
    return struct.pack("<4sI", tag, len(data)) + data + (b"\0" if len(data) % 2 else b"")


def _encode_ani(frames: list[bytes], delays: list[int]) -> bytes:
    count = len(frames)
    # Round frame boundaries to 1/60 second so quantization does not accumulate per frame.
    # Each frame needs at least one tick, even when its authored delay is shorter.
    elapsed_ms = 0
    elapsed_ticks = 0
    rates = []
    for delay in delays:
        elapsed_ms += delay
        boundary = round(elapsed_ms * 60 / 1000)
        ticks = max(1, boundary - elapsed_ticks)
        rates.append(ticks)
        elapsed_ticks += ticks
    # Zero dimensions select from each frame's CUR directory. AF_ICON means complete CUR frames.
    header = _riff_chunk(b"anih", struct.pack("<9I", 36, count, count, 0, 0, 0, 0, rates[0], 1))
    rate = _riff_chunk(b"rate", struct.pack(f"<{count}I", *rates))
    frame_list = _riff_chunk(b"LIST", b"fram" + b"".join(_riff_chunk(b"icon", frame) for frame in frames))
    return _riff_chunk(b"RIFF", b"ACON" + header + rate + frame_list)


def _write_installer(directory: Path, scheme: str, filenames: list[str]) -> None:
    subdirectory = f"Cursors\\{scheme}"
    scheme_paths = ",".join(f"%10%\\{subdirectory}\\{filename}" for filename in filenames)
    lines = [
        "[Version]",
        'Signature = "$Windows NT$"',
        "",
        "[DefaultInstall]",
        "CopyFiles = CursorFiles",
        "AddReg = CursorScheme",
        "",
        "[DestinationDirs]",
        f'CursorFiles = 10,"{subdirectory}"',
        "",
        "[SourceDisksNames]",
        f'1 = "{scheme}"',
        "",
        "[SourceDisksFiles]",
        *(f"{filename} = 1" for filename in filenames),
        "",
        "[CursorFiles]",
        *filenames,
        "",
        "[CursorScheme]",
        f'HKCU,"Control Panel\\Cursors\\Schemes","{scheme}",0x00020000,"{scheme_paths}"',
        "",
    ]
    (directory / "install.inf").write_bytes("\r\n".join(lines).encode("ascii"))


def build_variant(
    theme: dict,
    variant: dict,
    artwork: Path,
    destination: Path,
    render: Callable[[Path, int], Image.Image],
) -> None:
    settings = theme["windows"]
    overrides = settings.get("hotspots", {})
    base_size = theme["pixel_sizes"][0]
    scheme = variant["name"]
    directory = destination / scheme
    directory.mkdir(parents=True, exist_ok=True)
    files = []
    encoded = {}

    for role in SCHEME_ROLES:
        source = settings["roles"][role]
        cursor = theme["cursors"][source]
        animated = len(cursor["frames"]) > 1
        extension = "ani" if animated else "cur"
        filename = f"future_{role}.{extension}"
        files.append(filename)

        if source not in encoded:
            sizes = settings["animation_sizes" if animated else "static_sizes"]
            base_x, base_y = overrides.get(source, cursor["hotspots"][0])
            authored = {} if source in overrides else dict(
                zip(theme["pixel_sizes"], cursor["hotspots"], strict=True)
            )
            hotspots = [
                tuple(authored[size]) if size in authored else (
                    round(base_x * size / base_size),
                    round(base_y * size / base_size),
                )
                for size in sizes
            ]
            frames = [
                _encode_cur([
                    (render(artwork / frame, size), hotspot)
                    for size, hotspot in zip(sizes, hotspots, strict=True)
                ])
                for frame in cursor["frames"]
            ]
            encoded[source] = _encode_ani(frames, cursor["delays"]) if animated else frames[0]
        (directory / filename).write_bytes(encoded[source])

    _write_installer(directory, scheme, files)
