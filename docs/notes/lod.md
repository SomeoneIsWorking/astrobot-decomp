# Level of detail

`lod_select` (0x734b470) picks a model's LOD level, 0 (finest) to 3:

- The model's screen ratio: `2 * max(model[+0x1f0], [+0x1f4], [+0x1f8]) * cam[+0x100] / |depth| / (cam[+0x11c] - cam[+0x118])`,
  depth along the view direction (`cam` is `[renderer+0x1d330]`, position `+0x260`, direction
  `+0x270`). It grows as the object covers more of the view; its exact unit is not yet grounded.
- With `EnableLodRatioBias` set and a ratio above 0, the ratio becomes `max(1e-10, ratio + LodRatioBias)`.
- Mode `[renderer+0x1d520]` 0 or 2: the level is the first `i` below the model's threshold count
  (`+0x244`, at most 5) whose threshold (`+0x234 + 4i`) the ratio exceeds; none gives 3. A ratio of 0
  or less gives 0. Mode 1 compares a squared distance with global thresholds instead.
- The result is clamped to 3.

A level indexes the model's LOD entries (`+0x218`, 32 bytes each). Level 3 is a normal result (a
ratio below every threshold), so a negative ratio bias only moves each model along its own
thresholds.

`model_lod_job_b` (0x735a850) takes the model's forced LOD (`+0x248`) when it is not -1, otherwise
`lod_select`, then with `EnableLodLevelBias` set adds `LodLevelBias` (truncated, clamped to 0..3).
`model_lod_job_a` (0x735a4e0) uses `lod_select` alone, so the level bias does not reach it; the ratio
bias reaches both. The two other callers (0x7353afc, 0x7353da7) colour the LOD debug view
(`lod_debug_colors`).

## The bias settings

They live in the render settings object `g_gfx_settings` (0xf372cf8):

| field | offset | type |
|---|---|---|
| EnableLodRatioBias | +0x324168 | u8 |
| LodRatioBias | +0x32416c | f32 |
| EnableLodLevelBias | +0x324170 | u8 |
| LodLevelBias | +0x324174 | f32 (whole numbers: its setter at 0x7057df0 converts an int) |

`gfx_settings_ctor` (0x736a020) zeroes all four (`lod_*_init`, 0x736b4a5..0x736b4bd), and only
`lod_bias_command` (0x6e9ef20), a debug command reached by FNV-1a hash 0xf1782a63, and the setters at
0x7057da0..0x7057df0 (no callers or relocations found) write them again. The retail game therefore
runs with both biases off, and the immediates in the constructor are their values for the whole run.
