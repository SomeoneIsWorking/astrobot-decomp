# Draw requests, pass jobs and stages

How a frame's models get from the level to the display list walk (`display-list-walk.md`): each model instance files draw
requests in buckets, a pass job turns one bucket into a display list for one view (`display-list-build.md`), and a stage
draws the lists of its jobs. Static reading, 2026-12-31; checked against a rewrite by running both on the same random input
(astrobot-linux `native/`).

## Draw list set and buckets

A set holds up to 63 buckets of 0x110 bytes, then its counts. A bucket is a kind of pass by name; `g_bucket_registry`
0xeeb53d0 has the std::map (+0x10) from the FNV-1a of the name to the index.

| bucket | |
|---|---|
| +0x98, +0xa0 | the requests (0xa0 bytes each); pointers to the listed ones |
| +0xa8 | parts times copies of the listed ones: the room a list needs |
| +0xac, +0xb0, +0xb4 | requests filed, requests listed, room for both. The counts go on past the room |
| +0xb8 | arrays its lists want |
| +0xbc, +0xc0 | smallest world size and smallest detail that is filed; above FLT_MAX: filed, not listed |
| +0xd0 | `std::function` that makes sort keys |
| +0x100, +0x101 | its lists cull; some request has copy flags |

| set | |
|---|---|
| +0x42f0, +0x42f4, +0x42f8 | buckets, submissions so far, use of prepared requests |
| +0x4308..+0x4320 | effects: collected at all, records of 0x28 bytes, parts, count, room |
| +0x4360 | listener: slot +0x18 per submission, which it numbers (u16), +0x20 per request with that number, before it is filed |
| +0x4370..+0x4394 | indices of Opaque, Opaque2, Shadowmap, Shadowmap2, GIOpaque, ZPrepass, GrassZPrepass, OpaqueGrass, SdfFluidOpaque, SdfFluidTransparent |

## Filing

`draw_request_submit` 0x709f4c0 (set, model instance, materials or null, options, with children, listener value, bounds or
null) returns 0. It does nothing for an instance that is off (+0x230) or whose matrix (+0x140) has an axis of length 0.

Three ways, all through the listener's slot +0x20 but the last:

1. An instance with prepared requests (+0x248) and a set that uses them: each goes to the bucket in the low byte of its
   target, with this frame's part groups, materials and listener value.
2. Runs: the model (+0xc8) or the instance (+0xe8) has runs of parts of 0x10 bytes: +0 a bit for each bucket, +8 the first
   part, +0xa the number of parts. A request for each run and bucket whose bit the instance has too (+0x220). In the two
   fluid buckets the first part's material decides again.
3. Single parts, for an instance with +0x235, a model with flag 2 at +0x6b or no runs: a request for each part that has a
   mesh and a material and whose group shows. Option bit 4 marks them. A material with flag 0x20 at +0x21 only goes to a
   bucket that a run names.

A part's bucket: the material's own (+0x58, not negative), else the bucket the part names (+0x1c) unless the material has
flag 0x10 at +0x21, else the default of the material's kind (`material_base_find` 0x4afb50, slot +0x108, told whether the
shader is another than 0x101 or flag 1 at +0x20 is set).

The options' byte +0xc lets solid buckets (1) and shadow buckets (2) in. Opaque and Shadowmap are two halves each: every
other submission goes to the second one. A request is filed when the instance's largest half size and the options' detail
(+8) reach the bucket's. Its last four bytes are never written.

The instance's effects follow, then its children (+0x100, 0x30 bytes each) with the same detail and passes.

## Pass jobs

0xd0 bytes, made by `pass_job_init` 0x7359920 and kept in vectors (`pass_job_list_push` 0x7352870, which moves them with
`pass_job_list_grow` 0x7359be0).

| pass job | |
|---|---|
| +0, +8, +0x10, +0x18 | set, stage name, bucket name, a number that tells the stage's jobs for a bucket apart |
| +0x20 | view: projection, view matrix, +0x100 camera, +0x110 radius, +0x114 smallest share of the screen |
| +0x28, +0x2c | smallest world size; not 0: back to front |
| +0x30 | key: hash of the stage in bits 32..63, bucket index in 24..31 (0xff: none), number in 16..23 |
| +0x40, +0x50 | region: centre and half size; used when the centre's w is above 0 |
| +0x60, +0x90 | two `std::function`s for a filter of the job's own |
| +0xc0 | cull; also written into the bucket |

`pass_job_list_prepare` 0x7352e70 runs on workers, one job each: the thread takes a number on its first list (word -0x64
below the thread pointer), the allocators come from the render settings, `pass_job_list_build` 0x70954f0 makes the list, and
the pair (key, list) replaces last frame's in the renderer's registry (+0x33368).

`pass_job_list_build` copies the view, picks the filter and calls `display_list_build_named` 0x70a0880, which adds what the
bucket says (cull, arrays, sort key, listener) and calls `display_list_build`. The filters: a region
(`vtable_list_filter_region`: the region, the view's six planes and on which side of each the half size points), the two
functions (`vtable_list_filter_hooks`), or neither (`vtable_list_filter`).

## Drawing a list

`display_list_run` 0x742e200 (context, the registry's pair, hooks or null, the stage's statistics or null) copies the hooks
and calls `display_list_execute` 0x70947a0, which copies them again, calls `display_list_instances` 0x4aacf0 (once more; it
makes the block of the list's own arrays) and stores the walk's statistics under the list's key. The hooks: +0 a function
for each material with two values (+0x30, +0x38; a second value of 0 is the first), +0x40 a function in place of the
constants with its value (+0x70).

With GPU culling the lists go through `display_list_run_culled` 0x742eaa0 and `display_list_execute_with_culling` 0x7094c10
instead (`foliage.md`).

## Stages

`stage_prepare_job` 0x7370310 (result, render settings, context index, u32, stage index, frame number, u64, pointer, byte)
does nothing for a context without draws (+0x1d318 = +0x1d320) or an absent stage (settings +0x3237c8). It notes the frame in
the context, reads a number back from a GPU buffer (id at settings +0x32419e, number to +0x324198), runs `stage_prepare_run`
and reports an SDK error (`sdk_error_report` 0x2a70, codes from 0x84000000).

`stage_prepare_run` 0x7376a00 empties the stage's statistics (std::map at +0x38), calls the stage's prepare (slot +0x28),
adds the statistics up at +0x50 (item count, draws, material binds, bone binds, indices, drawn indices, microseconds) and
writes the debug overlay (`stage_debug_text` 0x7376b50) when asked.

`render_stage_run` 0x741e9e0 is a stage's draw (slot +0x50), then `gfx_pass_end` 0x742dff0: everything is dirty, back faces
are culled, depth and stencil are on, depth is written and compared less or equal, blending, alpha to coverage and the
stencil test are off. When `g_app_config` +0x584 is 1 it also clears the state's +0x6604..+0x6614, which the flush does not
read (dirty bit 14).
