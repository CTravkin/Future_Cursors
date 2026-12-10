# Future Legacy artwork

This directory supplies the eleven historical SVGs listed in the edition settings in [theme.toml](../../theme.toml). The other cursors come from [Future Original](../Future%20Original/).

| Base | Source |
| --- | --- |
| Amber | `src/svg` in upstream [`34a4a24`](https://github.com/yeyushengfan258/Future-cursors/tree/34a4a2447f3af4279cbf90ed9db36dcafea309d4/src/svg) |
| Cyan | `src/svg-cyan` in upstream [`e0e29b8`](https://github.com/yeyushengfan258/Future-cursors/tree/e0e29b82564dbefce72bd00dbc0d36ccc90c9afb/src/svg-cyan) |
| Dark (Graphite) | `src/svg-dark` in upstream [`e0e29b8`](https://github.com/yeyushengfan258/Future-cursors/tree/e0e29b82564dbefce72bd00dbc0d36ccc90c9afb/src/svg-dark) |
| Black | The same historical Graphite paths with the black body, white outline, and gray accent used by Future Dark. The shadow geometry is retained. |

The Amber, Cyan, and Graphite SVGs are stored as published. The two classic text cursors remain monochrome in every palette. The Black base uses the dark body and light outline of the other historical pointers.

Legacy hotspots for column and row resizing, moving, and the pencil are measured on their historical shapes. Shared and edition-specific anchors in `theme.toml` use coordinates in a 32 px frame and scale to each representation.
