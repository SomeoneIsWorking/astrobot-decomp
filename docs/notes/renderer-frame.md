# The start of a renderer's frame

Static (2026-12-31). `renderer_begin_frame` 0x733cfa0 (result, renderer, frame, graphics, flags, slot), 0xb610 bytes, 8,326 instructions, most of them inlined copies and matrix arithmetic. Read as far as
0x73452a0, two thirds of it; the parts after that and the functions it calls are not read. Offsets, sizes and calls are read from the code; what a block is for
(wind, lighting, fog, sea, super resolution) is a guess from its shape.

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
| 0x7343850 | four view volumes for culling: the main one (0x735d0f0 at `R+0x2e290`), then nearer ones for three distances (`R+0x1d424`, `+0x1d464`, `+0x1d4d4`) at `R+0x33490`, `+0x33620`, `+0x337b0`, each a projection, a view and `frustum_planes_from_matrix` |
| 0x73452a0 | not read: `dir_shadow_cascade_setup` three times, `import_powf`, `sort` of what is over 0x81 bytes, the end under `mutex_unlock` |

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
