# The start of a renderer's frame

Static (2026-12-31). `renderer_begin_frame` 0x733cfa0 (result, renderer, frame, graphics, flags, slot), 0xb610 bytes, 8,326 instructions, most of them inlined copies and matrix arithmetic. Read to its
end; most of the functions it calls are not. Offsets, sizes and calls are read from the code; what a block is for
(wind, lighting, fog, sea, super resolution, colour grading) is a guess from its shape.

Under the frame's mutex (`+0xc98`), in this order. R is the renderer, F the frame.

| from | what |
|---|---|
| 0x733cfa0 | `R+0x8` = F. The scene's parameters `F+0x120` to `F+0xbf0` go to `R+0x1d340` to `+0x1de10`, among them three counted references (`+0x860`, `+0x870`, `+0x9d8`). `R+0x60fc4`: the value at `F+0x260` changed. The scene's DRS level through `drs_scene_level` when it is not fixed |
| 0x733d226 | the scene's lists `[F+0xbf0]` are copied to `R+0x1de10`, layout below |
| 0x73409f5 | the frame's three lists of GPU resource references (`F+0xc00`, `+0xc20`, `+0xc40`; 0x10 bytes each) go to `R+0x81660`, `+0x81680`, `+0x816a0`, and are emptied in F |
| 0x7341408 | wind or time constants at `R+0x1f57c`; for each view of `F+0x40` to `+0x48` a record of 0x380 bytes in `R+0x1d318`, with two shader constants of 0x240 bytes each at `R+0x18910` + 0x250 per view |
| 0x73418a6 | the number of jitter phases `R+0x1d8bc` (16, or 32 with super resolution) and `view_setup` for each view; the view's name and callback move into its record |
| 0x7341c13 | the first three views are copied to `R+0x1e2b0`, `+0x1e4b0`, `+0x1e6b0` |
| 0x7341f12 | the main view's inverse matrix, the debug camera's box (`[F+0xd0]`), wind direction, constants of lighting (0x70c1e40), then blocks of shader constants, each kept in R and copied to memory of the frame's allocator: `+0x333d0` (0xb0 bytes), `+0x81050` (up to 16 entries, 0x210), `+0x81270` (0x10), `+0x81288` (4), `+0x812a0` (0xf0, two fog layers), `+0x813a0` (0x240, the main view with its inverses) |
| 0x7343300 | cascades of the sea or another grid at `R+0x33ae0`, 0x78d0 bytes each (count `R+0x60fc0`), through 0x735dde0 and 0x735e2f0 |
| 0x7343639 | `R+0x60fd0` (0x40 bytes); the counters of the pass job lists at `[R+0x33340]` go back to 0 |
| 0x734377a | with two or more scene models, `model_lod_job_a` over all of them, 32 at a time, and the wait for it |
| 0x7343850 | the lights' volume at `R+0x2e290` (0x735d0f0: projection, view, eye), the texture on the ground (the first record of the scene's `+0x2b0`, or the default textures 0x7380470 makes), then three records of 0x190 bytes with a projection from depth 0, a view, an eye and `frustum_planes_from_matrix`: `R+0x33490` the whole main view, `+0x33620` and `+0x337b0` the same view up to `R+0x1d464` and `+0x1d4d4` from its near plane. A fourth projection, up to `R+0x1d424`, is kept on the stack for the shadow maps' cameras. Planes made from last frame's matrices are overwritten at once |
| 0x73452a0 | with a world (`[R]` not 0): the view from above, below, and two values that fade: `+0x33ad4` and `+0x33ad8` |
| 0x734599d | the light sets and the sun's shadow maps, below. `R+0x1ddf0` = `+0x33ad8`, C = `[g_gfx_settings+0x308a80]` (the scene's rendering parameters; asserted not null) |
| 0x734685c | constants from C at `R+0x1f7a0` to `+0x1f84f`, below |
| 0x7347284 | the last of the setup at `R+0x1f690`, and `dir_shadow_cascade_setup` for the main view |
| 0x7347656 | `R+0x33ad0`: the sun's colour `+0x1f880` is not black, its fourth value `+0x1f88c` is not 0 and `[R]+0x308adb` is not set. `+0x1f570` = the number of cascades `+0x1f6b8`, `+0x1f574` = the number of far maps `+0x1f6bc`; the culling volumes of both |
| 0x7347ce5 | `R+0x22eec` = `+0x33ad4` within 0 to 1; the counters of the pass job lists `[R+0x33330]` and `[R+0x33338]` go back to 0 as those of `[R+0x33340]` did |
| 0x7347e5a | with two or more scene models, `model_lod_job_b` over all of them, 32 at a time, and the wait for it |
| 0x7347faf | the lights found by the two jobs, below; then the result `{0x10000, 0, 0}` and the end of the lock |

## The view from above

A narrow perspective that looks straight down on the point `R+0x1e1a0` from `R+0x1d4d8` above it: a window of 0.002 by 0.002 at the near plane 0.1, far twice that height. View at
`R+0x33980`, projection `+0x33940`, planes `+0x33a70`, centre `+0x33a40`; `+0x33a58` = (0, 0, 0x80, 0x80). The view is multiplied with last frame's projection for a first set of
planes, which the second one overwrites at once.

`0x733cd60` (R, point, which) then answers for the point `R+0x1e1a0` with the distance `R+0x1d4dc` and for the frame's first vector with `+0x1d4e0`:

| value | yes | no |
|---|---|---|
| `+0x33ad4` | +1/16 | -1/16 |
| `+0x33ad8` | +1/8, unless `g_gfx_settings+0x324181` | -1/4 |

Both stay within 0 to 1. The first frame with `R+0x1de05` set (`+0x33ad1` holds the last one's) puts the second straight to 0 or 1.

## Light sets and shadow maps

A light set is 0x70 bytes: dwords at `+0`, `+0x10` to `+0x50` and the byte at `+0x69` are cleared, 0x70a3d10 (`[R+0x33340]+0x4300`, projection, view, planes, set) fills it and
0x734a6e0 (R, set, F) goes on. The projection, view and planes are those of one record of 0x190 bytes: `+0`, `+0x40`, `+0x100`.

| set | view | shadow setup |
|---|---|---|
| `R+0x1f5a0` | the main view, `R+0x33490` | `R+0x1f690` |
| `R+0x1f610` | the debug camera's, `[F+0xd0]+0x420`; without one the set is cleared only | `R+0x26a80` |
| `R+0x33f50` + 0x78d0 a view | `R+0x33af0` + 0x78d0 a view, `R+0x60fc0` of them | `R+0x33fc0` + 0x78d0 a view |

0x7367490 (`g_gfx_settings+0x322de8`, the frame's allocator, the set at `R+0x1f5a0`, 1, F's first vector, C's `+0x1d4e4` x `+0x1d4ec`, `+0x1d4e4`, `+0x1d4ec` x `+0x1d4e8`, `+0x1d4e8`) gives
`R+0x2e280`, whose descriptors and counts go to `R+0x22e38` to `+0x22e67`.

The setup at `R+0x1f690` takes the scene's parameters `R+0x1d41c` to `+0x1d470`. The other two are copies of it (0x1b8 bytes from `+0x8`, 0x7221 from `+0x1c0`) made before
0x7347284 writes its last values, so these hold last frame's: the texture projected on the ground (`+0x3730` to `+0x377f`), the picture's size in tiles (`+0x73b0`), the frame's number and the 33
vectors at `+0x3870`. The first of these the copies get by themselves, the rest not.

`dir_shadow_cascade_setup` (setup, set, camera, view, allocator, arguments, 0, 0) follows for each. The camera's near and far window halves at a depth of 1 (`+0x190`, `+0x194`) are worked out
here from its projection. The arguments, 0x44 bytes: `graphics+0x10` to `+0x33`, a dword not set, then `R+0x1d4ac`, `+0x1d4b8`, `+0x1d4bc`, `+0x1d4b0`, `+0x1d3a0`, `+0x1d448` and the
bytes `+0x1d4b4`, (`+0x1d577` and `graphics+0x30` not 0) and `+0x1d44c`.

Each map's culling volume is made by 0x73693e0 (view times projection times the matrix from depth 0..1 to -1..1, planes, volume): the cascades from `R+0x23340` + 0x190 to `R+0x1eb50` + 0x80,
all three whenever there is one, and the far maps from `R+0x237f0` + 0x190 to `R+0x1ecd0` + 0x80.

## The constants at `R+0x1f7a0`

Linear is `((x + 0.055) / 1.055)^2.4`, or `x / 12.92` up to 0.03928.

| offset | what |
|---|---|
| `+0x1f7a0` | (a / b^2, 1 / b, a / b, 0) with a = 1 - 0.9 x C`+0x1d390`, but 0.999 or 1.001 when it is within 0.001 of 1, b = a - 1 |
| `+0x1f7b0` | the same from C`+0x1dd08` |
| `+0x1f7c0`, `+0x1f7c4` | C`+0x1d394`; 1 when C`+0x1dd00` and `g_gfx_settings+0x308acc` are set |
| `+0x1f7d0` | C`+0x1d688`, 16 bytes |
| `+0x1f7e0` | -ln 2 / ln of C`+0x1d698` and `+0x1d69c`, each kept within 0.001 to 0.9; 1 when C`+0x1d682` is set; C`+0x1d684` |
| `+0x1f7f0`, `+0x1f800` | the linear colours C`+0x1d6b0` and `+0x1d6c0` times their fourth values; C`+0x1d6a0` and `+0x1d6a4` |
| `+0x1f810`, `+0x1f820` | (C`+0x1d55c`, 1 when C`+0x1d680` is set, 0, 0) and the same with C`+0x1d640` |
| `+0x1f830` | C`+0x1d648`; ln(`+0x1d648` / 0.001) / (`+0x1d650` - `+0x1d64c`), or 1 when `+0x1d648` is not over 0.001; `+0x1d64c`; `+0x1d654` |
| `+0x1f840` | the linear colour C`+0x1d660` times its fourth value; C`+0x1d644` |

## The lights found

The list `[R+0x33330]+0x4340` is emptied, then its `+0x4350` pointers at `+0x4348` go to the vector `R+0x1f680` (count, limit, array) as far as it has room. With any there, a task of the loop
0x8d33748 over them (1 at a time; `R+0x2de70`, `R+0x1f680`, `g_gfx_settings+0x322de8`, the frame's allocator) and the wait for it. `R+0x2e278` counts them, asserted to stay under 0x81.

## The scene's lists

Offsets in the source; the copy is at `R+0x1de10` with the same layout.

| offset | what |
|---|---|
| `+0x8` | vector of 0x38 bytes, each with a vector of 0x20 bytes at `+0x8` |
| `+0x28`, `+0x48`, `+0x3f0` | maps, copied by 0x7358560, 0x7358720, 0x7359690 |
| `+0x60`, `+0x128`, `+0x148`, `+0x1f8`, `+0x220`, `+0x2b0`, `+0x2d0`, `+0x300`, `+0x368`, `+0x408` | vectors of plain records: 0x30, 0x20, 0x70, 0x90, 0x60, 0x60, 0x190, 0x70, 0xc0 and 0x10 bytes |
| `+0x240`, `+0x268` | vectors of 0xc30 and 0xc90 bytes, each with a counted pointer at `+0x9d0` and `+0xb20` |
| `+0x348` | vector of 0xc0 bytes with two members of their own (0x7358d90, 0x7358fb0) |
| `+0x3b8` | list of nodes of 0x50 bytes |
| `+0x88`, `+0xa8`, `+0xc8`, `+0xe8`, `+0x3c8` | members copied by 0x7358900, 0x7358b60 and 0x7359430 |
