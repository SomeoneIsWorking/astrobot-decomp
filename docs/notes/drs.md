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
1280x720 (renderer pass log, Aerial Garden). On the base PS5 path the render is upscaled in two steps:
TaaLite (`taalite_stage_draw`, temporal, render size to 2432x1368, inputs: motion vectors,
colour, history; constants: jitter now and before in UV, output and input size, a mode flag, the
frame counter, motion vectors on/off; jitter from `taa_jitter_current`), then a spatial step from
2432x1368 to 3840x2160 inside the final output pass. `g_pssr_output_size` (3840x2160) belongs to
the PS5 Pro upscaler stage (GfxRenderStagePSSR), which this build does not run.

Not every lookup is an array:

- `drs_size_for_level_a`, `_b` and `_c` (0x7406630, 0x74066c0, 0x739f290) switch on the level and
  return the sizes as instruction immediates. None of them has a caller: no direct call or jump,
  no rip-relative reference and no relocation reaches them, so every use was inlined and these
  out-of-line copies never run.
- `drs_width_ratio` (0x739df16) divides the render width of level `g_gfx_settings+0x3093b8` (from
  `drs_size_width_f32_2`) by the render width of level `+0x3093b4`, which it loads per level from
  shared float constants (`drs_width_load_l0`, `_l12`, `_l3`, `_l4`: 1920, 2432, 3328, 3840), and
  stores the ratio at `+0x7be8` of its output (1 when the byte at `+0x1d574` of its source is
  clear). Both levels are
  copied from the frame data (`+0x18e8`, `+0x18ec`) at 0xc618ee. Rewriting only the array makes
  the ratio the scale itself where it should be 1; the four loads must read scaled widths too.
- The tiled-lighting grid (0x7347324) reads `drs_tiles_x_u32` and `drs_tiles_y_u32`, render size
  / 16 rounded up per level, and stores them with 1 as a dispatch size at `[renderer+0x26a40]`.
  At a smaller render they must shrink with it, or the dispatch still covers the full-size
  image: tiles outside the render, and a grid that no longer equals render size / 16.

The applied level is also kept in `g_gfx_settings` at `+0x3093b4` (read at 0x739df16 and
0x2a70e2) and `+0x3093b8`.

The Windows AstroHybrid launcher's `fixed_1080p` option replaces the `add` in `drs_apply_level`
with `xor r14d,r14d; nop`, pinning the applied level at 0 (1920x1080 render).

## After TaaLite: post-processing at the TaaLite output size

A renderer pass trace of one frame (Aerial Garden, render size scaled to 1280x720, port renderer
`ASTROHYBRID_PASS_TRACE`) shows what runs between TaaLite and the screen. Shader hashes are the
port renderer's; the image addresses belong to that session.

- TaaLite (ps `2936e5eca99d75e7`) writes two 2432x1368 RGBA16F targets: the scene and its own
  history; the two history targets alternate between frames.
- cs `28fa3fb19df0370d` reads the scene with `image_load` (texel coordinates) and writes a 2432x1368
  RGBA16F storage image.
- ps `4dcbd39a14bd2e70` reads that image and a render-size R16G16 target and draws another
  2432x1368 RGBA16F image.
- Bloom: cs `0078153a1c1fb171` reads a render-size B10G11R11 target, a 1x1 RGBA32F image (exposure)
  and the 2432x1368 image and writes 1920x1080 B10G11R11; cs `d628f0b7b6613891` halves it six times
  (down to 30x16), cs `48bc4ef05ebce9d4` adds each level back up, the last step into the 2432x1368
  image in place.
- The final output pass (ps `2c3545445213721e`) reads that image with `image_sample_lz` at the
  interpolated screen UV (any input size works), plus 1x1 images by `image_load`, and draws the
  3840x2160 A2R10G10B10 picture; this is where the spatial step to the screen happens.

So the scene stays at 2432x1368 through three post passes after TaaLite, two of them sized by it
(texel loads, dispatch sizes, their own 2432x1368 targets). Only the final output pass would take a
larger image as it is.

## TaaLite's jitter

Each frame (0x73418fb..0x73419c6) the renderer sets the jitter phase count to 16 (32 with the PS5
Pro upscaler) and gives every camera view a jitter block: index = frame counter mod the count, the
previous index, Halton bases 2 and 3, scale 1.0 (bases and scale read from a running game,
Aerial Garden). `view_setup` copies the block into the view record (+0x368..+0x37f).

`taa_jitter_current` and `taa_jitter_previous` turn the block into an offset per axis,
h = Halton(index + 1) - 0.5 times the scale. With `cl` set (the PS5 Pro upscaler) it is a clip-space offset
over the given render size. With `cl` clear, the base PS5 path, it is h / 3840 and h / 2160 in UV
whatever size the caller passes: TaaLite (`taalite_jitter_current_call`, `_previous_call`, render
size) and the view projection (`view_jitter_call`) both take this form, and the projection's offset
follows from the same value (row vectors, w = -z: `m[8] = -2 jitter_uv.x`, `m[9] = +2 jitter_uv.y`,
read from TaaLite's constants and the frame's projection). So the jitter spans ±0.5 of a
3840x2160 pixel: ±0.17 render pixel at 1280x720 (the 16-phase sequence reaches h = ±0.44, so about
±0.15) and ±0.25 at 1920x1080. An upscaler that expects the jitter to cover the whole render pixel,
as FSR 3.1 does (its Halton sequence spans ±0.5 of a render pixel, with
`8 * (output width / render width)^2` phases), gets a fraction of that range from this game.
