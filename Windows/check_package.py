"""Check an extracted Windows distribution with Win32 without installing it."""

import argparse
import ctypes
from ctypes import wintypes
import os
from pathlib import Path
import sys


ROLE_ORDER = (
    "arrow", "helpsel", "working", "busy", "cross", "beam", "pen", "unavail",
    "ns", "ew", "nwse", "nesw", "move", "up", "link", "pin", "person",
)
SCHEME_NAMES = ("Future Amber", "Future Cyan", "Future Dark", "Future Black")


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


def read_native_inf(path):
    class InfContext(ctypes.Structure):
        _fields_ = [
            ("inf", ctypes.c_void_p), ("current_inf", ctypes.c_void_p),
            ("section", wintypes.UINT), ("line", wintypes.UINT),
        ]

    setup = ctypes.WinDLL("setupapi", use_last_error=True)
    context_pointer = ctypes.POINTER(InfContext)
    setup.SetupOpenInfFileW.argtypes = [
        wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD, ctypes.POINTER(wintypes.UINT),
    ]
    setup.SetupOpenInfFileW.restype = wintypes.HANDLE
    setup.SetupCloseInfFile.argtypes = [wintypes.HANDLE]
    setup.SetupFindFirstLineW.argtypes = [
        wintypes.HANDLE, wintypes.LPCWSTR, wintypes.LPCWSTR, context_pointer,
    ]
    setup.SetupGetStringFieldW.argtypes = [
        context_pointer, wintypes.DWORD, wintypes.LPWSTR, wintypes.DWORD,
        ctypes.POINTER(wintypes.DWORD),
    ]
    setup.SetupGetTargetPathW.argtypes = [
        wintypes.HANDLE, context_pointer, wintypes.LPCWSTR, wintypes.LPWSTR,
        wintypes.DWORD, ctypes.POINTER(wintypes.DWORD),
    ]
    setup.SetupGetLineCountW.argtypes = [wintypes.HANDLE, wintypes.LPCWSTR]
    setup.SetupGetLineCountW.restype = wintypes.LONG

    inf = setup.SetupOpenInfFileW(str(path), None, 2, None)
    if inf == ctypes.c_void_p(-1).value:
        raise ctypes.WinError(ctypes.get_last_error())
    buffer = ctypes.create_unicode_buffer(4096)

    def read_fields(section, key, count):
        context = InfContext()
        if not setup.SetupFindFirstLineW(inf, section, key, ctypes.byref(context)):
            raise ctypes.WinError(ctypes.get_last_error())
        values = []
        for index in range(1, count + 1):
            if not setup.SetupGetStringFieldW(ctypes.byref(context), index, buffer, len(buffer), None):
                raise ctypes.WinError(ctypes.get_last_error())
            values.append(buffer.value)
        return values

    try:
        [copy_section] = read_fields("DefaultInstall", "CopyFiles", 1)
        [registry_section] = read_fields("DefaultInstall", "AddReg", 1)
        registry = read_fields(registry_section, None, 5)
        if not setup.SetupGetTargetPathW(inf, None, copy_section, buffer, len(buffer), None):
            raise ctypes.WinError(ctypes.get_last_error())
        return registry, Path(buffer.value), setup.SetupGetLineCountW(inf, copy_section)
    finally:
        setup.SetupCloseInfFile(inf)


def check_scheme(directory: Path) -> None:
    scheme = directory.name
    names = [
        f"future_{role}.{'ani' if role in ('working', 'busy') else 'cur'}"
        for role in ROLE_ORDER
    ]
    expected = set(names) | {"install.inf"}
    if {path.name for path in directory.iterdir() if path.is_file()} != expected:
        raise ValueError(f"{directory}: expected install.inf and 17 Windows cursor files")

    registry, target, count = read_native_inf(directory / "install.inf")
    expected_target = Path(os.environ["SystemRoot"]) / "Cursors" / scheme
    expected_registry = ["HKCU", "Control Panel\\Cursors\\Schemes", scheme, "0x00020000"]
    if target != expected_target or count != len(names) or registry[:4] != expected_registry:
        raise ValueError(f"{directory / 'install.inf'}: invalid scheme or install destination")
    if [Path(path) for path in registry[4].split(",")] != [target / name for name in names]:
        raise ValueError(f"{directory / 'install.inf'}: cursor paths do not match the Windows scheme")

    overridden = {"future_helpsel.cur": (6, 4), "future_up.cur": (16, 8)}
    for name in names:
        path = directory / name
        largest = 144 if path.suffix == ".ani" else 256
        for size in (32, 48, 64, largest):
            try:
                is_icon, hotspot = load_native_cursor(path, size)
            except OSError as error:
                raise OSError(f"{path}: LoadImageW/GetIconInfo failed at {size} px: {error}") from error
            if is_icon or not all(0 <= axis < size for axis in hotspot):
                raise ValueError(f"{path}: invalid cursor or hotspot at {size} px")
            if name in overridden:
                expected_hotspot = tuple(round(axis * size / 32) for axis in overridden[name])
                if hotspot != expected_hotspot:
                    raise ValueError(f"{path}: expected hotspot {expected_hotspot} at {size} px, got {hotspot}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="Directory containing the extracted Windows ZIP")
    args = parser.parse_args()
    if sys.platform != "win32":
        parser.error("This check requires Windows")
    try:
        root = args.directory.resolve(strict=True)
        if {path.name for path in root.iterdir() if path.is_dir()} != set(SCHEME_NAMES):
            raise ValueError(f"{root}: expected scheme directories {', '.join(SCHEME_NAMES)}")
        for scheme in SCHEME_NAMES:
            check_scheme(root / scheme)
            print(f"{scheme}: 17 cursors loaded at four sizes, INF resolved")
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
