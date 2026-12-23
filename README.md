# Poise Cursor

**English** · [Русский](README.ru.md)

Poise offers **18 HiDPI cursor themes** in nine accent colors, each with a light and a dark version. Each theme includes **47 cursors on Linux, 17 on Windows and 41 on macOS**, with separate animations for background work and waiting.

Raster sizes range from 16 to 128 px on Linux, 32 to 256 px on Windows and 32 to 320 px on macOS, depending on the cursor. The Linux package also includes scalable SVGs for KDE Plasma.

<details open>
<summary><strong>Poise</strong></summary>

![Poise Amber cursor set and all nine light and dark pairs](Assets/Previews/Poise/Poise_Cursors.png)

</details>

Poise originally drew inspiration from [Future Cursors](https://github.com/yeyushengfan258/Future-cursors) by **yeyushengfan258**. This repository also maintains Future for all three platforms, preserving the original artist’s design in two editions.

<details>
<summary><strong>Future Original</strong></summary>

![Future Original cursors with triangular direction markers and ten theme previews](Assets/Previews/Future%20Original/Future_Cursors.png)

</details>

<details>
<summary><strong>Future Legacy</strong></summary>

![Future Legacy cursors with classic arrows and ten theme previews](Assets/Previews/Future%20Legacy/Future_Cursors.png)

</details>

## Features

All three editions can be installed side by side. Each includes the standard arrow, help, link, precision selection, move, resize and unavailable cursors. During background work the spinner appears beside the arrow. During a wait it replaces the arrow.

| Task | Linux | Windows | macOS |
| --- | --- | --- | --- |
| Select and open | Reversed arrow, context menu | Alternate Select, Location Select, Person Select | Context menu |
| Select text or cells | Horizontal and vertical text, cells | Horizontal text | Horizontal and vertical text, cells |
| Draw and sample colors | Pencil, pen, eyedropper | Handwriting pen | — |
| Drag items | Open and closed hands, copy, alias, rejected drop | Move, unavailable | Open and closed hands, copy, alias |
| Resize windows | Edges, corners and axes | Horizontal, vertical and both diagonals | One-way and two-way resizing |
| Adjust tables and panels | Row and column dividers | — | Row and column dividers |
| Zoom and scroll | Zoom in and out, all-direction scrolling | — | Zoom in and out |
| Capture the screen | — | — | Crosshair for area selection, camera for windows in Poise |

A dash means the theme supplies no dedicated cursor for that task. Applications can provide their own cursors.

### Poise

- Shadowless pointers and the five pulsing dots of the spinner share the same accent in both light and dark themes. Prohibition signs and the skull stay red and white across all themes.
- **Linux** uses the upright arrow for `center_ptr`, `up-arrow` and `up_arrow`.
- **Windows** uses the same arrow for Alternate Select. Location Select and Person Select each have a distinct badge on the pointing hand.
- **macOS** distinguishes window resizing, divider movement and other system actions.
  - A dot marks window resizing and a bar marks a divider. When only one direction is available, one arrowhead remains. The marker and hotspot stay fixed.
  - Window captures use the center of the camera lens for both file and clipboard output. When an item disappears on drop, a white cross on a red badge appears beside the arrow.
  - Three hand animations count from zero to five, back down or both ways. One finger moves every half second. The hotspot stays in the center of the palm.

[Full previews](Assets/Previews/Poise/) · [Thumbnails](Assets/Previews/Poise/Thumbnails/)

### Future

Both editions include ten themes. On Windows, the link, location and person roles share the pointing hand.

- **Original** pairs triangular direction markers with dots. Its colored spinners use six shades. [Full previews](Assets/Previews/Future%20Original/) · [Thumbnails](Assets/Previews/Future%20Original/Thumbnails/)
- **Legacy** restores 23 earlier shapes, including stem arrows and I-beams. Its spinners use one accent throughout. [Full previews](Assets/Previews/Future%20Legacy/) · [Thumbnails](Assets/Previews/Future%20Legacy/Thumbnails/)

## Platforms

The figures below describe default builds from `main`. Counts are per theme. Linux aliases and repeated Mousecape mappings do not add to the cursor count.

| Format | Shared specifications | Poise | Each Future edition |
| --- | --- | --- | --- |
| Linux · Xcursor and SVG | 47 cursors, 2 animated. 14 nominal Xcursor sizes from 12 to 96. Scalable SVGs for KDE Plasma 6.2+ on Wayland | 87 aliases per format | 90 aliases per format |
| Windows · `.cur` and `.ani` | 15 static cursors in 20 sizes (32–256 px). Wait in 9 sizes (32–144 px) | Working in Background in 13 sizes (32–256 px) | Working in Background in 12 sizes (32–256 px) |
| macOS · Mousecape `.cape` | 32 pt canvas, fixed hotspot at 1×, 2×, 5× and 10× (32, 64, 160 and 320 px) | 41 cursors, 5 animated, 51 mappings | 36 cursors, 2 animated, 45 mappings |
| Loading animations | Wait and Working in Background | 2.15 s per cycle, 129 frames on Linux and Windows, 24 on macOS | 23 frames per cycle on all platforms |

<details>
<summary>Package layout and metadata</summary>

- **Linux** · `cursors/` contains Xcursor files and the Cinnamon preview `thumbnail.png`. Nominal size 24 uses a 32 × 32 px frame. `cursors_scalable/` contains SVGs. `index.theme` lists the author and version. Cursor files include copyright and license information.
- **macOS** · Each theme has a stable identifier such as `poise_amber_dark`. `CapeVersion` stores the major and minor version. See `Credits.txt` for the full version and build number.

</details>

## Operations

### Installation

[Build Poise from source](#build). For Future, download the archive for your edition and platform from **Assets** in [Releases](https://github.com/CTravkin/Poise_Cursor/releases). Installation is the same for all editions.

#### Linux

1. Extract `*_Linux_X.Y.Z.tar.gz` on Linux to preserve symbolic links.
2. Copy the entire folder containing `index.theme` to `~/.icons/` without `sudo`. Move any previous copy out first. From the directory containing the extracted themes, run these commands with your theme folder in place of `Poise-Amber-Dark`.

   ```sh
   mkdir -p ~/.icons
   cp -a Poise-Amber-Dark ~/.icons/
   ```

3. Choose the cursor theme in your desktop settings. In Cinnamon, open **System Settings → Themes → Mouse Pointer**. In GNOME, use **GNOME Tweaks**.

If the default pointer remains, check the installed theme. In this example, `~/.icons/Poise-Amber-Dark/index.theme` should exist and `cursors/left_ptr` inside the theme should link to `default`. Some Xcursor builds skip `~/.local/share/icons/`.

#### Windows

Extract `*_Windows_X.Y.Z.zip` and run `install.cmd` from the desired theme folder. It applies the scheme to your account without administrator rights. Run `uninstall.cmd` to remove it. Removing the active scheme restores the Windows defaults.

<details>
<summary>Windows upgrades and recovery</summary>

The installer rolls back changes to the registration, active scheme and cursor files on failure.

- **Poise** stores its files in `%LOCALAPPDATA%\Poise`. If Windows resets the location and person pointers at sign-in or after switching schemes, rerun `install.cmd` for the current session.
- **Future** · The former white-pointer Future Dark is now Future Graphite. Installing the new Future Dark replaces the scheme registered under that name. Uninstalling a shared 1.0.1 scheme removes only your registration and preserves the files for other accounts.

</details>

#### macOS

Install [Mousecape](https://github.com/alexzielenski/Mousecape/releases), extract `*_macOS_X.Y.Z.zip` and open the desired `.cape` file. Right-click the imported theme and choose **Apply**. For automatic activation at login, choose **Mousecape → Install Helper Tool**.

macOS 26 may require a [compatible Mousecape build](https://github.com/alexzielenski/Mousecape/issues/287). If two copies appear after an update, apply the new one before removing the old one.

### Build

Run from the repository root with Python 3.11+ and Inkscape. Use `--inkscape` to specify the executable if needed (`inkscape.com` on Windows).

```sh
python -m pip install -r Source/requirements.txt
python -m Source.build --edition poise --output Builds
```

- **All editions** · Select one platform with `--platform Linux`, `--platform Windows` or `--platform macOS`. Use `--linux-sizes 24 30 32 36 42 48 64 96` to limit Xcursor sizes without changing SVGs or animation timing. Nominal sizes can range from 12 to 240.
- **Poise** · The command above builds three archives. Use `--poise-linux-sizes` to override Xcursor sizes for Poise alone.
- **Future** · Replace `--edition poise` with `--edition original` or `--edition legacy`. Omit `--edition` to build both Future editions (six archives).

### Sources and credits

The [palettes](Source/palettes.toml) share the same [SVG artwork](Source/Artwork/) within each edition. Legacy stores only the shapes that differ from Original. The [theme configuration](Source/theme.toml) defines sizes and role mappings for the [Linux](Source/Platforms/linux.py), [Windows](Source/Platforms/windows.py) and [macOS](Source/Platforms/macos.py) builders.

- **Poise** · [Design credits and licenses](Source/Artwork/Poise/NOTICE)
- **Future** · [Credits and licenses](NOTICE). [Upstream](Upstream/) preserves the original artwork at [`587c14d`](https://github.com/yeyushengfan258/Future-cursors/commit/587c14d2f5bd2dc34095a4efbb1a729eb72a1d36).

## Branches

| Branch | Purpose |
| --- | --- |
| `main` | Main development branch |
| `release` | Release builds and platform checks |

[GitHub Actions](.github/workflows/build.yml) runs the checks on pushes to `release`. A release tag `X.Y.Z` must point to a commit in `release` and match the version in [`Source/theme.toml`](Source/theme.toml). The same file holds the increasing build number `N`. After the checks pass, Actions attaches the six Original and Legacy archives to a draft titled **Future Cursors X.Y.Z (build N)**.
