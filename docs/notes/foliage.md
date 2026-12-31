# Foliage

Grass is drawn by script materials (`JsA_GrassSetup`, `JsA_GrassPrepassSetup`, `JsA_GrassShadowSetup`
in `jsm_jsa_grass*.cpp`). The strings `TallGrassInterval`, `ShortGrassInterval`, `TallGrassThreshold`,
`ShortGrassThreshold` belong to a footstep sound and haptics component (beside `MossThreshold`,
`FlowerInterval`, `RandomPitchMin`, registered at 0x1dba9b4 and 0x1dbb514), not to rendering.

## Grass passes

Grass materials put their draws in buckets of their own, and the renderer makes one pass job per
stage and bucket with `pass_job_init` (stage and bucket names, view, cull size; `culling.md`):

| stage | bucket | cull size |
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

So a grass display list is built new every frame and read only by its stage in that frame.

Run-time capture (gdb on Aerial Garden at the start of the path, 2026-12-05, PC, three frames): all
264 list builds of the frame's pass jobs, sun shadows included, went through `pass_job_list_build` →
`display_list_build_named` → `display_list_build` (return addresses 0x70959ad and 0x70a09ee), and in
every one the u32 at `pass_job_list_build`'s `[rbp-0xa0]` was the FNV-1a hash of the job's bucket
name. Per frame, grass buckets built: `OpaqueGrass` and `GrassZPrepass` in the `Opaque` and
`OpaqueDither` stages, `AlphaToCoverageGrass`, `TransparentGrass`, `ExportGrassColor`, and per sun
cascade (three) `OpaqueGrassShadow` (`DirShadow`, `DirShadowDither`) and `TransparentGrassShadow`.
At that spot: 1,985 `OpaqueGrass` requests (all non-instanced, `+0x90` = 0), 1,495 in the prepass,
1,120 in the first cascade's `OpaqueGrassShadow`, 97 in `ExportGrassColor`, none in the others.

The model instance (request `+8`, `[rbx+0xd8]` at the cull) is the same object in every pass of a
frame and in every frame: the prepass and shadow requests' models are a subset of the G-buffer
ones. Instance bounds centres are bit-identical across the passes of one frame; 41 of 1,985 moved
between frames by up to 5 mm (swaying or hanging grass).

## The JsA_Grass material (2026-12-31)

Read statically from `jsa_grass_bind` and `jsa_grass_prepare`; the values from the constant blocks of a captured Aerial Garden frame.

- Every script material class has a vtable of its own. With `pass` >= 0 its bind takes the program from the class's table by pass, with
  `pass` < 0 the program number at material `+0x5a`. So two materials run the same program when vtable, pass (`+0x98`) and `+0x5a` agree.
- `jsa_grass_prepare` copies the material's numbers (`+0x9c` to `+0x180`, some through a pointer at `+0x1c8` to `+0x240` when they
  are animated) into a vertex block of 0x78 bytes and a pixel block of 0x70. Both are bound as buffers of their own.
- Texture numbers are 14 halfwords at `+0x184`. One below the count at `+0x50` is an entry (0x50 bytes) of the material's own table at `+0x40`:
  the texture is `**(entry + 0x18)`, or `*(entry + 0x10)` when that is null. `0xf0xx` names a global one. Fixed state is at `+0x1a0` to `+0x1c4`.
- Vertex block `+0x68` and `+0x6c` (material `+0x16c`, `+0x170`, or through `+0x238`) are added to the second texture coordinate, where the pixel
  shader finds the clump's shade. In the frame, the up to 41 copies of a grass mesh differ in the vertex block in these two numbers only; their pixel blocks
  come in at most two versions.

## Grass and tree canopies

Run-time capture above, G-buffer grass list: 4,250 items over the captured frames, by material
name (binding `+0x90`): `JsA_Grass1`, `grass_alpha`, `JsA_Grass3`, `JsA_Grass5`, `grass_type_e`,
`JsA_Grass_e`, `JsA_Grass_hang_lod`, `JsA_Grass2`, `JsA_Grass_hang`, `AA_JsA_Grass_hang_lod`,
`JsA_Grass6`, `JsA_Grass_Green`, `veg_grass_blade_hexa_a_2side_a_man_grass_alpha` and
`AA_AA_JsA_Grass1`. An earlier note here took `AA_AA_JsA_Grass1` (half-extent 4.74 m, 13 parts) for a
tree canopy; it is a flat ground patch (half-height 0.01 m at ground level), and an earlier one gave
canopies 17,000 to 174,000 indices per item, also wrong.

Tree crowns are grass instances (Linux relink, Aerial Garden first path, 2026-12-06): the big tree
right of the path (bulb at 5.3, 6.6, -2.5) has ten `grass_type_e` instances on its bulb, each with
G-buffer parts `grass_type_e` (material id 0x6572cd47ed655e74; 0x29b970c2fb93669f on others) and
`JsA_Grass_e` (0xc0b30d020217f26d, shared with `JsA_Grass1`), a prepass and a shadow part. Their
request bounds (0.5 to 1.1 m) understate the crown mesh: the crown came and went with one of them,
0x34dcef280 at (4.4, 7.5, -2.6), across two thinned sessions. The game files them exactly as grass and
has nothing that tells them apart:

- Bucket and material: grass family materials (`JsA_Grass`, `JsA_GrassPrepass`, `JsA_GrassShadow`)
  in `OpaqueGrass`, `GrassZPrepass` and `OpaqueGrassShadow`; there is no tree or foliage script
  material.
- Request: every field but pointers, bounds and the part count `+0x94` is the same as a clump's
  (`+0x90` = 0, `+0x98` = `ff00ffff`).
- `grassMaterialId` (`JsA_Grass` parameter `+0x38`, registered at 0x71722fa, the vertex shaders'
  `VS.grassId`) lives in the material's parameter block, which neither the item record (`+0x20`:
  binding, a per-draw block, an index) nor the binding's direct pointees hold at `+0x38`; it was not
  read.
- Mesh draw: an indexed mesh draw holds only draw parameters; its merge test always allows
  instancing.

What names a crown is its material (`grass_type_e`), not its size.

## Density and distance

No reflected property or render setting scales grass instance counts or spacing. After the instance
cull (`display_list_build_cull` 0x7099669), `display_list_build` loops over the model's parts: each
takes its material binding from the model instance's table `[rbx+0x1a8]` by the part's slot
(`display_list_build_part_binding` 0x7099c76) and goes to the request filter with it
(`display_list_build_part_filter`); a rejected part leaves through `display_list_build_part_rejected`
0x709a3ed and gets no item and no array entries. A part can be left out there exactly as the filter
leaves it out (r10, r9, r8 reloaded from `[rbx+0x68]`, `[rbx+0x58]`, `[rbx+0x18]`, sil = 1), with its
binding in hand: the binding's `+0x10` is a material id, `+0x90` its name. The ids are shared by some
names (`JsA_Grass1`, `JsA_Grass1_0` and `JsA_Grass_e` have 0xc0b30d020217f26d). Leaving out a part
keeps the build aligned: staged entries and every per-entry array (matrices included) are indexed by
the kept-part count r8 (`r11` at 0x7099e4e, incremented at 0x709a5a5), the per-instance record table
`[rbx+0xe8]` is opened per instance before the part loop, the second loop (0x709a760) walks entries,
and after the sort `0x709d7a0` copies each item's own matrix into the list array the walk binds by
item position. The builds of a pass are known by the bucket hash of `pass_job_list_build`'s
frame, reached from `display_list_build`'s rbp with both return addresses checked. Keyed by the model
instance, the choice is the same in every pass and every frame of a run, including for swaying grass,
whose bounds centre moves.

Draws: every grass item has its own binding, but the walk merges consecutive items of one mesh into
instanced draws, so leaving out instances empties few draws.

Flowers and hanging plants (`veg_flower_*`, `veg_hangingplant_*`) are skinned: their items carry the
mesh's bone binding (`+0x30`, vtable 0x88ef310, `mesh_bones_bind` 0x4ad1f0) and per-instance bone
matrices (`+0x40`, previous frame `+0x48`), and the walk never merges an item with a bone binding, so
each flower is a draw in every pass it is listed in, though all of one model share a mesh draw,
material id and shader. Their buckets at the Aerial Garden measure spot (Linux relink, 2026-12-06),
per frame: `veg_flower_e` 112 and `veg_flower_a` 91 items in `OpaqueGrass` and the same in
`GrassZPrepass`, about 120 and 90 in `OpaqueGrassShadow`; `veg_hangingplant_a`/`_b` about 75 in
`OpaqueGrass`, 75 in `Opaque`/`Opaque2` and about 200 in the sun cascades. The animals
(`wildlife_*`) take the same path. The walk has no instanced path for an item with a
bone binding (one palette is bound per draw), so only fewer instances remove their draws.

The probe's first `--grass-density` (astrobot-linux b7116f7) instead compacted the G-buffer and
prepass lists in place before they ran, dereferencing item `+0x28` without the walk's null check,
and dropped only meshes of up to 16,384 indices.

Not yet grounded: the GPU-culling branch of the grass sites (0x742e790, the `_WithCulling` lists).

The pass job's cull size (`+0x28`) is a world half-extent in metres compared per instance, not a
distance or screen ratio (`culling.md`). `cull_ratio_default` is shared with other renderer code, so
a different grass value would rewrite the load at the grass jobs (0x734ea69, 0x734ec1a), not the
constant.

## What a grass draw is (2026-12-06)

Run-time census (gdb on the Linux relink, Aerial Garden measure spot, unmodded): a display list item's
`+0x20` points at a 0x18-byte entry record (`[rbx+0x30]` of the build, advanced by 0x18 per item):
`+0` the material (shader family name at `[+0x90]`, e.g. `AA_AA_JsA_Grass1`, `JsPBRSingle1`), `+0x10`
the material id. A model instance's resource name is `[[[instance]]+0x10]` (`veg_grass_blade_hexa_grad_a`).

- Tall grass beside the path: `veg_grass_blade_*` models, one instance per clump, each clump one
  mesh of many blades and one draw (about 110 draws of `veg_grass_blade_hexa_grad_a` a frame).
  Leaving out instances removes whole clumps; the blades of a kept clump are all drawn.
- The sprouts covering the hills: `aerial_garden_area_1v_small_leaves` and `_3v_small_leaves`, one
  instance each, material `AA_AA_JsA_Grass1`, with about a hundred parts, each a patch of about 1 m
  (part bounds at `[rbx+0x110] + part * 32`, centre then half-extent); some patches appear twice with
  bounds a few cm apart.
- Hedge and moss shells (`veg_garden_big_moss_*`) are grass instances too.



Grass bends through a pair of 1024x1024 RGBA16F images (registry ids in `grass_field_ids` 0xe9a6a44;
GPU 0x56c3f0000 and 0x56cbf0000 in Aerial Garden runs). Each frame the field simulation CS
(`cs_fb948a435a4e295e`) writes one and the grass depth prepass reads it; the G-buffer grass vertex
shaders bind it as current (T0) and the other as previous (T2).

The choice is the parity of the frame counter at `frame+0x81040`, which `stage_prepare_job` 0x7370310
stores before running each stage's prepare. Two prepares read it:

- `grass_field_prepare_sim` 0x73e1120 writes `grass_field_ids[parity]` into the resource set the
  simulation and the prepass bind;
- `gbuffer_stage_prepare` 0x7398e80 writes current and previous into the colour pass's sets.

Both run once per frame on worker threads and read the same frame counter (gdb on the Linux relink,
2026-12-06). Draws take the ids from the sets when they are recorded: `draw_texture_bind` 0x487940
resolves an id through the registry and copies the T# into the draw's table. Nothing in the sets
says which frame wrote them, so a grass list run that starts before its stage's prepare binds the
previous frame's field.

Run-time order (gdb breakpoints on the two prepares and the two list runs, 600 frames, 2026-12-06):
in most frames both prepares come before `grass_zprepass_list_run` and `grass_gbuffer_list_run`.
In some, a list run came first: in frame 0x2910 `grass_gbuffer_list_run` (thread 68) ran 0.3 ms
before `gbuffer_stage_prepare` (thread 62) with the previous field still in the colour set; in
frame 0x2952 `grass_zprepass_list_run` ran before `grass_field_prepare_sim`. The passes then disagree
on the current field, which is the grass flash in astrobot-linux issue 0013.

### Who runs what

`draw_thread_loop` 0x2a9fd0 (thread DrawThread) drives four workers per frame. Each worker is an
object from 0x2ad490 with one job, run by `draw_worker_loop` 0x2a99e0 on its own thread:

| draw thread field | thread | job | stage work |
|---|---|---|---|
| +0x170 | Draw Geometry | `draw_geometry_job` 0x2b09e0 | runs stage 0 (grass depth prepass list) |
| +0x178 | Draw Extra Geometry | `draw_extra_geometry_job` 0x2b0b00 | runs stage 9 (G-buffer grass list) |
| +0x180 | Draw Shadow | `draw_shadow_job` 0x2b0c00 | stage 1 prepare (`grass_field_prepare_sim`) |
| +0x188 | Draw Decal | `draw_decal_job` 0x2b0d10 | stage 10 prepare |

A kick is: lock the worker's mutex (+0x70), bump its kick count (+0xac), set +0xa8 = 1, signal its
condvar (+0x98), unlock. The worker runs its job holding its mutex and ends with +0xa8 = -1; the draw
thread waits for that on each worker before the next frame. Each job passes its own worker's kick
count as the frame and does nothing when the draw thread's +0xb5 is clear.

In mode 2 (draw thread +0x1a8 bit 1) the draw thread kicks Draw Geometry, Extra Geometry, Decal and
Shadow, then runs the G-buffer stage prepare itself (`stage_prepare_job` stage 2, call at 0x2aa74b,
when +0xb5 is set) and the stage 6 prepare. Mode 4 kicks Draw Geometry, Decal, Shadow and Draw Hmd
(+0x190) and runs no stage 2 prepare. Stage table entries are at `[0xf372cf8]+0x3237c8 + stage*8`:
stages 0 and 9 share vtable 0x8d1fd28 (+0x38 = 0x7086680 runs the render graph), stage 1 is
0x8d34980 (+0x28 = `grass_field_prepare_sim`), stage 2 is 0x8d33e88 (+0x28 = 0x7398e00, the wrapper
of `gbuffer_stage_prepare`).

So both races have no ordering in the game: the draw thread kicks Draw Extra Geometry before it runs
the G-buffer stage prepare, and Draw Geometry and Draw Shadow start on the same kick round. The
threads' priorities (all 680, Draw Geometry and Extra Geometry on cores 0xf00, DrawThread on 0xff)
order nothing either. On the Linux relink the G-buffer prepare writes the colour ids about 1.1 ms
after the kick and the G-buffer grass list runs about 2.1 ms after it (gdb, 500 frames); a draw
thread delayed by about a millisecond loses the race.

The port syncs them (astrobot-linux `astrobot_probe/game_fixes.py`): the draw thread at
`draw_thread_gbuffer_prepared` 0x2aa773 and Draw Shadow at `draw_shadow_job_done` 0x2b0c82 publish
the consumer worker's kick count once the prepare is done or skipped, and the two jobs wait for
their own kick count at `draw_extra_geometry_job_kick_count` 0x2b0b24 and
`draw_geometry_job_kick_count` 0x2b0a1a before running the stage, yielding through
`plt_scePthreadYield` 0x74bba40. Its native draw threads (`native/src/draw_thread.*`) keep the same order themselves.

## GPU time at the Aerial Garden measure spot

Measured on the Linux port (KytyPS5 renderer, RX 6700 XT, timestamps per pass and per draw;
astrobot-linux plan 0001 step 2), with the port's performance preset, ms per frame:

- In the G-buffer (6.6 ms) the foliage vertex shaders `vs_a93d2973527d02e9` (pixel shaders
  `3cf24e1b171c5ee5` and `c88ebedb0945c78a`) take 2.3 ms in about 100 draws of 4.1 M vertices, and
  `vs_3a12b9a535b6126a` 0.5 ms more. The pass is bound by geometry: at half the render size it
  costs 4 % less.
- The flowers and hanging plants (`veg_flower_*`, `veg_hangingplant_*`) cost about 2.4 ms in all
  passes: thinned to none, `vs_3a12b9a535b6126a|ps_3cf24e1b171c5ee5` goes from 259 G-buffer draws to
  15, `vs_bae9b280916a8598` from 71 to 0, the prepass's `vs_a2f418eb623b22bf` from 225 to 19, and a
  third of the `vs_a93d` G-buffer draws go too, so the flower models also have parts drawn with the
  grass vertex shader.
- The far flamingo flock costs about 0.4 ms (its draws use the skinned vertex shader
  `vs_8e4a146647cf8029`).
