# Dynamic resolution

The DRS controller keeps a step at `[this+0x28]` and a base at `[this+8]`, and applies
`[this+0xC] = clamp(base + step, 0, 4)`: five levels, a higher level a larger render.

- `drs_update` (0x73e59b0) runs per frame. Under budget for 31 frames in a row (counter
  `[this+0x24]`), the step goes up, up to `[this+0x30]`. Over budget, the step goes down, but not
  below what `drs_min_step` (0x73e5ae0) returns.
- `drs_apply_level` (0x73e5ab1) is the `add r14d,[rbx+8]; mov [rbx+0xC],r14d` that stores the
  applied level.
- `drs_levels` (0x8e500a0) holds each level's name, pixel budget and two frame budgets
  (16.67 ms); the controller only uses the ratio of the next level's pixels to this one's
  (`0.85 * ratio` against the frame time).

## Level to render size

| level | 0 | 1 | 2 | 3 | 4 |
|---|---|---|---|---|---|
| render size | 1920x1080 | 2432x1368 | 2432x1368 | 3328x1872 | 3840x2160 |

The lookup is an inlined `size_for_level(level)` that asserts `level < 5`, so each caller has its
own constant copy: u32 width and height arrays, a u16 pair and three f32 width arrays
(`drs_size_*` in `symbols/eboot.csv`, eleven arrays, seven sites). Rewriting every copy changes
the render targets the game allocates: with all of them scaled to 2/3 the G-buffer passes run at
1280x720 (renderer pass log, Aerial Garden). The upscale output stays 3840x2160
(`g_upscale_output_size`).

Not every lookup is an array. `drs_size_for_level_a`, `_b` and `_c` (0x7406630, 0x74066c0,
0x739f290) switch on the level and return the sizes as instruction immediates, the code at 0x739df16
loads a float width per level from shared constants, and the code at 0x7347324 reads the tile grid
per level (`drs_tiles_x_u32`, `drs_tiles_y_u32`: render size / 16). Rewriting the arrays leaves all
of these at the full sizes; which systems use them is not yet read. The applied level is also kept
in `g_gfx_settings` at `+0x3093b4` (read at 0x739df16) and `+0x3093b8`.

The Windows AstroHybrid launcher's `fixed_1080p` option replaces the `add` in `drs_apply_level`
with `xor r14d,r14d; nop`, pinning the applied level at 0 (1920x1080 render).
