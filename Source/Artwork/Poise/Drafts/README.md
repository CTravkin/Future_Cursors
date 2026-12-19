# Poise pointer drafts

The Amber default-pointer drafts share a 32 × 32 canvas, a 1 px outline, and the original vertical edge, lower contour, and accent. Only the curves around the tip change. The comparison hotspot remains x = 6.125, y = 4.75.

| Draft | What changes |
| --- | --- |
| [01 Close](01-close.svg) | A slightly higher, tighter tip with its rounding near the original position |
| [02 Soft](02-soft.svg) | A smaller tip with a smooth transition into the vertical edge |
| [03 Compact](03-compact.svg) | Shorter curves around the tip put more of the outline on the diagonal |
| [04 Pointed](04-pointed.svg) | A tighter tip with a single circular arc tangent to both sides, with a radius of 0.46 px on the 32 px canvas |
| [04a Balanced](04a-balanced.svg) | A mirrored tip with gradual curvature transitions and a 0.68 px minimum centerline radius |
| [04b Silhouette](04b-silhouette.svg) | A tip raised by 0.38 px on the original apex axis, with convex curves and a 0.95 px radius on both sides at the apex |
| [04c Composition](04c-composition.svg) | The original tip curves scaled to 82% about the intersection of the extended left edge and the diagonal tangent |
| [05 Round](05-round.svg) | A small circular arc tangent to the vertical edge and the approach curve |

## Reviewing the pointer

1. Put the [unchanged Future Original arrow](../../Future%20Original/Amber/default.svg) first. Render it and each draft with the same hotspot, scale, and background.
2. Compare the full silhouettes at 32, 48, 64, 96, and 128 px. Render the SVG at a larger size to inspect the tip itself.
3. Compare the full silhouettes in one color and overlay the SVG contours at the same origin. Extend the left edge and the tangent where the diagonal joins the tip. Use their intersection to compare the direction toward the apex.
4. Check both visible edges of the outline. For a stroked tip, keep the centerline radius larger than half the stroke width and inspect how the curvature changes as both sides approach the tip.

## Centered pointer

[Centered pointer draft 01](center-ptr-01.svg) uses the [Future Original centered pointer](../../Future%20Original/Amber/center_ptr.svg). It mirrors the tightened tip curve around x = 15 on the 32 px canvas. The contour transitions into the original sides and retains the original lower contour, accent, and hotspot at (15, 7).

Drafts 02–04 keep the mirrored tip and reduce its radius from 1.58 px to 1.24 px. The straight sides open in 1.5° steps and blend into the same lower contour.

| Draft | Angle between sides | Height reduction from draft 01 at 32 px |
| --- | ---: | ---: |
| [02](center-ptr-02.svg) | 43.5° | 0.02 px |
| [03](center-ptr-03.svg) | 45° | 0.39 px |
| [04](center-ptr-04.svg) | 46.5° | 0.75 px |

[02a](center-ptr-02a.svg), [03a](center-ptr-03a.svg), and [04a](center-ptr-04a.svg) mirror the lower contour around x = 15 and center the accent on the same axis. They keep the crown, straight sides, and hotspot of their respective drafts.

[Flat-bottom accent study](center-ptr-02a-square.svg) uses the 02a pointer path. The square retains the diamond's center, outer bounds, stroke, and corner radius.

[Right-angle accent study](center-ptr-02a-right-angle.svg) uses a rotated square with a 90° lower corner. The center, outer bounds, and stroke match the rounded 02a accent, and the 02a pointer path is unchanged.

### Lower arc

These variants raise the middle of the 02a lower arc and move the rounded square up the same symmetry axis. The square keeps its 45° rotation, 90° corners, and original corner radius. All dimensions below are on the 32 px canvas.

| Draft | Arc lift | Accent center lift | Accent side increase |
| --- | ---: | ---: | ---: |
| [01](center-ptr-02a-arch-01.svg) | 0.25 px | 0.20 px | 0.12 px |
| [02](center-ptr-02a-arch-02.svg) | 0.45 px | 0.35 px | 0.22 px |
| [03](center-ptr-02a-arch-03.svg) | 0.65 px | 0.50 px | 0.32 px |

### Wider lower corners

These variants widen the 02a flanks around the original apex. They keep its height and radius and share the same 0.45 px arc lift, 0.35 px accent lift, and 0.22 px accent side increase as lower arc draft 02.

| Draft | Outward shift per lower corner at 32 px | Angle between straight sides |
| --- | ---: | ---: |
| [01](center-ptr-02a-spread-01.svg) | 0.15 px | 44.48° |
| [02](center-ptr-02a-spread-02.svg) | 0.30 px | 45.44° |
| [03](center-ptr-02a-spread-03.svg) | 0.45 px | 46.41° |

[03a](center-ptr-02a-spread-03a.svg) and [03b](center-ptr-02a-spread-03b.svg) reduce the arc lift in draft 03 from 0.45 px to 0.38 px and 0.32 px. Both keep the same flanks, outer corners, and accent and soften the inner joins into the lower arc.

### Default placement

#### Earlier 03b studies

[03b in the default position](default-rotated-03b.svg) rotates the centered 03b pointer by 23.2034° counterclockwise to make its left flank vertical. The transform maps the centered hotspot from (15, 7) to the default hotspot at (6.125, 4.75) without changing the source path or accent.

The grid studies shift the rotated artwork horizontally within the same frame and keep the configured default hotspot. The unshifted flank is at x = 4.83523. Alignment counts cover the 21 distinct default frame sizes across the configured platforms.

| Draft | Left flank centerline at 32 px | Outer edge on a pixel boundary |
| --- | ---: | ---: |
| [01](default-rotated-03b-grid-01.svg) | 4.50 px | 21/21 |
| [02](default-rotated-03b-grid-02.svg) | 4.75 px | 2/21 |
| [03](default-rotated-03b-grid-03.svg) | 5.50 px | 8/21 |

The 03b build shifted the default arrow left by 1 px and the mirrored arrow right by 1 px. Its default and progress hotspot was (5.125, 4.75).

### Pointer 6

The approved [upright pointer](../Amber/center_ptr.svg) is 19 px high and symmetric about x = 14. Its straight flanks meet at 45° before rounding. At the standard 0.875 px width, the three convex centerline radii are 1.625 px and the concave radius is 2.0625 px. The notch depth is 2.875 px. The common tangents join concentric inner and outer arcs. The [outline builder](../../../../poise_outline.py) offsets these arcs and flanks together.

The [default arrow](../Amber/default.svg) rotates the pointer by −22.5° and maps its apex center to (4.0625, 4.0625). The left flank is vertical at x = 2, with the same 2 px top margin. Use (4, 4) for the default arrow and all its variants with indicators, (28, 4) for its reflection and (14, 7) for the upright pointer. The SVG and raster layouts share these positions without additional shifts.

### Round badge placement

The five badges that accompany the default arrow share the `progress` spinner center at (23, 23) on the 32 px canvas. The 13 px discs leave 2.5 px to both canvas edges. The nearest wing is 3.344 px from the disc and 2.344 px from the fully expanded spinner envelope.

The help dot and plus share the 1.5 px weight of the help curve and shortcut shaft. The filled shortcut arrowhead measures 3.45 × 6.24 px, close to Future Original's 3.5 × 6 px. Its three rounded corners meet both adjacent straight edges tangentially. The return follows the sketch's 180° semicircle, tangent to the shaft at the top and ending with a 0.75 px round cap. Its outer and inner radii are 2.959 and 1.459 px around a shared center at (-1.222, 0.94) relative to the badge center.

The minimum clearances to the badge edge are about 1.76 px for help, 2.21 px for the menu, 2.4 px for copy and 1.87 px at the shortcut arrowhead.

The 6.25 px square menu has 1.25 px strokes and 1.25 px gaps. Its mark sits 0.1875 px below the geometric center to balance the raster weights of the three lines. The prohibition keeps the approved outer diameters, with a rising 45° diagonal equal in weight to its red ring.

The copy studies pair the x = 4.50 pointer with a 13 px circular badge. The plus comes from the original copy artwork. Both circles share the same center, and the badge stays on the pixel grid at 32 px. Margins are measured at half opacity, in left, top, right, bottom order.

| Draft | Badge center | Draft hotspot | Margins at 32 px | Gap between shapes |
| --- | --- | --- | --- | ---: |
| [01](copy-03b-badge-01.svg) | (21.5, 23.5) | (6.125, 4.75) | 4, 3, 4, 2 px | 2.41 px |
| [02](copy-03b-badge-02.svg) | (21.5, 22.5) | (6.125, 4.75) | 4, 3, 4, 3 px | 1.74 px |
| [03](copy-03b-badge-03.svg) | (21.5, 21.5) | (6.125, 5.75) | 4, 4, 4, 4 px | 0.25 px |

At 32 and 48 px, draft 03 joins the pointer and badge at half opacity. Draft 02 keeps the pointer and badge separate at all 21 checked sizes.

The earlier 03b family used the x = 4.50 pointer with badge layout 02.

### Circular accent

The main, centered, and mirrored arrows and the arrow in each badge and `progress` frame use an 8 px solid circle on the 32 px canvas. The circle is centered on the axis of the upright arrow level with the two wing centers. In the default position its center is approximately (9.32161, 16.75911).

## Placement of the remaining cursors

Use the 32 × 32 canvas for layout and measure raster margins at alpha 128.
Compare the same role and scale against Future Original, align the hotspots
when inspecting cursor swaps, and check the full canvas for placement.

- Align the central resize dots and scroll center to (16, 16). For the diagonal
  resize cursors, each head moves outward by 0.625 px on both axes to preserve
  a visible gap around the dot.
- Keep both text hotspots at (16, 16), midway between the two [text marks](#text-selection).
- Align the resize bar to the edge it controls. The corner cursors use
  x = 5 or 27 and y = 5 or 27, one pixel inside the outer corner.
- Balance the painted bounds of the hand and tool cursors. Use the fingertip,
  nib, or lens center as the hotspot. The closed hand and its prohibited
  variant use the same point in the palm.
- The `dnd-no-drop` and `no-drop` badges share the same center at (23, 23)
  and outer diameter of 13 px. The hand uses the full paths and placement
  of `dnd-move`. The opaque #F8F7F4 disc covers the hand below the ring
  and diagonal, matching the 22 px standalone prohibition symbol.

### Text selection

The F6 pair in [text](../Amber/text.svg) scales each 5 × 6 px mark by 1.25
to 6.25 × 7.5 px on the 32 px canvas. The marks span 4–11.5 and
20.5–28 px along the axis.
The 9 px opening and 24 px span share the hotspot at (16, 16).
[Vertical text](../Amber/vertical-text.svg) rotates the pair by −90°.

The straight flanks meet the rounded tip and circular back tangentially.
They retain the earlier 03b arrow’s 46.4068° included angle. In local coordinates the
tip radius on the stroke centerline is 1.24 px and the back radius is
2.0625 px. After scaling, the clipped accent is 5 px in diameter and reaches
2.84375 px inward from the inner edge of the back outline on the symmetry axis.

The outer stroke sits behind the face. The inner stroke uses 60% of the
outer stroke width and paints over the face and accent. Each contributes
half its width, so the 1.25× scale gives a net border of
1.25 × (0.875 + 0.525) / 2 = 0.875 px. The extra 0.21875 px of interior
comes entirely from the inside of the former border.

Raster exports preserve the native alpha of the outer silhouette and
sample the interior separately. They reflect one quadrant and rotate the
result for the other orientation. This keeps opposite edges identical down
to the antialiasing values. At 32 px, the 9 px geometric opening covers eight
fully transparent rows and two partially covered tip rows. Both hotspot
coordinates are half the canvas size.

### Pencil

The [pencil](../Amber/pencil.svg) measures 27.5 × 5 px along its local
axes. Its 45° sharpening angle meets a 0.85 px tip arc and two tangent
1.7 px shoulders. The lead ends 2.8 px from the apex. The body ends in
a semicircle of radius 2.5 px centered 25 px from the apex.

The 7 px accent circle uses a depth of 3.4 px from the inner end and a
transverse offset of +0.9 px. Rotate the center by −75° about the end
center in pencil coordinates. The inner fill clips the circle.

Rotate the pencil by −45° and center its painted bounds, accounting for
the different radii at the two ends. The apex is at (6.03564, 25.96436)
and the center of the tip arc is at (6.63669, 25.36331). The latter is
the scalable hotspot. At 32 px it falls in pixel (6, 25). The raster
hotspots lie on the same diagonal as the pencil axis at every size.
The same geometry at every size keeps the two pixels immediately left
of and below the 32 px hotspot at about 15% opacity.

### Drafting pen

The [drafting pen](../Amber/draft.svg) shares the pencil's 27.5 px length,
5 px handle, 45° tip, 0.85 px tip radius and hotspot. The 11.25 px span
across the shoulders is centered 12.75 px from the apex. Each side narrows
over 8.125 px before meeting the straight handle. The 1.25 px slit follows
the axis into a 3 px hole centered at (14, 18) on the canvas. This places
the center 11.263299 px from the apex, up from 11.25 px in the study.

The contour carries a fixed 0.875 px stroke. The inner group clips the
face, accent and adjustable stroke to that contour. The two half-strokes
set the visible border. A change in width leaves the silhouette, slit
and hole in place.

At the default 0.875 px width the accent passes through the inner shoulder
at (12.75, −4.75) in pen coordinates. Its circle touches the axis at
(22, 10) on the canvas. These two constraints give a radius of 12.540271 px
and a center at (13.132689, 1.132689). Changing the outline moves the
circle center along the normal through the same point of tangency.

The raster build averages 8 × 8 samples per pixel. At 32 px the four
central pixels of the hole carry the outline color. The click is in
pixel (6, 25), with about 15% coverage immediately left and below it.

### Color picker

The [pipette](../Amber/color-picker.svg) measures 25.5 px along the same
−45° axis as the pencil and drafting pen. All three tools use the same
contact point (6.636686, 25.363314) on the 32 px canvas. The 2.5 px nose
stays parallel up to x = 2.25 in pipette coordinates, then widens over
5 px to the 5 px glass body. The neck narrows to 3.5 px at x = 17.
Its outer concave radius is 1.25 px. The 8 px bulb closes the silhouette
with a 240° arc centered at (21.5, 0).

Keep the tip and hotspot registered to the other two tools. The midpoint
of the painted bounds is (15.454, 16.546). Centering those bounds would
move the tip by 0.546 px on each axis and change the click pixel at 32 px.
The shared placement keeps the scale centered on a pixel and the tip
stationary when switching tools.

The straight glass walls run from x = 7.25 to x = 13.862385. Their midpoint
places the scale at (13.5, 18.5) on the canvas. Its two round caps move
with the outline width to keep the full length at 8.2 px. Both strokes
measure 0.875 px by default.

The accent is a single circle of radius 7 with its center at x = 18.5.
It meets the inner wall at x = 13.75. The default center is
(18.5, 6.766741), leaving 0.569895 px to the nearest end of the scale.
The fixed outer stroke and clipped inner stroke follow the same contour
as in the drafting pen. Raster exports average 8 × 8 samples per pixel.

### Magnifiers

[Zoom in](../Amber/zoom-in.svg) and [zoom out](../Amber/zoom-out.svg) share
a 16 px lens centered on the (13.44670, 13.44670) hotspot. The 5 px handle extends
9.5 px past the lens at 45°. Its round end is centered 15 px from the
hotspot. The default 0.875 px outline leaves a 14.25 px inner lens and
a 3.25 px inner handle.

The 4.2 px radius accent circle reaches 3.5 px inward from the inside
of the rounded end before rotation. Rotate its center 45° clockwise
about the end center, keeping the clip aligned with the handle. At the
default outline width the circle center is 2.325 px directly below the
end center on the canvas. Changing the outline shifts the circle along
that radius to preserve the insertion depth.

The plus uses the [copy badge](../Amber/copy.svg) geometry. The minus
uses its horizontal stroke. Each arm extends 3.35 px from the center
and ends in a 0.75 px cap, giving an overall span of 8.2 px.

Each lens coordinate is 16 − (15 / √2 + 2.5 − 8) / 2. This centers the
complete silhouette while keeping both signs on the lens axis. The
raster hotspot is the pixel containing the center, (13, 13) at 32 px.
At 32 px only, the entire drawing moves 1/64 px along each axis to balance
the margins at alpha 128. The symmetry pass reflects the plain body across
the diagonal and leaves the minus sign horizontal. Only the clipped
accent region receives color from the asymmetric render.

### Closed hand finger heights

The [middle and ring finger study](closed-fist-middle.svg) raises the middle finger by 0.44 px and lowers the ring finger by 0.44 px, measured at the outer peaks on the 32 px canvas. The index and little finger peaks stay at their original heights. The [matching drag prohibition study](closed-fist-middle-no-drop.svg) uses the same adjustment and retains its cutout and badge.

The following earlier Amber studies explored raising the index finger. All studies use the current hand position, (16, 16) hotspot, and outline settings.

| Draft | Plain hand | Drag prohibition | Index rise | Ring drop |
| --- | --- | --- | --- | --- |
| Soft | [Closed hand](closed-fist-soft.svg) | [With prohibition](closed-fist-soft-no-drop.svg) | 0.82 px | 0.54 px |
| Higher index | [Closed hand](closed-fist-higher.svg) | [With prohibition](closed-fist-higher-no-drop.svg) | 1.06 px | 0.67 px |

The table uses the same 32 px measurements.

### Closed hand knuckle contours

These studies retain the adjusted finger heights, wrist, thumb, and hotspot. The three edited finger crowns use a 1.2 px inner radius on the 32 px canvas, close to the little finger's existing roundness. Each inner crown follows the center of its outer crown.

| Draft | Plain hand | Drag prohibition |
| --- | --- | --- |
| Even gaps | [Closed hand](closed-fist-knuckles-even.svg) | [With prohibition](closed-fist-knuckles-even-no-drop.svg) |
| Clearer gaps | [Closed hand](closed-fist-knuckles-clear.svg) | [With prohibition](closed-fist-knuckles-clear-no-drop.svg) |
| Smoother gaps | [Closed hand](closed-fist-knuckles-gentle.svg) | [With prohibition](closed-fist-knuckles-gentle-no-drop.svg) |

Compared with Even gaps, Clearer gaps adds about 0.21 px to the width and depth. Smoother gaps raises the outer valleys by 0.24–0.29 px and tapers the inner grooves. All three gaps remain distinguishable in raster checks at 21 sizes from 32 to 256 px.

### Rounded closed hand wrist

The [localized wrist study](closed-fist-local-wrist.svg) uses tangent circular arcs in the lower right corner, with radii of 2.57 px on the outer path and 1.66 px on the face. The little finger and upper side keep their original geometry. The thumb extends 0.28 px to the left on the 32 px canvas. The [drag prohibition study](closed-fist-local-wrist-no-drop.svg) uses the same outline and face, cut along the existing badge ring centerline.

The earlier [wrist study](closed-fist-rounded-wrist.svg) and its [drag prohibition version](closed-fist-rounded-wrist-no-drop.svg) used a longer curve and a 0.53 px thumb extension.

### Closed hand little finger and outer side

The [rounded side study](closed-fist-rounded-side.svg) brings the little finger about 0.6 px toward the ring finger, keeping the crown height. A continuous curved flank joins its narrower cap to the wrist. The face follows the flank as an inset, and the wrist retains its tangent join. The [drag prohibition version](closed-fist-rounded-side-no-drop.svg) shares the hand shape and its circular cutout.

The [tapered wrist study](closed-fist-tapered-wrist.svg) returns to the localized wrist silhouette. The little finger is 10% narrower horizontally, and its groove is shortened to the depth of the neighboring grooves. The right wrist arc keeps its radius and moves 0.53 px inward on the 32 px canvas. The [drag prohibition version](closed-fist-tapered-wrist-no-drop.svg) follows the same outline and face. All three gaps remain visible in 21 raster sizes from 32 to 256 px.

The [smaller cap study](closed-fist-small-cap.svg) rounds the little finger with a tighter radius and brings its tip toward the ring finger. The groove and cap height are preserved. The outer wrist radius increases from 2.57 to 3.48 px on the 32 px canvas. The [drag prohibition version](closed-fist-small-cap-no-drop.svg) uses the same hand geometry and cutout. All three gaps remain visible across the same 21 raster sizes.

The [reshaped little finger study](closed-fist-rounded-pinky.svg) restores the width from the tapered wrist study and rounds the left shoulder under a flatter crown. It keeps the crown height and groove, as well as the 3.48 px wrist radius from the smaller cap study. The [drag prohibition version](closed-fist-rounded-pinky-no-drop.svg) shares the same cap. All three gaps remain visible across the same 21 raster sizes.

The [rounder wrist study](closed-fist-rounder-wrist.svg) narrows the reshaped little finger by 0.5 px from the outer edge on the 32 px canvas. Its crown height and groove are preserved. The outer wrist radius grows from 3.48 to 4.28 px and stays tangent to the wrist baseline and the outer flank. The [drag prohibition version](closed-fist-rounder-wrist-no-drop.svg) uses the same hand geometry with its circular cutout. All three gaps remain visible across the same 21 raster sizes.

The [sketched wrist study](closed-fist-sketch-curve.svg) follows the drawn contour with a single smooth curve from the middle of the right edge to the wrist. The curve meets the existing baseline about 1.44 px farther left on the 32 px canvas. The little finger keeps the rounder wrist study's shape. The [drag prohibition version](closed-fist-sketch-curve-no-drop.svg) cuts the same hand contour around the unchanged badge.

The [restored palm study](closed-fist-original-palm.svg) uses the original wrist bend and moves it inward by 0.30 px from the right on the 32 px canvas. The retained curve joins the revised fingers smoothly and keeps the original wrist height. The [drag prohibition version](closed-fist-original-palm-no-drop.svg) uses the same contour and badge position.

The [original right contour study](closed-fist-original-flank.svg) translates the full right silhouette from the wrist to the approved little finger. Its outer curve moves inward by 0.87 px on the 32 px canvas, 0.57 px farther than the restored palm study at the wrist. The finger contours and wrist height are preserved. The [drag prohibition version](closed-fist-original-flank-no-drop.svg) uses the same right contour with the existing badge cutout.

The following studies move the lower part of that same curve farther left and bring the upper join toward the little finger. Each keeps the authored finger contours, wrist height, and tangents at the upper join. Distances refer to the 32 px canvas.

| Additional inset | Upper join y | Plain hand | Drag prohibition |
| --- | --- | --- | --- |
| 0.25 px | 18.83 px | [Study](closed-fist-shift-025.svg) | [With prohibition](closed-fist-shift-025-no-drop.svg) |
| 0.45 px | 18.43 px | [Study](closed-fist-shift-045.svg) | [With prohibition](closed-fist-shift-045-no-drop.svg) |
| 0.65 px | 18.03 px | [Study](closed-fist-shift-065.svg) | [With prohibition](closed-fist-shift-065-no-drop.svg) |

The revised studies use one convex side curve between the rounded wrist corner and the straight side below the little finger. At the upper join the tangent is vertical and the curvature reaches zero. The original outer contour reaches its vertical tangent at y = 15.22 px in Poise coordinates. All measurements refer to the 32 px canvas.

| Wrist inset | Vertical join y, from the top | Plain hand | Drag prohibition |
| --- | --- | --- | --- |
| 0.25 px | 14.97 px | [Study](closed-fist-vertical-025.svg) | [With prohibition](closed-fist-vertical-025-no-drop.svg) |
| 0.45 px | 14.77 px | [Study](closed-fist-vertical-045.svg) | [With prohibition](closed-fist-vertical-045-no-drop.svg) |
| 0.65 px | 14.57 px | [Study](closed-fist-vertical-065.svg) | [With prohibition](closed-fist-vertical-065-no-drop.svg) |
| 0.85 px | 14.37 px | [Study](closed-fist-vertical-085.svg) | [With prohibition](closed-fist-vertical-085-no-drop.svg) |
| 1.05 px | 14.17 px | [Study](closed-fist-vertical-105.svg) | [With prohibition](closed-fist-vertical-105-no-drop.svg) |
| 1.25 px | 13.97 px | [Study](closed-fist-vertical-125.svg) | [With prohibition](closed-fist-vertical-125-no-drop.svg) |

The earlier [1.25 px hand](closed-fist-vertical-125.svg) and [prohibition study](closed-fist-vertical-125-no-drop.svg) record the previous wrist and cutout. The [historical knuckle construction](closed_fist.py) uses four 1.54-unit circular crowns with concentric 0.84-unit faces in local coordinates. Run it to print the earlier paths.

### Hand placement

The pointing hand and open palm use [study 17](#hand-placement-study-17). The closed hand uses [22 A](#closed-hand-study-22-a). On a 32 px canvas, all three outer wrists run from (14, 24) to (20.5, 24). The plain hands use the [18 C accent](#hand-accent-study-18), a 14.5 px disc centered at (23, 23) clipped to the face. Location, Person and drag prohibition keep their 13 px indicators at the same center and omit the palm accent. The thumb, finger paths and wrist match the corresponding plain hand.

For a grab or drag, `openhand`, `dnd-move` and `dnd-no-drop` share the palm hotspot (16, 16). The pointing roles share (13, 6). Compare each group at a fixed screen hotspot and the two groups on the same canvas. In the full previews, center the entire 140 px canvas in each 194 × 162 px cell. Use the same (27, 11) origin for all six roles, including the badges.

### Earlier open and pointing hands

On the 32 px canvas, the four open fingers have circular caps with a face diameter of 2.3965 px. The middle cap is about 0.69 px higher than the ring cap. The little finger leans 9.5° from vertical, with its outer edge tangent to the palm. From the index finger toward the little finger, the three creases end at y = 13.65, 13.46 and 13.93 px after the standard outline adjustment. Each crease uses a 0.161-unit reverse arc in the hand's local coordinates and straight sides tangent to the adjacent caps.

The three folded fingers on the pointing hand use the same face diameter as its extended index. Their concentric outer caps have a source radius of 1.99707 px. From middle to ring to little finger, the caps descend by 0.8 px per step, with small reverse arcs between them. The little finger's center sits 2.343 px to the right of the ring finger's center.

On both hands the inner edge from the thumb to the wrist follows one cubic Bézier curve. The outer edge follows its normal offset and meets the existing wrist line tangentially.

### Hand silhouette studies

These studies use a 32 px canvas and a fixed 0.875 px outline. Studies 01–16 explore the silhouettes. [Study 17](#hand-placement-study-17) applies the shared wrist placement, hotspots and palm accents. Study 18 varies the accent diameter only.

- [Pointing hand 02](pointing-hand-02.svg) is 19 px tall with index edges at x = 12 and 16. The folded crowns descend by 0.9 px per step. Reverse arcs of radius 0.225 px join the inner caps directly. The horizontal center spacing is 2.425 px up to the ring finger and 2.31 px to the little finger. The little finger uses a 1.925 px outer radius and a 1.05 px inner radius. The right edge leans 8.5° from vertical.
- [Open hand 02](open-hand-02.svg) shares the pointing hand's thumb curves, lower palm, wrist and right edge. The upper thumb meets the tilted index earlier on the outer contour. Both thumb tip arcs are centered at (8.22, 15.77), with radii of 1.225 and 0.35 px.
- [Closed hand 02](closed-hand-02.svg) keeps the folded thumb and curved side. All three hands use the same cap radii, with 2 px outer and 1.125 px inner radii for the first three fingers. The wrist baseline is at y = 25 for comparison.

The third studies widen the first three finger faces from 2.25 to 2.4 px and the little finger from 2.1 to 2.25 px. Each outer cap shares its center with the inner cap.

- [Pointing hand 03](pointing-hand-03.svg) keeps the 19 px height and x = 14 index axis. The outer edges move to x = 11.925 and 16.075. The folded fingers retain the 0.9 px step and shallow grooves. Two cubic curves meet at the inner nail corner (7.25, 15.6). The outer corner uses a tangent 0.28 px arc.
- [Open hand 03](open-hand-03.svg) shares the nail, lower palm and wrist with the pointing hand. The fingers lean −4.5°, −1.5°, 1.5° and 4.5° from vertical. Each finger has parallel sides. The three crease centers share y = 14.12. The little finger curves into the 8.5° outer palm edge.
- [Closed hand 03](closed-hand-03.svg) keeps the curved wrist and aligns the two outer finger sides vertically. All three creases have vertical axes, a 3.4° taper on each side and 0.2125 px tip radii centered at y = 12.69.

The fourth studies keep the cap widths and shallow pointing-hand creases from 03.

- [Pointing hand 04](pointing-hand-04.svg) and [open hand 04](open-hand-04.svg) share a deeper thumb curve. The nail keeps its inner corner at (7.25, 15.6), its 99° included angle and its 0.28 px outer radius. Both hands use a continuous curve from the little finger to the wrist.
- The open hand keeps the index tip at y = 7.25 and its first web at y = 14.26. The inner sides of the fingers lean −7°, −2°, 2.5° and 8° from vertical. The outer sides curve into the palm.
- [Closed hand 04](closed-hand-04.svg) uses slightly divergent knuckles and staggered crease ends. The index and little finger flow into curved sides.

The open hand adapts the mean web-to-tip lengths in [Human Hand: Kinematics, Statics, and Dynamics, table 1](https://iris.polito.it/retrieve/handle/11583/2460637/55259/2011%20-%20Chen%20Chen%20-%20Human%20Hand%3D%20Kinematics%2C%20Statics%2C%20and%20Dynamics.pdf#page=3). Normalize each group's means to its index length, then average the two ratios equally. Apply the resulting 1.000, 1.134, 1.061 and 0.803 ratios to a 7.01 px vertical span. Measure to the outer tips from the adjacent web ends, averaging both ends for the middle and ring fingers. This is a drawing convention for the stylized hand.

All three 05 studies share a straight outer wrist base from (15, 25) to (21.5, 25). The lower right edge leans 11.46° from vertical. The inner base lengths vary with the outer corner radius.

- [Pointing hand 05](pointing-hand-05.svg) runs a straight tangent from the little finger to the wrist corner. The pointing and open hands restore the thumb fullness of 03 with a slight bend and the same 99° nail angle.
- [Open hand 05](open-hand-05.svg) keeps the index at 7.01 px and multiplies each length difference from the index in 04 by 1.6. The resulting middle, ring and little finger spans are 8.51, 7.69 and 4.80 px. The right edge curves into the wrist slope and ends in a 0.65 px outer radius.
- [Closed hand 05](closed-hand-05.svg) keeps the knuckles of 04. The side below the little finger stays nearly vertical before turning into a shorter slope with a 0.85 px outer radius.

Study 06 retains [pointing hand 05](pointing-hand-05.svg) as the reference. Both new hands follow its 11.46° straight tangent from the little finger towards the same 6.5 px wrist base. A 0.29 px outer radius softens the lower right corner on both.

- [Open hand 06](open-hand-06.svg) leans the fingers −4°, 0°, 4.5° and 10.5° from vertical along their inner sides. The middle and little fingers gain 0.24 and 0.32 px respectively, with the index and ring lengths unchanged. The outer thumb contour matches the pointing hand from the wrist to the web at (11.925, 15.233).
- [Closed hand 06](closed-hand-06.svg) shifts the knuckles to the right and aligns the middle finger vertically. The knuckle heights and crease depths stay as in 05. The thumb meets the shifted index while keeping the lower palm and wrist in place.

Study 07 keeps the pointing hand from 05. The [open hand 07](open-hand-07.svg) raises the index tip by 0.20 px along its existing direction. The other tip heights and the outer thumb contour stay fixed. All three gaps between the inner finger edges measure 0.406 px horizontally at y = 12.75. The web next to the little finger ends at y = 14.37, up from 14.56 in 06.

The four closed hands share a 6.5 px wrist base and a curved right edge. The leftmost point of the thumb moves 0.58 to 1.26 px right from 06. A, B and D use the open hand's finger directions of −4°, 0°, 4.5° and 10.5° on the straight sides of the creases. Measure each crease vertically from the lower of its two adjacent inner tips to its deepest point.

| Closed hand | Height (px) | Crease depths from index to little finger (px) | Profile |
| --- | ---: | --- | --- |
| [07 A](closed-hand-07a.svg) | 16.00 | 1.70, 2.02, 1.57 | Taller knuckles and a gradual turn into the wrist |
| [07 B](closed-hand-07b.svg) | 15.42 | 1.34, 1.52, 1.20 | Rounded knuckles and a softer wrist corner |
| [07 C](closed-hand-07c.svg) | 14.98 | 0.83, 0.99, 0.76 | Shallow scallops replace most straight crease sides |
| [07 D](closed-hand-07d.svg) | 15.78 | 1.45, 1.68, 1.27 | Stronger fall from the middle knuckle to the little finger |

Study 08 keeps [pointing hand 05](pointing-hand-05.svg) and [open hand 07](open-hand-07.svg) unchanged and explores four closed hands based on 07 B.

Each knuckle center in 08 lies on the corresponding finger axis of open hand 07. The axes run through the circular cap centers at −4°, 0°, 4.5° and 10.5° from vertical. At y = 14 they cross x = 13.919, 16.640, 19.351 and 21.972. The 6.5 px wrist base runs from (15, 25) to (21.5, 25) in all four studies.

| Closed hand | Height (px) | Profile |
| --- | ---: | --- |
| [08 A](closed-hand-08a.svg) | 15.42 | Preserves the knuckle heights and crease depths of 07 B on the shared axes |
| [08 B](closed-hand-08b.svg) | 15.66 | Higher middle knuckle, lower little knuckle and a tighter turn into the wrist |
| [08 C](closed-hand-08c.svg) | 15.25 | Lower crown, tucked thumb and a broader wrist curve |
| [08 D](closed-hand-08d.svg) | 15.65 | Thumb overlaps the index with a short inward crease |

Study 09 pairs [pointing hand 05](pointing-hand-05.svg) with [open hand 07 at 19 px](open-hand-07-19px.svg). The latter preserves the approved preview transform. Measure the paths after applying the group transform. Both silhouettes span y = 6 to 25 and retain the 0.875 px outline and 6.5 px wrist base.

Study 09 aligns the knuckles of 08 B with the resized palm. The axes now cross y = 14 at x = 13.930, 16.591, 19.244 and 21.818. All three versions retain the knuckle heights and finger crease depths of 08 B. They share one outer contour and differ only at the crease between the thumb and index. This crease starts at the outline width of 0.875 px.

- [09 A](closed-hand-09a.svg) tapers to a sharp point.
- [09 B](closed-hand-09b.svg) shortens the taper and rounds its tip to a radius of 0.135 px.
- [09 C](closed-hand-09c.svg) keeps the full outline width and ends in a semicircle of radius 0.4375 px.

The selected pair is [pointing hand 05](pointing-hand-05.svg) and [open hand 10](open-hand-10.svg). The open hand extends all three webs 0.60 px towards the wrist along the existing finger sides. Their ends lie at y = 15.163, 15.074 and 15.267 on the 32 px canvas. The 19 px silhouette, thumb and finger axes are unchanged.

The closed hands in study 10 keep the knuckle centers, right edge and wrist of 09 B. Each finger crease tapers to a 0.035 px radius at the previous depth. The upper thumb curve and the side of the index meet directly at a sharp point. The included angle is measured between the tangents there.

- [10 A](closed-hand-10a.svg) has a broad thumb curve and a 25° point.
- [10 B](closed-hand-10b.svg) turns closer to the index and ends at 24°.
- [10 C](closed-hand-10c.svg) has the tightest turn and a 20° point.

[Closed hand 11](closed-hand-11.svg) keeps the knuckle centers, right edge and wrist of 10 C. The finger joins use tangent arcs as in pointing hand 05. From index to little finger, the inner radii are 0.20, 0.20 and 0.15 px. All three outer radii are 0.145 px.

The outer thumb curve meets the straight index edge directly. The parallel inner edge runs from the index cap to the 20° crease tip at (12.918, 17.45). A straight segment connects the tip to the thumb curve.

Study 12 compares the three knuckle creases at 32 px. In 11 their ends lie at y = 12.205, 11.766 and 12.740. The new inner curves taper into small tangent arcs centered at x = 15.33, 18.27 and 20.56 to separate the knuckles on the pixel grid. All three studies retain the thumb and index junction of 11, the straight 6.5 px wrist base and the four finger axes of open hand 10.

| Closed hand | Height (px) | Crease ends, y (px) | Profile |
| --- | ---: | --- | --- |
| [12 A](closed-hand-12a.svg) | 15.66 | 14.36, 14.23, 14.57 | Keeps the entire outer contour of 11 |
| [12 B](closed-hand-12b.svg) | 14.56 | 15.163, 15.074, 15.267 | Adds 1.10 px to each knuckle center's y coordinate on its finger axis and matches the web heights of open hand 10 |
| [12 C](closed-hand-12c.svg) | 14.105 | 15.163, 15.074, 15.267 | Keeps the same web heights with a lower, flatter knuckle profile and wider crease tips |

In B and C the right curve starts at the lowered little finger and retains the wrist tangent. Compare the native raster and the enlarged pixels in both polarities, including the prohibition ring.

Study 13 returns to the circular knuckles of 11. The inner and outer crowns share centers again. Short curves join the inner arcs to rounded crease tips. Relative to the knuckles, the three creases extend 0.74, 0.96 and 0.60 px deeper than in 11, from index to little finger. The thumb junction, finger axes, height differences between knuckles and 6.5 px wrist base stay fixed.

- [13 A](closed-hand-13a.svg) retains the exact outer path of 11 and its 15.66 px height.
- [13 B](closed-hand-13b.svg) lowers each knuckle center by 0.25 px vertically along its finger axis. At 15.41 px tall it retains the same crease depths as 13 A. The curve below the little finger meets the original wrist corner.

Study 14 retains the four crown heights, three crease end heights, thumb junction and wrist of 13 B. Each inner crown consists of two concentric 90° arcs. Straight tangents between the crowns and crease tips follow the finger axes of open hand 10 at −4°, 0°, 4.5° and 10.5° from vertical. The outer crowns share the inner centers and add 0.875 px to each radius. The right side leaves the little finger tangent to its axis before curving into the wrist.

- [14 A](closed-hand-14a.svg) keeps the four inner radii of 13 B at 1.25, 1.25, 1.25 and 1.175 px.
- [14 B](closed-hand-14b.svg) retains the 1.25 px index radius to preserve the thumb junction. The middle, ring and little fingers use the scaled radii of open hand 10, approximately 1.164, 1.164 and 1.091 px. Their centers move along the same axes to keep the tops level with 13 B. This leaves more ink between the fingers at 32 px.

[Closed hand 15](closed-hand-15.svg) matches all four finger widths and axes of [open hand 10](open-hand-10.svg) after its scale transform. The inner diameters are 2.327425 px for the first three fingers and 2.181961 px for the little finger. Each semicircle uses two 90° arcs. The outer crowns are concentric with a 0.875 px outline.

The index narrows equally on both sides of its −4° axis. Its straight edge and the 20° thumb crease meet at (13.004828, 17.45). The four crown heights, 15.41 px overall height and 6.5 px wrist base remain as in 14 B.

The crease tips keep their heights from 14 B. Each reverse arc is tangent to both adjacent finger edges. From index to little finger, their radii are 0.199991, 0.209321 and 0.178003 px. The three outer joins retain the 0.145 px radius.

Study 16 varies the right edge of closed hand 15. The little finger keeps its center (21.955528, 13.255981), 10.5° axis and inner and outer radii of 1.090981 and 1.965981 px. The outer wrist base runs from (21.5, 25) to (15, 25) in all five profiles.

A through C leave the circle at its rightmost point with a vertical tangent. The visible inner arc spans 169.5°. D and E retain the full inner semicircle and the original outer tangent point at (23.888588, 13.614252).

| Closed hand | Right edge | Outer wrist corner radius (px) |
| --- | --- | ---: |
| [16 A](closed-hand-16a.svg) | A gradual curve that reaches 24° from vertical at the wrist corner | 1.12 |
| [16 B](closed-hand-16b.svg) | A 5.85 px vertical section followed by a circular arc of radius 10.526 px | 1.12 |
| [16 C](closed-hand-16c.svg) | One circular arc of radius 45.132 px leading into the corner | 1.12 |
| [16 D](closed-hand-16d.svg) | A straight continuation of the finger axis with a sharp inner wrist corner | 0.335 |
| [16 E](closed-hand-16e.svg) | A shallow S curve that reaches 14° from vertical at the wrist corner | 1.12 |

The selected silhouettes are [pointing hand 05](pointing-hand-05.svg), [open hand 10](open-hand-10.svg) and [closed hand 16 C](closed-hand-16c.svg). In 16 C the right edge follows one circle per contour. The concentric arcs share the center (−21.210379, 13.255981) and have radii of 45.131887 and 44.256887 px, keeping the outline 0.875 px wide. Both leave the little finger vertically and turn 13.968580° before meeting the wrist rounding tangentially.

For each study, use the same pointing silhouette for both Windows badges and the same closed silhouette for the prohibition ring. Keep the badge artwork and the existing ring clip separate from the hand paths.

### Hand placement study 17

The three hands move 1 px left and 1 px up from the selected silhouettes. Align the full outer wrist from (14, 24) to (20.5, 24) across all six roles. The wrist takes priority over matching the midpoint at y = 18. The section centers are x = 14.9804, 15.0718 and 15.4693 for the pointing, open and closed hands.

| Hand | Related roles | Hotspot at 32 px | Margins at alpha 128, left / top / right / bottom (px) |
| --- | --- | --- | --- |
| [Pointing](pointing-hand-17.svg) | [Location](pointing-hand-17-pin.svg), [Person](pointing-hand-17-person.svg) | (13, 6) | 5 / 5 / 10 / 8 |
| [Open](open-hand-17.svg) | Grab | (16, 16) | 6 / 5 / 9 / 8 |
| [Closed](closed-hand-17.svg) | [Prohibited drag](closed-hand-17-no-drop.svg) | (16, 16) | 8 / 9 / 9 / 8 |

Margins refer to the plain hands. The pointing hotspot lies on the index axis 1 px below the tip. The open hand uses canvas coordinates throughout. Split the semicircular caps into quarter arcs and keep the 0.875 px offset along the thumb curves. The closed hand retains the profile of 16 C.

The face masks expose the original 13 px accent disc centered at (23, 23). The visible areas are approximately 17.32, 18.49 and 23.12 square pixels respectively. The three badge roles omit the accent and use the same paths as their plain hands. Study 17 used a prohibition clip at radius 5.375 px. The [current closed hand](#closed-hand-study-22-a) uses an opaque badge.

### Hand accent study 18

The selected variant is **18 C**. These comparisons vary only the radius of the accent circle in the three plain hands from [study 17](#hand-placement-study-17). Keep the center at (23, 23). Each triple lists the pointing, open and closed hands in order. Areas measure the intersection of the disc and the face inside the outline on a 32 px canvas.

| Study | Diameter (px) | Visible area (px²) |
| --- | --- | --- |
| 17 | 13 | 17.32 / 18.49 / 23.12 |
| 18 A | 13.5 | 19.47 / 20.68 / 25.46 |
| 18 B | 14 | 21.74 / 22.98 / 27.91 |
| 18 C | 14.5 | 24.11 / 25.39 / 30.46 |
| 18 D | 15 | 26.60 / 27.91 / 33.11 |
| 18 E | 14.29 / 14.03 / 13 | 23.10 / 23.12 / 23.12 |
| 18 F | 14.05 / 14.90 / 13 | 21.97 / 27.40 / 23.12 |

E and F keep the original closed hand as the reference. E matches its visible area. F matches its share of the face, approximately 17.55%. Diameters are rounded to 0.01 px.

### Closed hand study 22 A

The [closed hand](closed-hand-22a.svg) and [prohibited drag](closed-hand-22a-no-drop.svg) share the 21 A silhouette and the rounded thumb crease of 22 A. On the 32 px canvas, the four circular knuckles have centers (12.017482, 12.048713), (15, 11.1), (18, 11.46) and (20.955528, 12.975981). The spacing leaves room for three sloping creases. All four crease tips, including the one at (11.111, 16.45) between the thumb and index finger, have a 0.045 px radius.

The right edge follows concentric arcs centered at (−16.532281, 12.975981), with radii of 39.453790 and 38.578790 px. They meet the little finger and the wrist rounding tangentially. The plain silhouette measures 15.451 × 14.939 px. At y = 18 its midpoint is x = 15.0691, compared with 15.0718 for the open palm. The shared wrist and (16, 16) grab hotspot stay fixed. At alpha 128 the left, top, right and bottom margins are 8, 9, 9 and 8 px. The visible area of the 18 C accent is about 30.71 px².

### Windows hand badges

Location Select and Person Select share the pointing hand's position and hotspot (13, 6). Both badges use the shared 13 px disc and keep approximately 2.1 px between the mark and the disc edge.

The Person Select head is 4.1 px wide with a 1.35 px gap below it. The torso has 0.625 px top corner radii and a 4.4 px lower arc concentric with the disc. Location Select keeps the Fluent Filled outer silhouette and enlarges the circular cutout from about 2.5 to 3 px. Dimensions refer to the 32 px canvas.

### Cell selection

The [cell cursor](../Amber/cell.svg) spans 13 × 13 px from 9 to 22 on both axes. Each 5 px arm ends in a 4 px circular arc with 1.25 px corner radii. A 0.3125 px fillet joins neighboring arms. The inner arcs share the outer arc centers. At the default 0.875 px inset their radii are 3.125, 0.375 and 1.1875 px respectively.

The accent circle has radius 5.5 px and center (21, 18.6736814595) at the default inset. Its leftmost point touches the vertical axis at x = 15.5. The circle meets the straight top edge of the right arm at the inside fillet (18.3125, 13.875). Changing the inset moves the circle vertically with this junction. The face clips both colors together.

Raster exports sample at eight times the target resolution on each axis. The center at (15.5, 15.5) gives Xcursor hotspot indices 15, 19, 23 and 31 on both axes for 32, 40, 48 and 64 px. KDE and Mousecape retain the fractional coordinates. Linux also exposes `plus` as an alias. Windows uses the separate `crosshair` artwork for Precision Select.

### Pirate

The [13B skull](../Amber/pirate.svg) spans 6 to 26 on both axes of the 32 px canvas. A semicircle of radius 10 centered on the (16, 16) hotspot meets two cheek arcs of radius 7. The jaw slopes 22.5° from vertical with 0.8125 px fillets at both ends of each side. Two half-ellipses centered at (14, 26) and (18, 26) with radii 0.8125 and 1.25 px separate the three teeth.

The eyes have radius 3 and centers (12, 15.5) and (20, 15.5). The 3 px wide nose repeats the jaw angle and fillet radius and ends in a flat base at y = 22. The eyes and nose use #F8F7F4 in every theme. The red silhouette has no outline.

Xcursor samples at eight times the output resolution on each axis and mirrors the left half after downsampling. Hotspots are 16, 20, 24 and 32 on both axes at 32, 40, 48 and 64 px. KDE uses the complete vector paths.

### Five-dot loading states

On the 32 px canvas, the `progress` spinner is centered at (23, 23) and shares its arrow and hotspot with `default`. The `wait` spinner is centered at its (16, 16) hotspot. The expanded overall diameters are 15 and 26 px. The dot diameters range from 4.2 to 5 px in `progress` and 7.3 to 8.7 px in `wait`.

Both use a 2.15 second uniform clockwise turn and two smooth contractions to 84% of their expanded footprint. Progress and wait each use five dots in the theme's single loader color. These settings are shared by all ten palettes.
