"""Load the packaged themes through libXcursor on an X11 display."""

import argparse
import os
from ctypes import CDLL, c_char_p, c_int, c_ulong, c_void_p
from pathlib import Path

from Source.build import edition_variants, load_theme


def main() -> None:
    config = load_theme()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("theme_root", type=Path, help="Directory containing the extracted themes")
    parser.add_argument("--edition", choices=tuple(config["editions"]), default="original")
    args = parser.parse_args()
    os.environ["XCURSOR_PATH"] = str(args.theme_root.resolve())
    themes = [variant["name"].replace(" ", "-") for variant in edition_variants(config, args.edition)]
    if {path.name for path in args.theme_root.iterdir() if path.is_dir()} != set(themes):
        raise SystemExit(f"Unexpected themes in {args.theme_root}")

    xlib = CDLL("libX11.so.6")
    xcursor = CDLL("libXcursor.so.1")
    xlib.XOpenDisplay.argtypes = [c_char_p]
    xlib.XOpenDisplay.restype = c_void_p
    xlib.XCloseDisplay.argtypes = [c_void_p]
    xlib.XFreeCursor.argtypes = [c_void_p, c_ulong]
    xlib.XSync.argtypes = [c_void_p, c_int]
    xcursor.XcursorSupportsAnim.argtypes = [c_void_p]
    xcursor.XcursorSupportsARGB.argtypes = [c_void_p]
    xcursor.XcursorSetTheme.argtypes = [c_void_p, c_char_p]
    xcursor.XcursorSetDefaultSize.argtypes = [c_void_p, c_int]
    xcursor.XcursorLibraryLoadCursor.argtypes = [c_void_p, c_char_p]
    xcursor.XcursorLibraryLoadCursor.restype = c_ulong

    display = xlib.XOpenDisplay(None)
    if not display:
        raise SystemExit("Cannot open the X11 display")

    try:
        if not (xcursor.XcursorSupportsARGB(display) and xcursor.XcursorSupportsAnim(display)):
            raise SystemExit("The X11 display lacks ARGB or animated cursor support")

        for theme in themes:
            if not xcursor.XcursorSetTheme(display, theme.encode("ascii")):
                raise SystemExit(f"Cannot select cursor theme {theme}")
            for size in config["nominal_sizes"]:
                if not xcursor.XcursorSetDefaultSize(display, size):
                    raise SystemExit(f"Cannot select cursor size {size}")
                for name in (
                    "default", "wait", "progress", "left_ptr", "03b6e0fcb3499374a867c041f52298f0",
                    "ew-resize", "ns-resize", "col-resize", "row-resize", "crosshair", "pencil",
                    "fleur", "size_fdiag", "size_bdiag",
                ):
                    cursor = xcursor.XcursorLibraryLoadCursor(display, name.encode("ascii"))
                    if not cursor:
                        raise SystemExit(f"Cannot load {theme}/{name} at nominal size {size}")
                    xlib.XFreeCursor(display, cursor)
            xlib.XSync(display, 0)
            print(f"Loaded {theme} at all four nominal sizes")
    finally:
        xlib.XCloseDisplay(display)


if __name__ == "__main__":
    main()
