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
`+0x20`, its mesh draw at `+0x28` and its entry index before sorting at `+0x58`. The walk skips an
item whose `+0x20` or `+0x28` is null without advancing its instance counter; it merges consecutive
items of the same mesh and material into one draw of up to 64 instances. `instance_arrays_bind`
0x4adf40 binds each array from the draw's first instance, which is the count of items drawn before
it, so the arrays line up with item positions only while no item is skipped. The binder hands the
GPU the array memory itself (`array + first * 0x40`, context slot `+0x50`), so the GPU reads the
list's arrays after the CPU has moved on. The walk also writes the list's index list `+0x40` when
there is one. The draw goes through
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

## Where the lists come from

Static (decomp, 2026-12-05). Every frame, for each part of each visible model, `draw_request_submit`
0x709f4c0 files a 0xa0-byte draw request in the bucket of the part's material (byte `+0x58`) of a
draw list set, counting with atomic increments. Then, per pass job (`pass_job_list_prepare`
0x7352e70, run by workers over the frame's pass job array), `pass_job_list_build` 0x70954f0 and
`display_list_build` 0x7098730 cull each instance of each request in that bucket and build a new
display list: `display_list_init` 0x4a9460 allocates the 0x290-byte list and its arrays from the
60 MB bump allocator at `g_gfx_settings+0x322de8`, sets the count `+0x68` to 0, and the build appends
one item per visible instance (`inc dword [list+0x68]` at 0x709a87c is the only writer of the count).
The (holder, list) pair goes into the list registry at `renderer+0x33368`, replacing the previous
frame's, where `display_list_lookup` 0x7095e50 finds it by stage, bucket and view. The bump
allocator's free does nothing, so list memory is never reused within a frame.

So a grass display list is built new every frame and read only by its stage in that frame. The grass
G-buffer list is (`Opaque`, `OpaqueGrass`) and the prepass list (`Opaque`, `GrassZPrepass`). The sun
cascades' `OpaqueGrassShadow` and `TransparentGrassShadow` jobs are made with the same
`pass_job_init` and `pass_job_list_push` (shadow set `[renderer+0x33330]`); that their lists go
through `pass_job_list_prepare` too is not yet confirmed.

## Grass and tree canopies

The pink tree canopies of Aerial Garden draw from the same G-buffer and prepass grass lists: items
whose indexed mesh draw (`mesh_draw_indexed_vtable`) has 17,000 to 174,000 indices, against tens to a
few thousand for a grass or flower clump (run-time trace, 2026-12-05). The game files them exactly as
grass:

- Bucket: the canopy part's material puts it in `OpaqueGrass` and `GrassZPrepass`, like a clump.
- Material: there is no tree or foliage script material; the only grass-family materials are
  `JsA_Grass`, `JsA_GrassPrepass` and `JsA_GrassShadow`, so canopies are `JsA_Grass` materials.
- Material binding (item `+0x20`): one per model instance (675 bindings for 1,448 grass draws), so
  it names an instance, not a kind.
- Mesh draw: an indexed mesh draw holds only draw parameters (primitive type, index offset and count,
  buffer ids); its merge test (slot `+0x10`) always allows instancing, and canopy meshes are drawn
  instanced (up to 3) like clumps.

The candidates that could tell them apart are level data, not code: `JsA_Grass` has a
`grassMaterialId` constant (cbuffer `+0x38`, the vertex shaders' `VS.grassId`, up to 32 ids listed
by the debug view at 0x73706a0), and a model instance with per-instance arrays submits one request
for all its instances (request `+0x90`, `+0x9b` = 0x11). Which of them canopies and clumps differ in
is not grounded.

## Density and distance

No reflected property or render setting scales grass instance counts or spacing. A grass instance
can be left out where `display_list_build` culls (the jump to 0x70994c0): it then gets no item and no
array entries, exactly like a culled one, in every list built from the grass buckets. Keyed by its world bounds centre (`[rbx+0x380]`), the choice is the same in every
pass and every frame.

The probe's first `--grass-density` (astrobot-linux branch opt/grass-density b7116f7) instead
compacted the G-buffer and prepass lists in place before they ran, dereferencing item `+0x28` without
the walk's null check, and dropped only meshes of up to 16,384 indices to keep the canopies.

Not yet grounded: the GPU-culling branch of the grass sites (0x742e790, the `_WithCulling` lists).

Not yet grounded: what the pass job's cull ratio (`+0x2c`) is compared with. `cull_ratio_default` is
shared with other renderer code, so a shorter grass distance would rewrite the ratio load at the
grass jobs (0x734ea69, 0x734ec1a), not the constant.
