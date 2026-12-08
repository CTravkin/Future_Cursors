# Poise artwork

Poise starts with the Future Original shapes and accent colors, with the separate drop-shadow layers removed. Its base black is #181818 and its base white is #F8F7F4. The four artwork bases are Amber, Cyan, Graphite (`Dark/`), and Black. Theme accents, loading animations, and hotspots use [theme.toml](../../theme.toml).

The [pointer drafts](Drafts/) record the arrow geometry studies. The build uses the artwork in the four bases.

`[editions.poise].outline_width` in [theme.toml](../../theme.toml) sets the width on the 32 px canvas. The default is 0.875 px. Use `--edition poise --poise-outline-width 1` to build the reference version. The supported range is 0.5–1 px. The lower bound keeps expanded fills inside the authored silhouette where the reference border varies slightly around a shape.

The main, centered and mirrored arrows share the same body and accent geometry. They carry the outline into the arrow variants with badges and all progress frames. The build enlarges their inner fills while retaining the outer shape. The same setting drives the help, shortcut, copy and menu badge rims, the copy plus and the menu bars. The inserted question mark, shortcut arrow and prohibition symbol retain their own geometry.

The arrow placement in `theme.toml` shifts each arrow and its hotspot 1 px horizontally on the 32 px canvas. The mirrored arrow shifts in the opposite direction. At each raster size the arrow follows the displacement of the rounded hotspot. The prepared scalable SVG retains the authored displacement and fractional hotspot. Badges and the progress spinner keep their positions on the canvas.

For layered artwork, the setting expands the inner painted shapes and leaves the outer paths in place. This covers the crosshair, cell, all-scroll and move cursors, the side, corner, directional and other resize cursors, and the zoom cursors. The zoom plus and minus follow the outline width. Hands keep their own weight relative to the setting and read it in their local SVG coordinates before scaling. The pencil and color picker expand only the exterior subpath of the inner fill, preserving their cutouts.

The drafting pen expands its face along a separate perimeter path, clear of the split nib and its interior recess. Each text-cursor stem has three equal bands that follow the setting. The endcaps determine the overall dimensions and stay fixed when the stem narrows.

The standalone prohibition, pirate, Wayland and X cursor artwork and the wait spinner keep their authored shapes.

The source SVGs render as the 1 px reference in a vector editor. Authoring attributes on the matching elements identify the geometry that follows the setting. The prepared files contain ordinary SVG paths and explicit dimensions for the raster builders and KDE scalable cursors.

Source and licensing details are in [NOTICE](../../../NOTICE).
