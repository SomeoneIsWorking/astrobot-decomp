# Level of detail

## Whole-model level

`lod_select` (0x734b470) picks a model's LOD level, 0 (finest) to 3:

- The model's screen ratio: `2 * max(model[+0x1f0], [+0x1f4], [+0x1f8]) * cam[+0x100] / |depth| / (cam[+0x11c] - cam[+0x118])`,
  depth along the view direction (`cam` is `[renderer+0x1d330]`, position `+0x260`, direction
  `+0x270`). It grows as the object covers more of the view; its exact unit is not yet grounded.
- With `EnableLodRatioBias` set and a ratio above 0, the ratio becomes `max(1e-10, ratio + LodRatioBias)`.
- The ratio, biased, is kept as a running maximum in `[[model+0x40]+0x80]+0x8` (0x734b53b), see below.
- Mode `[renderer+0x1d520]` 0 or 2: the level is the first `i` below the model's threshold count
  (`+0x244`, at most 5) whose threshold (`+0x234 + 4i`) the ratio exceeds; none gives 3. A ratio of 0
  or less gives 0. Mode 1 compares a squared distance with global thresholds instead.
- The result is clamped to 3.

A level indexes the model's LOD entries (`+0x218`, 32 bytes each). Level 3 is a normal result (a
ratio below every threshold), so a negative ratio bias only moves each model along its own
thresholds.

Callers of `lod_select`: `model_lod_job_a` (0x735a6e3), `model_lod_job_b` (0x735adfe), and the LOD
debug view (0x7353afc, 0x7353da7, colours from `lod_debug_colors`).

## The two draw-list jobs

`model_lod_job_a` (0x735a4e0) submits the LOD entry `lod_select` picks.

`model_lod_job_b` (0x735a850) makes three choices per model:

1. The whole-model level: the forced LOD (`+0x248`) when it is not -1, otherwise `lod_select`; then,
   with `EnableLodLevelBias` set, plus `LodLevelBias` (truncated, clamped to 0..3, 0x735ae0c).
2. A level per part, inlined (`model_lod_job_b_part_lod`, 0x735af54..0x735b034): for each of the
   model's parts (`[[model+0x28]]+0x66` of them) the ratio from the part's own bounds (centre and
   extent at `[[model+0x28]+0x78] + 32i`), compared with the part's thresholds (`+0x1c` of each
   32-byte entry from `[part+0x1d0] + 32i`, count `+0x16`); none exceeded gives 3. The ratio bias is
   not applied here. The level bias is (0x735b047, same truncate and clamp), and the level goes to
   0x700f2b0. The unbiased part ratio also feeds the running maximum (0x735afd0).
3. A second whole-model ratio (0x735b0e6..0x735b18b), with the ratio bias, stored with the level
   in the record handed to the model's attachments (`+0x70`), and to the running maximum (0x735b1a6).

| lever | `lod_select` (job a, job b whole model) | job b per part | running maximum |
|---|---|---|---|
| ratio bias | yes | no | lowered, except the part ratios |
| level bias | job b only | yes | no |

## What a level is

A level is a set of the model's part groups, not a mesh list of its own. Every part (`ModelPart`, group at `+0x10`) stays in
the draw request, and the list build leaves out those whose group's flag is 0 (request `+0x18`, `docs/notes/display-list-build.md`).

- Whole model: each LOD entry (`+0x218`, 32 bytes) points at its group flags at `+8`; the request takes that pointer.
  `general_rock_l_pillar_d` has four groups, one for each level, the finest first, and three parts in each:
  44,988, 17,994, 8,994 and 2,244 indices. It has no parts with levels of their own (`+0x66` is 0).
- Per part: the model has `+0x66` such parts at `+0x1d0`, 32 bytes each: levels at `+0`, their count at `+0x16`. A level is
  32 bytes: group flags at `+0` (`model+0x42` of them), a second set at `+8` (`model+0x38` of them), threshold at `+0x1c`.
  `model_instance_level_show` (0x700f2b0) writes one level's set into the instance's flags (`+0xd0`, `+0xd8`).
- `aerial_garden_area_1v_small_leaves` has 58 such parts of three levels and one of a single level, 175 groups in all: 2,891,694, 353,370 and 174,264
  indices. The thresholds are 0.25, 0.8 and 0.05. The search takes the first one exceeded, so the second level is never chosen.

## The running maximum

Every LOD ratio above lands in `[[model+0x40]+0x80]+0x8` as a running maximum, the shared object
at `[model+0x40]+0x80` being per model resource. `0x740bf7c` reads it and takes a different path
when it exceeds 0.8. So the ratio bias also lowers that value and can change what that code does.
0x740bf7c is in the thread that streams textures (`docs/notes/texture-streaming.md`), which sets the maximum back to 0 once it
has read it. Not yet grounded: what it does with a model above 0.8.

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
