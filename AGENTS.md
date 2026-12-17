# Future Cursors

## Project

### Purpose

Maintain the direct GitHub fork of yeyushengfan258's Future Cursors for Linux,
Windows, and macOS. Future Original uses the final upstream shapes. Future
Legacy restores nine early shapes with the same theme families. Poise is the
shadowless derivative developed on `feature/poise`; include it in a release
only when Constantine selects it for publication.

### Constraints

- Preserve the exact `Upstream/` tree from
  `587c14d2f5bd2dc34095a4efbb1a729eb72a1d36`. Edit the SVGs in `Source/Artwork/`
  and preserve the upstream and fork attribution in [NOTICE](NOTICE) and the
  package credits.
- Preserve authored accents unless a palette change is approved. Legacy has
  one accent across the segments and frames of each loading animation.
  Preserve the six lightness steps in Original loaders.

## Files

### Navigation

| Location | Purpose |
| --- | --- |
| [Source](Source/) | Editable artwork, role mappings, timing, sizes, hotspots, and version |
| [Assets/Previews](Assets/Previews/) | Full theme previews, edition collages, and per-edition `Thumbnails/` |
| [Linux](Linux/), [Windows](Windows/), [macOS](macOS/) | Platform adapters and verification |
| [Tests](Tests/) | Shared builder and artwork regression tests |

### Storage

Track source, tests, public previews, and shipped documentation here. Under
CJA PC, keep local packages in `Output/Future_Cursors/<version>/` and Poise
comparison renders in `Output/Future_Cursors/Poise/`. Keep QA and engineering
review evidence in the parent workspace's `QA/` and `Review/`.

### Git

`main` is the development branch and `release` carries publication candidates.
Keep Poise artwork studies on `feature/poise` until integration is approved.
Integrate short-lived branches through pull requests. Publish only with
explicit authorization.

## Context

### Sources

| Topic | Source | Purpose |
| --- | --- | --- |
| Build and palette | [theme.toml](Source/theme.toml), [build.py](build.py), [loader_colors.py](loader_colors.py) | Authoritative configuration and shared SVG preparation |
| Published behavior | [README.md](README.md), [README.ru.md](README.ru.md) | Supported platforms, package layout, installation, and build usage |
| CI and publication | [build.yml](.github/workflows/build.yml) | Tag checks, platform checks, and draft release assets |

### Documentation

Keep the English and Russian READMEs aligned. Describe the format, layout,
and prerequisites in the platform specification and installation steps when
either changes. Use version-neutral instructions for installing from Releases.
For authorized upstream issue replies, use authenticated `gh`, lead with the
request in that thread, credit the author, and link to the relevant release.

## Work

### Project rules

- Work on the SVG paths. Begin every visual comparison with the corresponding
  Future Original cursor. Keep scale, hotspot, and background consistent.
  Show the complete silhouette at 32, 48, 64, 96, and 128 px, with a larger
  view or contour overlay for geometry that is hard to judge.
- Include the supplied hand reference, the previous draft and the new draft
  in each Poise hand comparison. Label the reference separately from the studies.
- For Poise arrow geometry, start with the existing centered pointer and
  construct matching sides around its symmetry axis. Check both visible
  edges, apex curvature, joins, and rounding at the SVG and raster levels.
  Measure the angle between the straight sides of a rounded corner. Retain
  the agreed radius when changing the angle and keep the accent corner facing
  outward. Keep the approved proportions and the vertical left flank after
  rotating the default arrow.
- Treat the canvas, hotspot, and nearby badges together. Check the real
  clicking tip, pixel alignment, gaps, silhouette, and visible margins at
  supported sizes. Check badge separation at 32 and 48 px before applying a
  shared layout across pointer roles and artwork bases. Poise records its
  accepted geometry and measurements in its artwork `Drafts/README.md`.
- Use prepared SVGs as the source for public previews. For a change that
  affects visible artwork, check the full image and thumbnail of each affected
  theme and the README collage for its edition. Compare with the corresponding
  packaged cursor, including both `wait` and `progress` when changing loaders.

### Development

- Use Python 3.11 or later, the pinned [requirements](requirements.txt), and
  Inkscape. On Windows use `inkscape.com`. Use the same `INKSCAPE` executable
  for build and integration tests. Reuse the local installation under
  `Local/.tools/Future_Cursors/` in CJA PC when available.
- Run `python build.py --output Builds` from the repository root, or set
  `--output` to the versioned workspace directory. Narrow builds can select
  `--edition` and `--platform`. Package one archive per edition and platform
  with all ten color themes inside. The Original and Legacy release scope
  produces six archives.
- Use the shared prepared SVGs for raster exports and KDE scalable cursors.
  A Linux theme contains `index.theme`, Xcursor `cursors/`, and KDE
  `cursors_scalable/` with per-role SVGs and `metadata.json`. Keep relative
  aliases in both directories and verify them in the tarball, including when
  staging on Windows. The entire theme is installed together. Plasma 6.2 or
  newer on Wayland can use the scalable format with Xcursor available in the
  same package.
- Keep Windows installation per user and preserve the scheme names and
  identifiers. The plain Original theme installs as `Future`, and Legacy
  names use the `Future Legacy` prefix. Keep Windows role order and HiDPI
  sizes, and Mousecape IDs and density representations. Original and Legacy
  retain their 23 ordered frames and timing. Poise samples its own 2.15 s
  loader cycle at 129 frames on Windows and Linux and 24 on Mousecape.

### Checks

Run the relevant suites from the repository root.

| Check | Command or evidence |
| --- | --- |
| Shared configuration and build contracts | `python -m unittest discover -s Tests -v` |
| Linux archive, metadata, native sizes, and aliases | `python -m unittest Linux.test_build -v` and inspect the built tarball |
| Windows packages and actual cursor loading | `python -m unittest Windows.test_windows -v` and `python -m Windows.check_package` on each extracted edition on Windows |
| Mousecape packaging | `python -m unittest discover -s macOS -v` and `plutil -lint` on shipped capes on macOS |

Compare `HEAD:Upstream` with `587c14d2f5bd2dc34095a4efbb1a729eb72a1d36^{tree}`.
Report platform evidence at its actual level. An Xvfb/X11 load checks Xcursor;
KDE Wayland scalable rendering requires a KDE session. A plist lint checks
the Mousecape file format; applying a cape requires Mousecape.

### Versioning

- All editions and platforms share `X.Y.Z (build N)` from `[release]` in
  `Source/theme.toml`. Read the manifest and existing tags before assigning
  numbers.
- Constantine assigns `X`. Increase `Y` for a meaningful capability and
  `Z` for fixes, polish, debugging, or maintenance. Reset `Y` and `Z` when
  `X` increases, and reset `Z` when `Y` increases.
- For a new versioned source revision, increase `N` by one and advance the
  appropriate version part before committing or packaging it. Keep `N`
  increasing across major and minor versions. Within the same `X.Y`, each
  new `N` advances `Z`.
- Keep the version and build for unchanged verification rebuilds,
  documentation and preview-only corrections, and SVG studies without a
  package build. Use draft IDs and Git to track those studies.
- Start version-changing commits with `X.Y.Z (N)`. Use tag `X.Y.Z` and
  release title `Future Cursors X.Y.Z (build N)`. Verify the archive names
  and shipped `Credits.txt` against the manifest. Preserve published tags
  and their original archives.

### Delivery

1. Prepare the versioned candidate on `main` and reconcile the packages,
   previews, and both READMEs. Verify the complete package set and release
   workflow. Resolve findings and recheck affected areas on the final candidate.
2. Open a PR from `main` into `release` and merge it on GitHub. Verify the
   merge commit's GitHub signature and confirm that its tree matches the
   checked candidate. Tag that commit with the manifest version.
3. Check GitHub Actions for the exact tag. The workflow builds packages,
   checks Xcursor on X11, Windows loading, and macOS plist syntax, then
   attaches the CI archives to a draft. If a hosted runner stays queued,
   rerun the affected job or run the equivalent native check on another
   runner against the same artifact. Preserve the tag and artifact identity.
4. With publication authorized, verify the draft title, tag, edition and
   platform inventory, and uploads. Publish with concise English release
   notes. Check the public release and the Verified commit on its page,
   then return to the active development branch.
