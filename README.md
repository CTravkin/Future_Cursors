# Future Cursors

**English** · [Русский](README.ru.md)

Cursor themes for Linux, Windows, and macOS.

This edition is based on [yeyushengfan258's original repository](https://github.com/yeyushengfan258/Future-cursors).

<details open>
<summary><strong>Future Original</strong></summary>

![Full Future Original preview above nine color cards in three rows](Assets/Previews/Future%20Original/Future_Cursors.png)

</details>

<details>
<summary><strong>Future Legacy</strong></summary>

![Full Future Legacy preview with the historical cursor shapes above nine color cards in three rows](Assets/Previews/Future%20Legacy/Future_Cursors.png)

</details>

## Features

- **Two editions.** Future Original uses the final upstream shapes, including the text cursors with triangular ends. Future Legacy restores nine shapes redesigned in March 2021 and the two classic text cursors for horizontal and vertical writing. Both editions can be installed side by side.
- **Loading animations.** Future Original uses six lightness steps for its loading segments. Future Legacy uses a single accent color across its loading segments.
- **Ten themes per edition.** The white pointer comes in Amber, Graphite, Cyan, Scarlet, and Violet. The black pointer comes in Gray, Amber, Cyan, Scarlet, and Violet.
- **Sources.** Editable SVGs and build settings in [`Source/`](Source/), with upstream commit [`587c14d`](https://github.com/yeyushengfan258/Future-cursors/commit/587c14d2f5bd2dc34095a4efbb1a729eb72a1d36) preserved in [`Upstream/`](Upstream/).
- **Themes.** [Ten palettes](Source/theme.toml) share [four SVG sets](Source/Artwork/). Scarlet and Violet reuse Light-Amber. All dark palettes use Dark-Gray. Legacy stores only the shapes that differ from Original.
- **Build scripts.** Scripts for [Linux](Source/Platforms/linux.py), [Windows](Source/Platforms/windows.py), and [macOS](Source/Platforms/macos.py).
- **Previews**
  - **Future Original** · [Full previews](Assets/Previews/Future%20Original/) · [Thumbnails](Assets/Previews/Future%20Original/Thumbnails/)
  - **Future Legacy** · [Full previews](Assets/Previews/Future%20Legacy/) · [Thumbnails](Assets/Previews/Future%20Legacy/Thumbnails/)

## Platforms

| Platform | Format | Per theme | Cursor sizes |
| --- | --- | --- | --- |
| Linux | Xcursor in `cursors/` and KDE SVG in `cursors_scalable/` | 47 cursors, 66 aliases in each format | Scalable SVG. Xcursor nominal sizes 24, 30, 36, and 48 with frames at 32, 40, 48, and 64 px |
| Windows | `.cur`, `.ani` | 17 cursors (15 static, 2 animated) | 20 static sizes from 32 to 256 px<br>12 sizes from 32 to 256 px for Future Original’s working-in-background cursor<br>9 sizes from 32 to 144 px for the other animations |
| macOS | Mousecape `.cape` | 44 role mappings for 36 cursors | 32 px (1×) and 64 px (2×) |

The busy cursor and the pointer with a busy indicator each use 23 frames. The [theme configuration](Source/theme.toml) lists the exact sizes and role mappings.

## Operations

### Installation from Releases

In [Releases](https://github.com/CTravkin/Future_Cursors/releases), choose the archive for your edition and platform under **Assets**. The archive opens into a `Future Original` or `Future Legacy` folder. Installed Original themes are named `Future`, `Future Cyan`, and so on. Legacy themes use `Future Legacy` as the prefix.

#### Linux

1. Download and extract `Future_Original_Linux_X.Y.Z.tar.gz` or `Future_Legacy_Linux_X.Y.Z.tar.gz`.
2. Copy the theme folder inside the edition folder, such as `Future` or `Future-Legacy`, into `~/.local/share/icons/`. Create the `icons` folder if needed.
3. Select the cursor theme in your desktop settings. On GNOME, use GNOME Tweaks.

Install the entire theme folder with both cursor directories. Plasma 6.2 or later on Wayland can use the scalable SVG cursors, and applications that use Xcursor can use the raster cursors from the same theme. Extract the archive on Linux to preserve its symbolic links.

#### Windows

1. Download and extract `Future_Original_Windows_X.Y.Z.zip` or `Future_Legacy_Windows_X.Y.Z.zip`.
2. Open the folder for the theme you want and run `install.cmd`. The script installs and applies the theme for your Windows account using standard user permissions.

If installation fails, the script restores the previous registration, active scheme, and any cursor files it changed.

To remove a theme, run `uninstall.cmd` from its folder. The script restores the Windows default pointers if that theme is active. When removing a 1.0.1 installation, it unregisters the theme for your account and preserves the shared cursor files for other accounts.

Future Graphite is the white-pointer theme previously named Future Dark. Installing the current Future Dark replaces the scheme registered under that name.

#### macOS

1. Install [Mousecape](https://github.com/alexzielenski/Mousecape/releases).
2. Download and extract `Future_Original_macOS_X.Y.Z.zip` or `Future_Legacy_macOS_X.Y.Z.zip`, then open the `.cape` file for the theme you want.
3. Right-click the imported theme in Mousecape and select **Apply**. To apply the theme at login, select **Mousecape → Install Helper Tool**.

macOS 26 may require a [compatible Mousecape build](https://github.com/alexzielenski/Mousecape/issues/287).

### Build

Requires Python 3.11 or later and Inkscape.

```sh
python -m pip install -r Source/requirements.txt
python -m Source.build --output Builds
```

The default build produces all six archives. Use `--edition original` or `--edition legacy` to select one edition and `--platform Linux`, `--platform Windows`, or `--platform macOS` to select one platform. Pass the Inkscape path with `--inkscape` when needed. On Windows, use `inkscape.com`.

## Branches

| Branch | Purpose |
| --- | --- |
| `main` | Main development branch |
| `release` | Release builds and platform checks |

[GitHub Actions](.github/workflows/build.yml) runs the checks on pushes to `release`. A release tag `X.Y.Z` must point to a commit in `release` and match the version in [`Source/theme.toml`](Source/theme.toml). The same file holds the increasing build number `N`. After the checks pass, Actions attaches the six archives to a draft titled **Future Cursors X.Y.Z (build N)**.
