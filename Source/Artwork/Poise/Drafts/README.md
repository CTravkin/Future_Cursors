# Poise pointer drafts

The Amber drafts share a 32 × 32 canvas, a 1 px outline, and the original vertical edge, lower contour, and accent. Only the curves around the tip change. The comparison hotspot remains x = 6.125, y = 4.75.

| Draft | What changes |
| --- | --- |
| [01 Close](01-close.svg) | A slightly higher, tighter tip with its rounding near the original position |
| [02 Soft](02-soft.svg) | A smaller tip with a smooth transition into the vertical edge |
| [03 Compact](03-compact.svg) | Shorter curves around the tip put more of the outline on the diagonal |
| [04 Pointed](04-pointed.svg) | A tighter tip with a single circular arc tangent to both sides, with a radius of 0.46 px on the 32 px canvas |
| [04a Balanced](04a-balanced.svg) | A mirrored tip with gradual curvature transitions and a 0.68 px minimum centerline radius |
| [05 Round](05-round.svg) | A small circular arc tangent to the vertical edge and the approach curve |

## Reviewing the pointer

1. Put the [unchanged Future Original arrow](../../Future%20Original/Amber/default.svg) first. Render it and each draft with the same hotspot, scale, and background.
2. Compare the full silhouettes at 32, 48, 64, 96, and 128 px. Render the SVG at a larger size to inspect the tip itself.
3. Check both visible edges of the outline. For a stroked tip, keep the centerline radius larger than half the stroke width and inspect how the curvature changes as both sides approach the tip.
