# Poise Cursor

**English** · [Русский](README.ru.md)

Poise is a cursor theme for Linux, Windows, and macOS. See [NOTICE](Source/Artwork/Poise/NOTICE) for design credits and licenses.

<details open>
<summary><strong>Poise</strong></summary>

![Poise Amber cursors above nine accent colors, each shown in light and dark themes](Assets/Previews/Poise/Poise_Cursors.png)

</details>

<details>
<summary><strong>Future Original</strong></summary>

![Future Original cursors above light and dark pairs of Cyan, Scarlet and Violet, with Graphite, Dark and Dark Amber on the right](Assets/Previews/Future%20Original/Future_Cursors.png)

</details>

<details>
<summary><strong>Future Legacy</strong></summary>

![Future Legacy cursors above light and dark pairs of Cyan, Scarlet and Violet, with Graphite, Dark and Dark Amber on the right](Assets/Previews/Future%20Legacy/Future_Cursors.png)

</details>

## Features

- **Three editions.** Poise uses shadowless artwork. Future Original uses triangular directional pointers with a dot. Future Legacy restores 23 earlier shapes, including classic arrows and I-beams. The editions can be installed side by side.
- **Loading animations.** Poise uses five solid dots that rotate and pulse. Colored Future Original spinners use six shades of the theme accent.
- **18 Poise themes.** Each accent comes in a light and a dark scheme, such as `Poise Amber` and `Poise Amber Dark`. The accent stays the same on both pointers and their loading dots. Future Original and Future Legacy each retain their ten themes.
- **Sources.** Editable SVGs and build settings in [`Source/`](Source/), with upstream commit [`587c14d`](https://github.com/yeyushengfan258/Future-cursors/commit/587c14d2f5bd2dc34095a4efbb1a729eb72a1d36) preserved in [`Upstream/`](Upstream/).
- **Themes.** The [palettes](Source/palettes.toml) share the same [SVG geometry](Source/Artwork/) within each edition. Legacy stores only the shapes that differ from Original.
- **Build scripts.** Scripts for [Linux](Source/Platforms/linux.py), [Windows](Source/Platforms/windows.py), and [macOS](Source/Platforms/macos.py).
- **Previews**
  - **Poise** · [Full previews](Assets/Previews/Poise/) · [Thumbnails](Assets/Previews/Poise/Thumbnails/)
  - **Future Original** · [Full previews](Assets/Previews/Future%20Original/) · [Thumbnails](Assets/Previews/Future%20Original/Thumbnails/)
  - **Future Legacy** · [Full previews](Assets/Previews/Future%20Legacy/) · [Thumbnails](Assets/Previews/Future%20Legacy/Thumbnails/)

## Poise palette

| Accent | HEX | Light | Dark |
| --- | --- | --- | --- |
| Crimson | `#D90813` | [Poise Crimson](Assets/Previews/Poise/Poise_Crimson.png) | [Poise Crimson Dark](Assets/Previews/Poise/Poise_Crimson_Dark.png) |
| Copper | `#DC6C25` | [Poise Copper](Assets/Previews/Poise/Poise_Copper.png) | [Poise Copper Dark](Assets/Previews/Poise/Poise_Copper_Dark.png) |
| Amber | `#F09C00` | [Poise Amber](Assets/Previews/Poise/Poise_Amber.png) | [Poise Amber Dark](Assets/Previews/Poise/Poise_Amber_Dark.png) |
| Peridot | `#819548` | [Poise Peridot](Assets/Previews/Poise/Poise_Peridot.png) | [Poise Peridot Dark](Assets/Previews/Poise/Poise_Peridot_Dark.png) |
| Emerald | `#009473` | [Poise Emerald](Assets/Previews/Poise/Poise_Emerald.png) | [Poise Emerald Dark](Assets/Previews/Poise/Poise_Emerald_Dark.png) |
| Viridian | `#009499` | [Poise Viridian](Assets/Previews/Poise/Poise_Viridian.png) | [Poise Viridian Dark](Assets/Previews/Poise/Poise_Viridian_Dark.png) |
| Azure | `#0077CF` | [Poise Azure](Assets/Previews/Poise/Poise_Azure.png) | [Poise Azure Dark](Assets/Previews/Poise/Poise_Azure_Dark.png) |
| Amethyst | `#6E5AAE` | [Poise Amethyst](Assets/Previews/Poise/Poise_Amethyst.png) | [Poise Amethyst Dark](Assets/Previews/Poise/Poise_Amethyst_Dark.png) |
| Slate | `#646673` | [Poise Slate](Assets/Previews/Poise/Poise_Slate.png) | [Poise Slate Dark](Assets/Previews/Poise/Poise_Slate_Dark.png) |

All prohibition signs use Signal `#E6322F` on an off-white `#F8F7F4` disc. The skull uses the same two colors.

Three names reference Pantone [Peridot](https://www.pantone.com/na/en-us/color-finder/17-0336-tcx), [Emerald](https://www.pantone.com/color-finder/17-5641-tcx) and [Viridian Green](https://www.pantone.com/na/en-us/color-finder/17-5126-tcx), shortened to Viridian in Poise. The HEX values specify the screen colors used by the cursors.

## Platforms

| Platform | Format | Per theme | Cursor sizes |
| --- | --- | --- | --- |
| Linux | Xcursor and KDE SVG | 47 cursors per format with 87 aliases for Poise and 90 for Original and Legacy. Each theme includes a Cinnamon thumbnail | Scalable SVG and 14 Xcursor sizes (12, 18, 24, 30, 32, 36, 42, 48, 54, 60, 64, 66, 72 and 96) |
| Windows | `.cur`, `.ani` | 17 cursors (15 static, 2 animated) | 20 static sizes from 32 to 256 px<br>13 sizes from 32 to 256 px for Poise's working-in-background cursor<br>9 sizes from 32 to 144 px for the other animations |
| macOS | Mousecape `.cape` | Poise has 41 cursors and 51 mappings. Original and Legacy each have 36 cursors and 44 mappings | Poise includes 32, 64, 160 and 320 px (1×, 2×, 5× and 10×). Original and Legacy include 32 and 64 px |

On Linux, `cursors/` contains Xcursor files and the Cinnamon preview `thumbnail.png`. `cursors_scalable/` contains SVG cursors for Plasma 6.2 or later on Wayland. Nominal Xcursor size 24 uses a 32 × 32 px frame. `index.theme` lists the author and version. Cursor files include copyright and license information.

Poise uses the same upright pointer for Windows Alternate Select and the Linux names `center_ptr`, `up-arrow`, and `up_arrow`. Linux keeps separate edge and corner markers.

On macOS, Poise marks window resizing with a dot and panel or table resizing with a bar. When only one direction is available, only the corresponding arrowhead remains. The marker and hotspot stay in place.

Poise uses the same camera for window screenshots saved to a file or copied to the clipboard. The hotspot is at the center of the lens. The disappearing item cursor (Poof) keeps the arrow tip active and adds a white cross on a red badge.

The three Poise counting hands on macOS count up from zero to five, count down, or alternate between the two. One finger moves every half second. The hotspot stays in the center of the palm.

On Windows, Poise has dedicated pointers for Location Select and Person Select. If Windows restores the default images for these roles after signing in or switching schemes, run the Poise theme's `install.cmd` to reapply them in the current session.

Poise uses 129 frames per loading animation on Windows and Linux and 24 on Mousecape, with a 2.15-second cycle on all three platforms. Future Original and Future Legacy use 23 frames per loading animation. The [theme configuration](Source/theme.toml) lists the exact sizes and role mappings.

## Operations

### Installation

Build Poise using the [instructions below](#build). Published archives are available under **Assets** in [Releases](https://github.com/CTravkin/Poise_Cursor/releases). Open an archive to access the theme folders or Mousecape files directly.

#### Linux

1. Extract the `*_Linux_X.Y.Z.tar.gz` archive on Linux to preserve symbolic links.
2. Copy the entire theme folder into `~/.icons/`. When upgrading, move the old folder out first. For Poise Amber Dark, run these commands from the directory containing the extracted themes.

   ```sh
   mkdir -p ~/.icons
   cp -a Poise-Amber-Dark ~/.icons/
   ```

3. Select the cursor theme in your desktop settings. In Cinnamon, open **System Settings → Themes**. In GNOME, use **GNOME Tweaks**.

If the default pointer remains, check the path. In this example it should be `~/.icons/Poise-Amber-Dark/index.theme`. Some Xcursor builds skip `~/.local/share/icons/`.

#### Windows

1. Extract `Poise_Windows_X.Y.Z.zip`, `Future_Original_Windows_X.Y.Z.zip`, or `Future_Legacy_Windows_X.Y.Z.zip`.
2. Open the folder for the theme you want and run `install.cmd`. The script installs and applies the theme for your Windows account using standard user permissions.

Poise stores its cursor files in `%LOCALAPPDATA%\Poise`.

If installation fails, the script restores the previous registration, active scheme, and any cursor files it changed.

To remove a theme, run `uninstall.cmd` from its folder. The script restores the Windows default pointers if that theme is active. When removing a 1.0.1 installation, it unregisters the theme for your account and preserves the shared cursor files for other accounts.

Future Graphite is the white-pointer theme previously named Future Dark. Installing the current Future Dark replaces the scheme registered under that name.

#### macOS

1. Install [Mousecape](https://github.com/alexzielenski/Mousecape/releases).
2. Extract `Poise_macOS_X.Y.Z.zip`, `Future_Original_macOS_X.Y.Z.zip`, or `Future_Legacy_macOS_X.Y.Z.zip`, then open the `.cape` file for the theme you want.
3. Right-click the imported theme in Mousecape and select **Apply**. To apply the theme at login, select **Mousecape → Install Helper Tool**.

Each theme has a stable identifier, such as `poise_amber_dark` for Poise Amber Dark. All densities share the same 32-point canvas and hotspot.

`CapeVersion` contains the major and minor version. Check `Credits.txt` for the full version and build number. If Mousecape keeps two copies under the same name, apply the new one before removing the old one.

macOS 26 may require a [compatible Mousecape build](https://github.com/alexzielenski/Mousecape/issues/287).

### Build

Requires Python 3.11 or later and Inkscape.

```sh
python -m pip install -r Source/requirements.txt
python -m Source.build --edition poise --output Builds
```

Use `--edition original` or `--edition legacy` to build the corresponding edition, or omit `--edition` to build Original and Legacy together. Use `--platform Linux`, `--platform Windows`, or `--platform macOS` to select one platform. Pass the Inkscape path with `--inkscape` when needed. On Windows, use `inkscape.com`.

For a smaller Poise build, add `--poise-linux-sizes 24 30 32 36 42 48 64 96` to select just those Xcursor sizes. The option accepts integers from 12 to 240 and leaves the scalable SVGs and animation timing unchanged.

## Branches

| Branch | Purpose |
| --- | --- |
| `main` | Main development branch |
| `release` | Release builds and platform checks |

[GitHub Actions](.github/workflows/build.yml) runs the checks on pushes to `release`. A release tag `X.Y.Z` must point to a commit in `release` and match the version in [`Source/theme.toml`](Source/theme.toml). The same file holds the increasing build number `N`. After the checks pass, Actions attaches the six Original and Legacy archives to a draft titled **Future Cursors X.Y.Z (build N)**.
