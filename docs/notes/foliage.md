# Foliage

Grass is drawn by script materials (`JsA_GrassSetup`, `JsA_GrassPrepassSetup`, `JsA_GrassShadowSetup`
in `jsm_jsa_grass*.cpp`). The strings `TallGrassInterval`, `ShortGrassInterval`, `TallGrassThreshold`,
`ShortGrassThreshold` belong to a footstep sound and haptics component (beside `MossThreshold`,
`FlowerInterval`, `RandomPitchMin`, registered at 0x1dba9b4 and 0x1dbb514), not to rendering.

## Grass passes

Grass materials put their draws in buckets of their own, and the renderer makes one pass job per
stage and bucket with `pass_job_init` (stage and bucket names, view, cull ratio):

| stage | bucket | cull ratio |
|---|---|---|
| Opaque | GrassZPrepass | 0 |
| Opaque | OpaqueGrass | 0.001 (`cull_ratio_default`) |
| Opaque | AlphaToCoverageGrass | 0.001 |
| Transparent | TransparentGrass | not read |
| OpaqueDither | OpaqueGrass, GrassZPrepass | not read |
| DirShadow | OpaqueGrassShadow | the cascade's (0.001, 0.01, 0.1) |
| DirShadow | TransparentGrassShadow | 0 |
| DirShadowDither | OpaqueGrassShadow | the cascade's |

`GfxRenderStageOutputGBuffer` runs the grass display list either with GPU culling
(`DisplayList_Grass_WithCulling` 0x742e790, then `GatherCullingData_DisplayList_Grass` 0x4ad020)
or plain (`DisplayListGrass` 0x742e200); both go through the generic display list executor 0x70947a0.

In an Aerial Garden frame the foliage vertex shaders (`vs_a93d2973527d02e9`, `vs_3a12b9a535b6126a`
and two others) are one contiguous run at the end of the G-buffer pass, where these buckets come
after `Opaque`. The shadow passes draw grass with other vertex shaders.

## Sun shadow passes of grass

`shadow_cascade_jobs` makes nine pass jobs per view and cascade (symbol note). Each job is one
self-contained block: the two std::function arguments are zeroed before `pass_job_init`, the job is
appended with `pass_job_list_push`, and its own std::function members are destroyed and zeroed
after. The blocks read only `rbx` (cascade record), `r14d` (index) and the frame. Jumping from the
start of a block to the start of the next (`grass_shadow_job_dir` to
`grass_shadow_job_dir_transparent` to `dir_shadow_dither_jobs`; `grass_shadow_job_dither` to
`shadow_cascade_next`) leaves that pass out and nothing else, so grass casts no sun shadow.

Not yet grounded: whether anything counts the jobs per cascade; which draws of a frame are the
grass shadow buckets (the trailing groups of some cascades, `vs_25fde180`, `vs_97734137`,
`vs_49eed383`, are the candidates).

## Display lists and instancing

Traced at run time (gdb on the Linux relink, Aerial Garden on foot in the grass, 2026-12-05): every
stage runs its display list through `display_list_run` 0x742e200 (the profiler's `DisplayListGrass`
names only its grass call) and `display_list_execute` 0x70947a0, which builds an instance block on its
stack (`display_list_instances` 0x4aacf0) and walks the list in `display_list_draw_items` 0x4a9e00.

A display list: items at `[list]`, 0x60 bytes each, count at `+0x68`; per-item arrays of 0x40-byte
matrices at `+0x10`, `+0x18`, `+0x20`, `+0x28` and 16-byte data at `+0x30`; per-item data offsets at
`+0x38` (item `+0x58`) and an instance index list at `+0x40`. An item holds its material instance at
`+0x20`, its mesh draw at `+0x28` and a sort key at `+0x58`. The walk skips an item whose `+0x20` or
`+0x28` is null; it merges consecutive items of the same mesh and material into one draw of up to 64
instances. `instance_arrays_bind` 0x4adf40 binds each array from the draw's first instance, which is
the count of items drawn before it, so the arrays are indexed by item position. The draw goes through
`mesh_draw_submit` 0x4af210 to the mesh draw's slot `+0x28`, `mesh_draw_indexed` 0x4b4a50, then
`gfx_draw_indexed_instanced` 0x483c20.

Grass lists in that frame: G-buffer 1,756 items (from `grass_gbuffer_list_run` 0x74634a9), depth
prepass 1,273 (`grass_zprepass_list_run` 0x7465103), no null items, no per-item data offsets or index
list (`+0x38`, `+0x40` zero). Matrices `+0x10`, `+0x18`, `+0x28` were equal and `+0x20` identity; the
translation (row 3) is the same at the same spot in two runs, ground height 5.0. Over about two frames
the G-buffer grass made ~720 draws per frame with 1 to 64 instances (2.4 on average), the prepass ~450.
Only the non-culling branch ran; `display_list_draw_items` is reached from every stage, the sun shadow
stages included (`DirShadowStage`, through 0x7094650 and 0x7094510).

Instancing reaches well beyond foliage: other display lists draw most of the frame's instances.
`DefaultInstanceIndexArray` (64 identity entries) stands in for a list without an index list.

## Density and distance

No reflected property or render setting scales grass instance counts or spacing. A grass list can be
thinned before it is run: keep the items whose world position hashes below a share and move them and
their per-item arrays down in order. Position keys the choice, so the prepass and the G-buffer drop the
same patches and a patch keeps its choice from frame to frame. The probe's `--grass-density` does this
at the two grass call sites (astrobot-linux `astrobot_probe/grass_density.py`).

The grass lists also hold the pink tree canopies of Aerial Garden: single items whose indexed mesh
draw (`mesh_draw_indexed_vtable`) has 18,000 to 174,000 indices, against a few thousand for a grass
or flower clump. Thinning every item made those canopies vanish (run 2026-12-05, density 1/2), so
the probe drops only indexed meshes of up to 16,384 indices.

Not yet grounded: whether anything reads a grass list by item position after it is run; the
GPU-culling branch of the grass sites (0x742e790, the `_WithCulling` lists); which sun shadow stage
lists hold grass.

Not yet grounded: what the pass job's cull ratio (`+0x2c`) is compared with. `cull_ratio_default` is
shared with other renderer code, so a shorter grass distance would rewrite the ratio load at the
grass jobs (0x734ea69, 0x734ec1a), not the constant.
