# Dynamic resolution

Five levels, a higher level a larger render. Two controllers exist; the first one picks the level.

## The controller of the world

An object at world+0x23c8 (world = the object `g_world` points to). `world_drs_update` (0xc63170)
copies the limits `g_gfx_settings+0x3093bc` (lowest) and `+0x3093c0` (highest) into it, resets it
when a limit or the dirty byte `+0x3093c4` changed, and calls `drs_controller_update` (0x6ff8d70)
with the frame's GPU time.

| field | meaning | start value |
|---|---|---|
| +0x08 | `f64[]`: learned ratio of the times of two neighbouring levels | |
| +0x20, +0x24 | highest and lowest level | 4, 0 |
| +0x28 | the level (world+0x23f0) | 4 |
| +0x2c, +0x30 | level of the last update, frames since the last change | 4, 0 |
| +0x38, +0x40 | smoothed time (weight +0x80 of the old one), the one before | |
| +0x48 | target, 1/60 s | |
| +0x58, +0x60 | one level down above target times this, one up below target times this | 1.0, 0.5 |
| +0x68, +0x70 | the factor for "the next level up would still fit" (+0x70 at the lowest level) | 0.9, 0.99 |
| +0x88 | frames after a change that decide nothing | 4 |

It moves one level at a time and only while the level is above the lowest or below the highest, so
it never leaves the limits. A reset (`drs_controller_reset`, 0x6ff8b00) starts it at level 0. The game sets the highest level to 2 or 4 (0x6e67fb1, 0x6e697a7,
0x6e71c2c).

`world_frame_begin` (0xc627d0) takes the level once per frame: the fixed level
(`g_gfx_settings+0x3093b0`) when the switch `+0x308ad5` is on, else the controller's. It keeps it at
world+0x18e8 (the one before at +0x18ec) and gives it to the frame at world+0x260, with "level
changed" at +0x264. `world_stages_select` (0xc61530) then points `g_gfx_settings` at the render
stages of that level and writes `+0x3093b4`, `+0x3093b8` (this frame's level and the last one's).
`world_stages_build` (0xc60140) builds the stages: for each of the five levels a main stage
(world+0x1600, a render path) and four more objects (world+0x1628, +0x1650, +0x1678, +0x16a0),
arrays of five pointers each. `main_stage_init` (0x7383740) takes level 5 as a mark: it then builds
all five render paths one after the other (`main_stage_all_levels_test`).

The render targets lie in four blocks of memory that every level fills from the start, so the levels
share them. 0x736c0d3 sizes them (the second value with the PS5 Pro upscaler; the third block has
204 MiB with the byte `+0x308b09`). How far each level fills them, in MiB, from the game's own loop
run in the port's `render_stages_test`:

| block, at `g_gfx_settings` | size | 0 | 1 | 2 | 3 | 4 |
|---|---|---|---|---|---|---|
| +0x323888 | 466, 516 | 120.7 | 134.7 | 172.3 | 205.1 | 227.8 |
| +0x323828 | 376, 348 | 108.0 | 161.8 | 161.8 | 285.4 | 367.8 |
| +0x323848 | 180 | 72.2 | 72.2 | 72.2 | 97.5 | 127.5 |
| +0x3238a8 | 16 | 4.2 | 6.7 | 6.7 | 11.9 | 15.8 |

Outside the blocks a level's five stages have 20 to 23 MiB of textures and buffers of their own.

The settings hold the stages in use at +0x3237d8 (main), +0x3237c8 and +0x323810 (geometry),
+0x323818 and +0x3237f8; a main stage has its render path at +0x80, and that its width at +0x148,
height at +0x14c, reduced post flag at +0x150 and level at +0x154.

## The VariableResolution controller

`drs_update` (0x73e59b0) belongs to the game variables `VariableResolution` {`Enable`, on by
default; `AsProduct`}. It keeps a step at `[this+0x28]` and a base at `[this+8]`, and applies
`[this+0xC] = clamp(base + step, 0, 4)`.

- Under budget for 31 frames in a row (counter `[this+0x24]`), the step goes up, up to
  `[this+0x30]`. Over budget, the step goes down, but not below what `drs_min_step` (0x73e5ae0)
  returns.
- `drs_apply_level` (0x73e5ab1) is the `add r14d,[rbx+8]; mov [rbx+0xC],r14d` that stores the
  applied level.
- `drs_levels` (0x8e500a0) holds each level's name, pixel budget and two frame budgets
  (16.67 ms); the controller only uses the ratio of the next level's pixels to this one's
  (`0.85 * ratio` against the frame time).
- Its result reaches the picture only through `drs_scene_level` (0x73e5c10), called at 0x733d1c4
  when the frame's byte +0x235 (renderer+0x1d575) is set: a new level becomes the base and is
  returned as it is, the same level again returns `[this+0xC]`. What sets that byte is not found.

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

## Post size per DRS level

The renderer builds one render path per DRS level (`render_path_init`, five calls at 0x73837c9 ..
0x738394d, level in `ecx`). Each keeps its render size from `drs_size_*_u32_2` and a reduced post
flag, set for levels 0 and 1 (`post_reduced_store`, `level < 2`). With the flag, the scene after
TaaLite and the post passes are 2432x1368 (`post_size_select_a`, `_b`, `post_height_user`); without
it, levels 2..4, they are 3840x2160, and so with the PS5 Pro upscaler flag. TaaLite's output and the
post passes read these sizes; no float 2432.0 or 1368.0 outside the DRS render size arrays, so the
post chain has no other copy of the size. Levels 1 and 2 render at the same 2432x1368 and differ
only in the post size.

With the flag store replaced by a store of 0 (port `post_size.py`), a pass trace of level 0 (Aerial
Garden, 1920x1080 render) shows the whole chain at 3840x2160: TaaLite reads the 1920x1080 colour and
motion vectors and writes 3840x2160 scene and history targets, cs `28fa3fb19df0370d`, ps
`4dcbd39a14bd2e70` and the bloom's last step write 3840x2160, the bloom's first step still writes
1920x1080 from the render-size target, and the final output pass samples the 3840x2160 image 1:1.

A main stage with the 4K post path for level 0, made as the loop of `world_stages_build` makes one
(`main_stage_create` with `g_gfx_allocator`, then `main_stage_init` with the level's two geometry
stages and world+0x16d0) with the flag cleared, has 167 textures, ten of them other than level 0's
own. It fills +0x323888 to 158.3 MiB, +0x323848 to 31.9 and +0x3238a8 to 4.2, and has 15.4 MiB of
its own. Level 2's main stage lies on textures of the level's other stages in six places, this one
in five of them.

`world_frame_level_taken` (0xc62812) has the frame's level in `ecx` and the changed flag in `dl`,
stored just before at world+0x260 and +0x264. A frame whose post size changes at the same level
(1 to 2, or one of the stages above) needs the flag raised there: the game compares levels only.

## TaaLite's jitter

Each frame (0x73418fb..0x73419c6) the renderer sets the jitter phase count to 16 (32 with the PS5
Pro upscaler) and gives every camera view a jitter block: index = frame counter mod the count, the
previous index, Halton bases 2 and 3, scale 1.0 (bases and scale read from a running game,
Aerial Garden). `view_setup` copies the block into the view record (+0x368..+0x37f).

`taa_jitter_current` and `taa_jitter_previous` turn the block into an NDC offset per axis from
h = Halton(index + 1) - 0.5 times the scale. With `cl` set (the PS5 Pro upscaler) it is -2h and +2h
over the given render size: h render pixels. With `cl` clear, the base PS5 path, it is h / 3840 and
h / 2160 whatever size the caller passes. TaaLite (`taalite_jitter_current_call`, `_previous_call`,
render size) stores the result times (-0.5, +0.5) as its UV jitter constants, and the view
projection (`view_jitter_call`) adds it to the projection, with half of it, y negated, kept beside
(0x734930a); the projection's offset agrees with the constants (row vectors, w = -z:
`m[8] = -2 jitter_uv.x`, `m[9] = +2 jitter_uv.y`, read from TaaLite's constants and the frame's
projection). So the image moves by ±0.25 of a 3840x2160 pixel: the 16-phase sequence (h up to
±0.44) gives about ±0.07 render pixel at 1280x720 (FSR's view of TaaLite's constants in a run peaks
at 0.073) and ±0.11 at 1920x1080. An upscaler that expects the jitter to cover the whole render
pixel, as FSR 3.1 does (its Halton sequence spans ±0.5 of a render pixel, with
`8 * (output width / render width)^2` phases), gets a fraction of that range from this game.

TaaLite reprojects its history at the jittered UV minus the motion vector minus the previous
jitter (`uv + jitter_now - mv - jitter_before`), so the game's motion vectors carry the jitter
change (`jitter_now - jitter_before`) on top of the motion: jittered motion vectors, in UV, current
minus previous.
