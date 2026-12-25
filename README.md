# Poise Cursor

**English** · [Русский](README.ru.md)

Poise is a collection of **18 cursor themes** in nine accent colors. The goal is to give each platform a complete set of standard pointers, all drawn from scratch in a consistent style. Each theme includes **47 cursors on Linux, 17 on Windows and 41 on macOS**.

Raster sizes range from 16 to 128 px on Linux, 32 to 256 px on Windows and 32 to 320 px on macOS, depending on the cursor. The Linux package also includes scalable SVGs for KDE Plasma.

<details open>
<summary><strong>Poise</strong></summary>

[Full previews](Assets/Previews/Poise/) · [Thumbnails](Assets/Previews/Poise/Thumbnails/)

<img src="Assets/Previews/Poise/Loading.webp" width="40%" alt="Poise Amber Dark — working in background and wait cursors"><img src="Assets/Previews/Poise/Counting.webp" width="60%" alt="Poise Amber — counting up, down and both ways on macOS">

![Poise Amber cursor set and all nine light and dark pairs](Assets/Previews/Poise/Poise_Cursors.png)

</details>

Poise originally drew inspiration from [Future Cursors](https://github.com/yeyushengfan258/Future-cursors) by **yeyushengfan258**. The project also maintains Future Original and Future Legacy across all three platforms, preserving the original artist’s vision.

<details>
<summary><strong>Future Original</strong></summary>

[Full previews](Assets/Previews/Future%20Original/) · [Thumbnails](Assets/Previews/Future%20Original/Thumbnails/)

![Future Original — Dark Amber arrow with a loading indicator and light theme wait cursor](Assets/Previews/Future%20Original/Loading.webp)

![Future Original cursors with triangular direction markers and ten theme previews](Assets/Previews/Future%20Original/Future_Cursors.png)

</details>

<details>
<summary><strong>Future Legacy</strong></summary>

[Full previews](Assets/Previews/Future%20Legacy/) · [Thumbnails](Assets/Previews/Future%20Legacy/Thumbnails/)

![Future Legacy — Dark Amber arrow with a loading indicator and light theme wait cursor](Assets/Previews/Future%20Legacy/Loading.webp)

![Future Legacy cursors with classic arrows and ten theme previews](Assets/Previews/Future%20Legacy/Future_Cursors.png)

</details>

## Features

### Cursors per theme

| Group | Linux | Windows | macOS | Use |
| --- | ---: | ---: | ---: | --- |
| Selection and navigation | 6 | 6 | 4 | Arrows, links and help. Linux and macOS include a context menu pointer. Windows includes Alternate Select, Location Select and Person Select |
| Loading | 2 | 2 | 2 | Separate animations for waiting and working in the background |
| Text and cells | 3 | 1 | 3 | Horizontal text on all platforms, vertical text and cell selection on Linux and macOS |
| Precision selection and drawing | 4 | 2 | 1 | Crosshair on all platforms, pencil on Linux and Windows, pen and eyedropper on Linux. macOS also uses the crosshair for area screenshots |
| Moving and dragging | 5 | 1 | 5 | Linux and macOS add grab, copy and alias pointers alongside the move cursor |
| Unavailable actions | 3 | 1 | 1 | On Linux, a rejected drop shows a prohibition sign on the arrow or closed hand |
| Window resizing | 12 | 4 | 12 | Horizontal, vertical and both diagonal axes. Linux and macOS also cover individual edges and corners |
| Dividers | 2 | — | 6 | Adjust column width and row height. On macOS the arrows show which way the divider can move |
| Zoom | 2 | — | 2 | Zoom in and out |
| Scrolling | 5 | — | — | All-direction scrolling and four scrollbar arrows |
| System cursors | 3 | — | — | X11 and Wayland symbols, skull (`pirate`) |
| Window capture | — | — | 1 | **Poise only** · Camera for selecting a window |
| Removal | — | — | 1 | **Poise only** · Arrow with a cross badge when dragging an item away to remove it |
| Finger counting | — | — | 3 | **Poise only** · Animations for 0 → 5, 5 → 0 and 0 → 5 → 0 |
| **Total** | **47** | **17** | **41** | macOS has 41 cursors in Poise and 36 in Future. Windows counts all 17 scheme roles |

### Editions and colors

| Edition | Themes | Accents in light and dark themes | Cursor differences |
| --- | ---: | --- | --- |
| Poise | 18 | • **Crimson** (bright red)<br>• **Copper** (burnt orange)<br>• **Amber** (golden orange)<br>• **Peridot** (olive green)<br>• **Emerald** (sea green)<br>• **Viridian** (teal)<br>• **Azure** (blue)<br>• **Amethyst** (violet)<br>• **Slate** (cool gray) | On Windows, link, location and person each have a distinct pointer. Future uses one pointer for all three |
| Future Original | 10 | • **Amber** (golden yellow)<br>• **Cyan** (turquoise blue)<br>• **Graphite** (dark gray)<br>• **Scarlet** (orange-red)<br>• **Violet** (blue-violet) | Triangular direction markers with a dot |
| Future Legacy | 10 | Same as Future Original | 23 classic shapes, including stem arrows and I-beams |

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

Download the archive for your edition and platform from **Assets** on the [Poise Cursor 2.0.0](https://github.com/CTravkin/Poise_Cursor/releases/tag/Poise/2.0.0) or [Future Cursors 1.28.4](https://github.com/CTravkin/Poise_Cursor/releases/tag/Future/1.28.4) release page. Installation is the same for all editions.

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
