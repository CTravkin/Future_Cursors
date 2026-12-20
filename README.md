# Poise Cursor

**English** · [Русский](README.ru.md)

Poise is a cursor theme for Linux, Windows, and macOS, derived from [yeyushengfan258's Future Cursors](https://github.com/yeyushengfan258/Future-cursors).

<details open>
<summary><strong>Poise</strong></summary>

![Poise pointers and five-dot loading states across ten themes](Assets/Previews/Poise/Poise_Cursors.png)

</details>

<details>
<summary><strong>Future Original</strong></summary>

![Full Future Original preview above nine color cards in three rows](Assets/Previews/Future%20Original/Future_Cursors.png)

</details>

<details>
<summary><strong>Future Legacy</strong></summary>

![Full Future Legacy preview with the historical cursor shapes above nine color cards in three rows](Assets/Previews/Future%20Legacy/Future_Cursors.png)

</details>

## Features

- **Three editions.** Poise uses shadowless artwork. Future Original uses triangular directional pointers with a dot. Future Legacy restores 23 earlier shapes, including classic arrows and I-beams. The editions can be installed side by side.
- **Loading animations.** Poise uses five solid dots that rotate and pulse. Colored Future Original spinners use six shades of the theme accent.
- **Ten themes per edition.** The white pointer comes in Amber, Graphite, Cyan, Scarlet, and Violet. The black pointer comes in Gray, Amber, Cyan, Scarlet, and Violet.
- **Sources.** Editable SVGs and build settings in [`Source/`](Source/), with upstream commit [`587c14d`](https://github.com/yeyushengfan258/Future-cursors/commit/587c14d2f5bd2dc34095a4efbb1a729eb72a1d36) preserved in [`Upstream/`](Upstream/).
- **Themes.** [Ten palettes](Source/palettes.toml) share the same [SVG geometry](Source/Artwork/) in each edition. Legacy stores only the shapes that differ from Original.
- **Build scripts.** Scripts for [Linux](Source/Platforms/linux.py), [Windows](Source/Platforms/windows.py), and [macOS](Source/Platforms/macos.py).
- **Previews**
  - **Poise** · [Full previews](Assets/Previews/Poise/) · [Thumbnails](Assets/Previews/Poise/Thumbnails/)
  - **Future Original** · [Full previews](Assets/Previews/Future%20Original/) · [Thumbnails](Assets/Previews/Future%20Original/Thumbnails/)
  - **Future Legacy** · [Full previews](Assets/Previews/Future%20Legacy/) · [Thumbnails](Assets/Previews/Future%20Legacy/Thumbnails/)

## Platforms

| Platform | Format | Per theme | Cursor sizes |
| --- | --- | --- | --- |
| Linux | Xcursor and KDE SVG | Poise has 43 cursors and 86 aliases per format. Original and Legacy have 47 cursors and 66 aliases each | Scalable SVG. Xcursor nominal sizes 24, 30, 36, and 48 with frames at 32, 40, 48, and 64 px |
| Windows | `.cur`, `.ani` | 17 cursors (15 static, 2 animated) | 20 static sizes from 32 to 256 px<br>13 sizes from 32 to 256 px for Poise's working-in-background cursor<br>9 sizes from 32 to 144 px for the other animations |
| macOS | Mousecape `.cape` | 36 cursors with 45 mappings in Poise and 44 each in Original and Legacy | 32 px (1×) and 64 px (2×) |

Poise uses the same upright pointer for Windows Alternate Select and the Linux names `center_ptr`, `up-arrow`, and `up_arrow`. Linux keeps separate edge and corner markers. When upgrading a Linux theme, replace its directory as a unit to avoid retaining obsolete arrow files.

On macOS, Poise marks window resizing with a dot and panel or table resizing with a bar. When only one direction is available, only the corresponding arrowhead remains. The marker and hotspot stay in place.

On Windows, Poise has dedicated pointers for Location Select and Person Select. If Windows restores the default images for these roles after signing in or switching schemes, run the Poise theme's `install.cmd` to reapply them in the current session.

Poise uses 129 frames per loading animation on Windows and Linux and 24 on Mousecape, with a 2.15-second cycle on all three platforms. Future Original and Future Legacy use 23 frames per loading animation. The [theme configuration](Source/theme.toml) lists the exact sizes and role mappings.

## Operations

### Installation

Build Poise using the [instructions below](#build). Published archives are available under **Assets** in [Releases](https://github.com/CTravkin/Future_Cursors/releases). The archive opens into a `Poise`, `Future Original`, or `Future Legacy` folder. Installed theme names use the `Poise`, `Future`, or `Future Legacy` prefix.

#### Linux

1. Extract `Poise_Linux_X.Y.Z.tar.gz`, `Future_Original_Linux_X.Y.Z.tar.gz`, or `Future_Legacy_Linux_X.Y.Z.tar.gz`.
2. Copy the theme folder inside the edition folder, such as `Poise`, `Future`, or `Future-Legacy`, into `~/.local/share/icons/`. Create the `icons` folder if needed.
3. Select the cursor theme in your desktop settings. On GNOME, use GNOME Tweaks.

Each theme includes scalable SVG cursors for Plasma 6.2 or later on Wayland and Xcursor files for applications and desktops that use them. Extract the archive on Linux to preserve its symbolic links.

#### Windows

1. Extract `Poise_Windows_X.Y.Z.zip`, `Future_Original_Windows_X.Y.Z.zip`, or `Future_Legacy_Windows_X.Y.Z.zip`.
2. Open the folder for the theme you want and run `install.cmd`. The script installs and applies the theme for your Windows account using standard user permissions.

If installation fails, the script restores the previous registration, active scheme, and any cursor files it changed.

To remove a theme, run `uninstall.cmd` from its folder. The script restores the Windows default pointers if that theme is active. When removing a 1.0.1 installation, it unregisters the theme for your account and preserves the shared cursor files for other accounts.

Future Graphite is the white-pointer theme previously named Future Dark. Installing the current Future Dark replaces the scheme registered under that name.

#### macOS

1. Install [Mousecape](https://github.com/alexzielenski/Mousecape/releases).
2. Extract `Poise_macOS_X.Y.Z.zip`, `Future_Original_macOS_X.Y.Z.zip`, or `Future_Legacy_macOS_X.Y.Z.zip`, then open the `.cape` file for the theme you want.
3. Right-click the imported theme in Mousecape and select **Apply**. To apply the theme at login, select **Mousecape → Install Helper Tool**.

macOS 26 may require a [compatible Mousecape build](https://github.com/alexzielenski/Mousecape/issues/287).

### Build

Requires Python 3.11 or later and Inkscape.

```sh
python -m pip install -r Source/requirements.txt
python -m Source.build --edition poise --output Builds
```

Use `--edition original` or `--edition legacy` to build the corresponding edition, or omit `--edition` to build Original and Legacy together. Use `--platform Linux`, `--platform Windows`, or `--platform macOS` to select one platform. Pass the Inkscape path with `--inkscape` when needed. On Windows, use `inkscape.com`.

## Branches

| Branch | Purpose |
| --- | --- |
| `main` | Main development branch |
| `release` | Release builds and platform checks |

[GitHub Actions](.github/workflows/build.yml) runs the checks on pushes to `release`. A release tag `X.Y.Z` must point to a commit in `release` and match the version in [`Source/theme.toml`](Source/theme.toml). The same file holds the increasing build number `N`. After the checks pass, Actions attaches the six Original and Legacy archives to a draft titled **Future Cursors X.Y.Z (build N)**.
