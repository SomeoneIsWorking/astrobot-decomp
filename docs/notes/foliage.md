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

## Instancing

Every instanced draw reads its instance through an index list: the vertex shader's first
per-instance load is `index = indices[instance_id]` (`v0 = v8 << 2; buffer_load_dword` from the first
resource) and the instance's matrices are at `index * 0x40`. `instance_arrays_bind` binds the arrays
of instances `[first, first+count)` and either the draw's own index list or the 64-entry identity
array `DefaultInstanceIndexArray`; `gfx_draw_indexed_instanced` issues the draw with the instance
count. Instancing is used well beyond foliage (shadow and other vertex shaders draw most of the
frame's ~20,000 instances).

## Density and distance

Not yet grounded: a density setting. No reflected property or render setting scales grass instance
counts or spacing. Thinning grass needs new code where a grass bucket's instanced draw is issued: draw
`ceil(count / k)` instances and bind an index list with stride k, so the same instances stay every
frame. The executor that hands `count` and `first` to `instance_arrays_bind` and the draw is reached
through virtual calls and is not yet traced.

Not yet grounded: what the pass job's cull ratio (`+0x2c`) is compared with. `cull_ratio_default` is
shared with other renderer code, so a shorter grass distance would rewrite the ratio load at the
grass jobs (0x734ea69, 0x734ec1a), not the constant.
