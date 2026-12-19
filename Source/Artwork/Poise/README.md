# Poise artwork

Poise starts with the Future Original shapes and accent colors, with the separate drop-shadow layers removed. Its base black is #181818 and its base white is #F8F7F4. The four artwork bases are Amber, Cyan, Graphite (`Dark/`), and Black. Theme accents, loading animations, and hotspots use [theme.toml](../../theme.toml).

The [pointer drafts](Drafts/) record the arrow geometry studies. The build uses the artwork in the four bases.

`[editions.poise].outline_width` in [theme.toml](../../theme.toml) sets the width on the 32 px canvas. The default is 0.875 px. Use `--edition poise --poise-outline-width 1` to build the reference version. The supported range is 0.5–1 px. The lower bound keeps expanded fills inside the authored silhouette where the reference border varies slightly around a shape.

The main, centered and mirrored arrows share the same body outline and solid circular accent. The build offsets the straight edges and circular arcs of the face inside the fixed silhouette. The circular badges fill their entire 13 px diameter. The help and copy marks use a fixed 1.5 px stroke. The menu uses three round-ended 1.25 px strokes in a 6.25 px square, and the shortcut has a filled arrowhead that joins its return arc through a 1.5 px shaft.

The [approved pointer](Drafts/README.md#pointer-6) has a 45° tip and a 19 px upright height. The default and progress hotspots are (4, 4), the mirrored hotspot is (28, 4) and the upright hotspot is (14, 7). The SVG positions apply directly to all exports. Raster builds sample the pointer at eight times the target resolution on each axis and average the covered area. Every badge and progress frame reuses the same default pointer pixels at a given size.

The [cell cursor](Drafts/README.md#cell-selection) has four 5 px arms and a 13 px span. Its 5.5 px accent radius stays fixed while the circle follows the top edge of the right arm. The raster hotspot selects the pixel containing the center at (15.5, 15.5).

For layered artwork, the setting expands the inner painted shapes and leaves the outer paths in place. This covers the crosshair, all-scroll and move cursors, the side, corner, directional and other resize cursors, and the zoom cursors. Hands use the approved 0.875 px face on the 32 px canvas. A 0.25 px centered stroke insets the face for the 1 px reference. The default build removes this stroke. Thinner settings expand the face in its own color.

The [pencil](Drafts/README.md#pencil) shares the magnifier handle's width and round end. The outline setting offsets the straight sides and circular shoulders inside the silhouette. The lead stays 2.8 px long. The pencil and both magnifiers have centered painted bounds. Their raster hotspots select the pixels containing the centers of the rounded tip and lens respectively.

The [magnifiers](Drafts/README.md#magnifiers) share a 16 px lens and a straight handle. The circular accent is rotated 45° clockwise around the center of the rounded end. The outline setting changes the lens and handle together while preserving the accent angle and depth. Both signs retain the copy badge's 1.5 px stroke and round ends.

The [three hand shapes](Drafts/README.md#hand-placement) share the wrist from (14, 24) to (20.5, 24). The [22 A fist](Drafts/README.md#closed-hand-study-22-a), drag prohibition and open palm share the hotspot (16, 16). The pointing hand uses (13, 6), one pixel below the tip.

The plain pointing hand, open palm and fist have a theme-colored sector at the wrist. A 14.5 px circle shares the badge center at (23, 23). The inner hand path masks the fill and the circle together, so the outline stays intact and the arc has no stroke. Hands with a badge keep their solid fill.

Windows Location Select and Person Select reuse the pointing hand and its hotspot, with the 13 px badge centered at (23, 23). Location Select adapts the [Fluent Location 16 Filled icon](https://github.com/microsoft/fluentui-system-icons/blob/main/assets/Location/SVG/ic_fluent_location_16_filled.svg) by enlarging the cutout. The Windows package includes the [Microsoft MIT license](Fluent-MIT.txt).

The [drafting pen](Drafts/README.md#drafting-pen) shares the pencil's tip, length, rounded handle and hotspot. Its accent runs from the inner shoulder to the rounded end and touches the axis at (22, 10). The outline setting adjusts the inner stroke and the accent radius together. The 1.25 px slit and 3 px hole stay fixed. Linux and KDE use this artwork for `draft`. Windows Handwriting continues to use the pencil.

The [color picker](Drafts/README.md#color-picker) shares the drawing tools' contact point. Its scale follows the outline width and stays 8.2 px long. A single circle with a 7 px radius extends from the bulb into the glass. Linux exports the pipette as both Xcursor and KDE scalable artwork.

Both text pointers use two opposed [F6 marks](Drafts/README.md#text-selection) around the center hotspot. The 1.25× artwork scale preserves the enlarged silhouette while the inner edge compensates for scaling. At the default setting, the outline is 0.875 px and the opening is 9 px on the 32 px canvas. The horizontal pair is a quarter turn of the vertical pair.

The arrow and closed hand share the same 13 px prohibition badge centered at (23, 23). The ring and rising diagonal use a 2.25 px stroke in #D90813. A shared clip cuts both hand paths at the 5.375 px ring centerline. The standalone prohibition cursor scales the symbol to 22 px. In all three contexts the red ring forms the outer edge and both sectors are transparent.

The [pirate skull](Drafts/README.md#pirate) uses the same solid #D90813 as the prohibition symbols. All ten themes share its 20 px silhouette, off-white eyes and nose, and centered hotspot. Linux includes both Xcursor and KDE scalable versions. The Wayland and X cursors retain their authored shapes.

The source SVGs render as the 1 px reference in a vector editor. Authoring attributes on the matching elements identify the geometry that follows the setting. The prepared files contain ordinary SVG paths and explicit dimensions for the raster builders and KDE scalable cursors.

### Loading animations

The build generates both Poise spinners from the loader settings in [theme.toml](../../theme.toml). Five solid dots make one clockwise turn in 2.15 seconds, with two smooth contractions per turn. The progress spinner at (23, 23) uses the default arrow and hotspot. Its outer diameter ranges from 12.6 to 15 px, with 4.2 to 5 px dots. Wait remains centered on (16, 16), with an outer diameter of 21.84 to 26 px and 7.3 to 8.7 px dots.

Windows and Linux sample 129 phases per turn. Mousecape samples 24 evenly spaced phases, the maximum supported by Mousecape, with the same cycle duration. The closing phase wraps to the first frame.

The motion draws on [Abanoub Magdy's loader](https://uiverse.io/AbanoubMagdy1/evil-bullfrog-30).

Source and licensing details are in [NOTICE](../../../NOTICE).
