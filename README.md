# Future Cursors

**English** · [Русский](README.ru.md)

Cursor themes for Linux, Windows, and macOS.

This edition is based on [yeyushengfan258's original repository](https://github.com/yeyushengfan258/Future-cursors).

![Full Future preview above three rows. First Cyan, Scarlet, and Violet. Then Graphite with a white pointer, Dark, and Dark Amber. Last Dark Cyan, Dark Scarlet, and Dark Violet](Assets/Previews/Future_Cursors.png)

## Features

- **Ten themes.** Future uses a white pointer with an amber accent. The other white-pointer themes are Graphite, Cyan, Scarlet, and Violet. The black-pointer themes are Future Dark, Dark Amber, Dark Cyan, Dark Scarlet, and Dark Violet.
- **Sources.** Editable SVGs and build settings in [`Source/`](Source/), with upstream commit [`587c14d`](https://github.com/yeyushengfan258/Future-cursors/commit/587c14d2f5bd2dc34095a4efbb1a729eb72a1d36) preserved in [`Upstream/`](Upstream/).
- **Build scripts.** Scripts for [Linux](Linux/), [Windows](Windows/), and [macOS](macOS/).
- **Previews.** Every theme has a [full preview](Assets/Previews/) and a [thumbnail](Assets/Previews/Thumbnails/).

## Platforms

| Platform | Format | Per theme | Cursor sizes |
| --- | --- | --- | --- |
| Linux | Xcursor | 47 cursors, 66 aliases | Nominal sizes 24, 30, 36, 48 with frames at 32, 40, 48, 64 px, respectively |
| Windows | `.cur`, `.ani` | 17 cursors (15 static, 2 animated) | 20 static sizes from 32 to 256 px and 9 animated sizes from 32 to 144 px |
| macOS | Mousecape `.cape` | 44 role mappings for 36 cursors | 32 px (1×) and 64 px (2×) |

The busy cursor and the pointer with a busy indicator each use 23 frames. The [theme configuration](Source/theme.toml) lists the exact sizes and role mappings.

## Operations

### Installation from Releases

Open [Releases](https://github.com/CTravkin/Future_Cursors/releases) and choose the archive for your platform under **Assets**.

#### Linux

1. Download and extract `Future_Linux_X.Y.Z.tar.gz`.
2. Copy the theme folder, such as `Future`, into `~/.local/share/icons/`. Create the `icons` folder if needed.
3. Select the cursor theme in your desktop settings. On GNOME, use GNOME Tweaks.

#### Windows

1. Download and extract `Future_Windows_X.Y.Z.zip`.
2. Open the folder for the theme you want and run `install.cmd`. The script installs and applies the theme for your Windows account using standard user permissions.

To remove a theme, run `uninstall.cmd` from its folder. The script restores the Windows default pointers if that theme is active. When removing a 1.0.1 installation, it unregisters the theme for your account and preserves the shared cursor files for other accounts.

Future Graphite is the white-pointer theme previously named Future Dark. Installing the current Future Dark replaces the scheme registered under that name.

#### macOS

1. Install [Mousecape](https://github.com/alexzielenski/Mousecape/releases).
2. Download and extract `Future_macOS_X.Y.Z.zip`, then open the `.cape` file for the theme you want.
3. Right-click the imported theme in Mousecape and select **Apply**. To apply the theme at login, select **Mousecape → Install Helper Tool**.

macOS 26 may require a [compatible Mousecape build](https://github.com/alexzielenski/Mousecape/issues/287).

### Build

Requires Python 3.11 or later and Inkscape.

```sh
python -m pip install -r requirements.txt
python build.py --output Builds
```

To build one archive, add `--platform Linux`, `--platform Windows`, or `--platform macOS`. If Inkscape is missing from `PATH`, pass its path with `--inkscape`. On Windows, use `inkscape.com`.

## Branches

| Branch | Purpose |
| --- | --- |
| `main` | Main development branch |
| `release` | Release builds and platform checks |

[GitHub Actions](.github/workflows/build.yml) runs the checks on pushes to `release`. A release tag `X.Y.Z` must point to a commit in `release` and match the version in [`Source/theme.toml`](Source/theme.toml). The same file holds the increasing build number `N`. After the checks pass, Actions attaches the three archives to a draft titled **Future Cursors X.Y.Z (build N)**.
