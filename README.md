# Poise Cursor

**English** · [Русский](README.ru.md)

Poise is a collection of **18 cursor themes** in nine accent colors, designed to cover the full set of standard pointers on each platform. Each theme includes **47 cursors on Linux, 17 on Windows and 41 on macOS**, with separate animations for background work and waiting.

Raster sizes range from 16 to 128 px on Linux, 32 to 256 px on Windows and 32 to 320 px on macOS, depending on the cursor. The Linux package also includes scalable SVGs for KDE Plasma.

<details open>
<summary><strong>Poise</strong></summary>

[Full previews](Assets/Previews/Poise/) · [Thumbnails](Assets/Previews/Poise/Thumbnails/)

![Poise Amber cursor set and all nine light and dark pairs](Assets/Previews/Poise/Poise_Cursors.png)

</details>

Poise originally drew inspiration from [Future Cursors](https://github.com/yeyushengfan258/Future-cursors) by **yeyushengfan258**. The project also maintains Future Original and Future Legacy across all three platforms, preserving the original artist’s vision.

<details>
<summary><strong>Future Original</strong></summary>

[Full previews](Assets/Previews/Future%20Original/) · [Thumbnails](Assets/Previews/Future%20Original/Thumbnails/)

![Future Original cursors with triangular direction markers and ten theme previews](Assets/Previews/Future%20Original/Future_Cursors.png)

</details>

<details>
<summary><strong>Future Legacy</strong></summary>

[Full previews](Assets/Previews/Future%20Legacy/) · [Thumbnails](Assets/Previews/Future%20Legacy/Thumbnails/)

![Future Legacy cursors with classic arrows and ten theme previews](Assets/Previews/Future%20Legacy/Future_Cursors.png)

</details>

## Features

| Platforms | Cursors shared by Poise, Future Original and Future Legacy |
| --- | --- |
| Linux, Windows, macOS | Default arrow, help, link, crosshair, unavailable, horizontal text, wait and working in background |
| Linux, Windows, macOS | Move, horizontal and vertical resizing, resizing along both diagonals |
| Linux, Windows | Pencil for drawing and handwriting |
| Linux, macOS | Context menu, open and closed hands, copy, alias |
| Linux, macOS | Vertical text, cell selection, row and column dividers, zoom in and out |
| Linux, macOS | Resize handles for all four window edges and corners |
| Linux | Reversed and upright arrows, pen, eyedropper, rejected drop, all-direction scrolling, skull, X11 and Wayland symbols |
| macOS | Crosshair for capturing a screen area |

| Platform | Action | Poise | Future Original and Legacy |
| --- | --- | --- | --- |
| Linux | Scroll left, right, up or down | Arrows with an accent dot | Triangles in Original, stem arrows in Legacy |
| Windows | Alternate Select | Upright arrow | Triangle with a dot in Original, stem arrow in Legacy |
| Windows | Location Select and Person Select | Pointing hand with a map pin or person badge | Both use the link pointer |
| macOS | Resize a window or panel in one direction | Arrow with a dot for windows or a divider for panels | Edge, corner or directional pointer |
| macOS | Capture a window | Camera | — |
| macOS | Drag an item away to remove it | Arrow with a red cross badge | — |
| macOS | Count on fingers | Three animations (0 → 5, 5 → 0, 0 → 5 → 0) | — |

A dash means the theme leaves the system cursor unchanged for that action.

### Poise

Each of the nine accent colors comes in a light and a dark theme.

### Future

Each edition includes ten themes, five light and five dark.

- **Original** uses triangular direction markers with a dot.
- **Legacy** restores 23 classic shapes, including stem arrows and I-beams.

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

[Build Poise from source](#build). For Future, download the archive for the desired edition and platform from **Assets** in [Future Cursors 1.17.8](https://github.com/CTravkin/Poise_Cursor/releases/tag/1.17.8). Installation is the same for all editions.

#### Linux

1. Extract `*_Linux_X.Y.Z.tar.gz` on Linux to preserve symbolic links.
2. Copy the entire folder containing `index.theme` to `~/.icons/` without `sudo`. Move any previous copy out first. Run the commands from the directory containing the extracted themes. Replace `Poise-Amber-Dark` with the desired folder name.

   ```sh
   mkdir -p ~/.icons
   cp -a Poise-Amber-Dark ~/.icons/
   ```

3. Choose the cursor theme in the desktop settings. In Cinnamon, open **System Settings → Themes → Mouse Pointer**. In GNOME, use **GNOME Tweaks**.

If the default pointer remains, check the installed theme. For Poise Amber Dark, `~/.icons/Poise-Amber-Dark/index.theme` should exist and `cursors/left_ptr` inside the theme should link to `default`. Some Xcursor builds skip `~/.local/share/icons/`.

#### Windows

Extract `*_Windows_X.Y.Z.zip` and run `install.cmd` from the desired theme folder. The installer applies the scheme to the current account without administrator rights. Run `uninstall.cmd` to remove the scheme. Removing the active scheme restores the Windows defaults.

<details>
<summary>Windows upgrades and recovery</summary>

The installer rolls back changes to the registration, active scheme and cursor files on failure.

- **Poise** stores cursor files in `%LOCALAPPDATA%\Poise`. If Windows resets the location and person pointers at sign-in or after switching schemes, rerun `install.cmd` for the current session.
- **Future** · The former white-pointer Future Dark is now Future Graphite. Installing the new Future Dark replaces the scheme registered under that name. Uninstalling a shared 1.0.1 scheme removes only the current account’s registration and preserves the files for other accounts.

</details>

#### macOS

Install [Mousecape](https://github.com/alexzielenski/Mousecape/releases), extract `*_macOS_X.Y.Z.zip` and open the desired `.cape` file. Right-click the imported theme and choose **Apply**. For automatic activation at login, choose **Mousecape → Install Helper Tool**.

macOS 26 may require a [compatible Mousecape build](https://github.com/alexzielenski/Mousecape/issues/287). If two copies appear after an update, apply the new version before removing the old copy.

### Build

Run from the repository root with Python 3.11+ and Inkscape. Use `--inkscape` to specify the executable if needed (`inkscape.com` on Windows).

```sh
python -m pip install -r Source/requirements.txt
python -m Source.build --edition poise --output Builds
```

- **All editions** · Select one platform with `--platform Linux`, `--platform Windows` or `--platform macOS`. Use `--linux-sizes 24 30 32 36 42 48 64 96` to limit Xcursor sizes without changing SVGs or animation timing. Nominal sizes can range from 12 to 240.
- **Poise** · The command above builds three archives. Use `--poise-linux-sizes` to override Xcursor sizes for Poise alone.
- **Future** · Replace `--edition poise` with `--edition original` or `--edition legacy`. Omit `--edition` to build both Future editions (six archives).

The [palettes](Source/palettes.toml) share the same [SVG artwork](Source/Artwork/) within each edition. Legacy stores only the shapes that differ from Original. The [theme configuration](Source/theme.toml) defines sizes and role mappings for the [Linux](Source/Platforms/linux.py), [Windows](Source/Platforms/windows.py) and [macOS](Source/Platforms/macos.py) builders.

## Branches

| Branch | Purpose |
| --- | --- |
| `main` | Main development branch |
| `release` | Release builds and platform checks |

Each push to `release` [builds and checks all nine archives](.github/workflows/build.yml). Both products share the version and build number in [`Source/theme.toml`](Source/theme.toml).

After the checks pass, tag the verified commit with `Future/X.Y.Z` for Original and Legacy (six archives) or `Poise/X.Y.Z` for Poise (three archives). The version must match the manifest. The [draft workflow](.github/workflows/draft.yml) reuses the checked packages from that commit. Release notes, publication and the **Latest** designation require manual review.

## Credits

- **Poise** · Designed and developed by Constantine Travkin.\
  [NOTICE](Source/Artwork/Poise/NOTICE)
- **Future** · Original cursors by yeyushengfan258. Constantine Travkin maintains the fork and created the Windows and macOS ports.\
  [Upstream](Upstream/) preserves the original artwork at [`587c14d`](https://github.com/yeyushengfan258/Future-cursors/commit/587c14d2f5bd2dc34095a4efbb1a729eb72a1d36).\
  [NOTICE](NOTICE)
