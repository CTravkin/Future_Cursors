# Poise artwork

Poise starts with the Future Original shapes and accent colors, with the separate drop-shadow layers removed. Its base black is #181818 and its base white is #F8F7F4. The four artwork bases are Amber, Cyan, Graphite (`Dark/`), and Black. Theme accents, loading animations, and hotspots use [theme.toml](../../theme.toml).

The [pointer drafts](Drafts/) record the arrow geometry studies. The build uses the artwork in the four bases.

`[editions.poise].outline_width` in [theme.toml](../../theme.toml) sets the width on the 32 px canvas. Use `--edition poise --poise-outline-width 0.875` to build a comparison with a different width. The default is 1 px.

The main, centered and mirrored arrows share the same body and accent geometry. They carry the outline into the arrow variants with badges and all progress frames. The build enlarges their inner fills while retaining the outer shape. The same setting drives the help, shortcut, copy and menu badge rims, the copy plus and the menu bars. The inserted question mark, shortcut arrow and prohibition symbol retain their own geometry.

The source SVGs render as the 1 px reference in a vector editor. Authoring attributes on the matching elements identify the geometry that follows the setting. The prepared files contain ordinary SVG paths and explicit dimensions for the raster builders and KDE scalable cursors.

Source and licensing details are in [NOTICE](../../../NOTICE).
