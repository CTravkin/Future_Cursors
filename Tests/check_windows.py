"""Check an extracted Windows distribution with Win32 without installing it."""

import argparse
import ctypes
from ctypes import wintypes
from pathlib import Path
import sys

from Source.build import edition_theme, edition_variants, load_theme
from Source.Platforms.windows import cursor_hotspots, cursor_sizes


ROLE_ORDER = (
    "arrow", "helpsel", "working", "busy", "cross", "beam", "pen", "unavail",
    "ns", "ew", "nwse", "nesw", "move", "up", "link", "pin", "person",
)


def load_native_cursor(path, size):
    class IconInfo(ctypes.Structure):
        _fields_ = [
            ("is_icon", wintypes.BOOL), ("x", wintypes.DWORD), ("y", wintypes.DWORD),
            ("mask", wintypes.HBITMAP), ("color", wintypes.HBITMAP),
        ]

    user = ctypes.WinDLL("user32", use_last_error=True)
    user.LoadImageW.argtypes = [
        wintypes.HINSTANCE, wintypes.LPCWSTR, wintypes.UINT,
        ctypes.c_int, ctypes.c_int, wintypes.UINT,
    ]
    user.LoadImageW.restype = wintypes.HANDLE
    user.GetIconInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(IconInfo)]
    user.DestroyCursor.argtypes = [wintypes.HANDLE]
    gdi = ctypes.WinDLL("gdi32", use_last_error=True)
    gdi.DeleteObject.argtypes = [wintypes.HANDLE]

    image_cursor, load_from_file = 2, 0x0010
    cursor = user.LoadImageW(None, str(path), image_cursor, size, size, load_from_file)
    if not cursor:
        raise ctypes.WinError(ctypes.get_last_error())
    info = IconInfo()
    try:
        if not user.GetIconInfo(cursor, ctypes.byref(info)):
            raise ctypes.WinError(ctypes.get_last_error())
        return bool(info.is_icon), (info.x, info.y)
    finally:
        for bitmap in (info.mask, info.color):
            if bitmap:
                gdi.DeleteObject(bitmap)
        user.DestroyCursor(cursor)


def check_scheme(directory: Path, theme: dict | None = None) -> None:
    scheme = directory.name
    prefix = "poise" if scheme.startswith("Poise ") else "future"
    names = [
        f"{prefix}_{role}.{'ani' if role in ('working', 'busy') else 'cur'}"
        for role in ROLE_ORDER
    ]
    expected = set(names) | {"install.cmd", "uninstall.cmd"}
    if theme is not None:
        expected.update({"Credits.txt", "LICENSE", "NOTICE"})
    if {path.name for path in directory.iterdir() if path.is_file()} != expected:
        raise ValueError(f"{directory}: unexpected Windows theme contents")
    for action in ("install", "uninstall"):
        script = (directory / f"{action}.cmd").read_text(encoding="ascii")
        files_literal = "@(" + ", ".join(f"'{name}'" for name in names) + ")"
        if f"$action = '{action}'" not in script or f"$scheme = '{scheme}'" not in script or files_literal not in script:
            raise ValueError(f"{directory}: {action}.cmd does not match the theme files")
        if theme and theme["windows"].get("role_artwork") and "$applySelection = $true" not in script:
            raise ValueError(f"{directory}: {action}.cmd does not apply the dedicated selection cursors")

    for role, name in zip(ROLE_ORDER, names, strict=True):
        path = directory / name
        if theme:
            windows = theme["windows"]
            source = windows["roles"][role]
            sizes = cursor_sizes(theme, source)
            if source in windows.get("additional_animation_sizes", {}):
                # Check embedded sizes and Windows' scaling to the static arrow sizes.
                sizes = sorted(set(sizes).union(windows["static_sizes"]))
            hotspots = cursor_hotspots(theme, source, sizes)
        else:
            largest = 144 if path.suffix == ".ani" else 256
            sizes = [32, 48, 64, largest]
            hotspots = [None] * len(sizes)
        for size, expected_hotspot in zip(sizes, hotspots, strict=True):
            try:
                is_icon, hotspot = load_native_cursor(path, size)
            except OSError as error:
                raise OSError(f"{path}: LoadImageW/GetIconInfo failed at {size} px: {error}") from error
            if is_icon or not all(0 <= axis < size for axis in hotspot):
                raise ValueError(f"{path}: invalid cursor or hotspot at {size} px")
            if expected_hotspot is not None and hotspot != expected_hotspot:
                raise ValueError(f"{path}: expected hotspot {expected_hotspot} at {size} px, got {hotspot}")


def main() -> None:
    theme = load_theme()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="Directory containing the extracted Windows ZIP")
    parser.add_argument("--edition", choices=tuple(theme["editions"]), default="original")
    args = parser.parse_args()
    if sys.platform != "win32":
        parser.error("This check requires Windows")
    try:
        root = args.directory.resolve(strict=True)
        variants = edition_variants(theme, args.edition)
        schemes = [variant["name"] for variant in variants]
        if {path.name for path in root.iterdir() if path.is_dir()} != set(schemes):
            raise ValueError(f"{root}: expected scheme directories {', '.join(schemes)}")
        for variant in variants:
            scheme = variant["name"]
            check_scheme(root / scheme, edition_theme(theme, args.edition, platform="Windows"))
            print(f"{scheme}: 17 cursors loaded at all configured sizes, setup scripts verified")
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
