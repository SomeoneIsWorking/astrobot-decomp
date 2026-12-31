# Display list culling

Static (decomp, 2026-12-06). `display_list_build` (0x7098730) culls in two places: each instance of
a request, then each part of a kept instance. Which tests run is set by the pass job and by its
view record.

## Pass job and view record inputs

`pass_job_init` (0x7359920) stores its float argument (xmm0) at job `+0x28`, the cull size, and a
stack integer at `+0x2c`. `pass_job_list_build` (0x70954f0) hands `display_list_build` a small
record holding `+0x28` and a byte "`+0x2c` is 0", and copies the view record (job `+0x20`):
`+0x00..+0x7f` and `+0x100..+0x117`.

View record fields read by the cull:

| field | use |
|---|---|
| `+0x24` | projection scale; `1 / [+0x24]` is tan(half field of view), or the half-extent of an orthographic view |
| `+0x48` | orthographic when `abs([+0x48]) < 1e-10` |
| `+0x60..+0x170` | six frustum planes (`view_frustum_test`) |
| `+0x100` | camera position (xyz) |
| `+0x110` | sphere radius; a sphere test runs when it is above 1.2e-7 |
| `+0x114` | screen ratio cull; off when 0 or less |

The renderer constructor (`view_cull_defaults` 0x733b4aa, `movabs r14,0xbf80000000000000`) gives
`+0x110` = 0 and `+0x114` = -1 to the main camera view (`renderer+0x33490`, store 0x733b576), the
depth prepass view (`renderer+0x33620`, 0x733b614) and the six cubemap capture views
(`renderer+0x33af0`, stride 0x78d0, count `[renderer+0x60fc0]`, 0x733b819 to 0x733bd91); r14 is
rewritten at 0x733be31. Per frame only their matrices and `+0x100` are rewritten (0x7343f35,
0x7344971), so these views never cull by screen ratio or sphere. The setter at 0x7096e90 (`[rdi+0x114] = xmm0`) has
no caller. Only the shadow views get a ratio: `dir_shadow_cull_ratio` and `spot_shadow_cull_ratio`
store `ShadowRatioCullingPixelCount / map size` there.

## Frustum

Read whole (2026-12-31); the port's `view_frustum.cpp` and `model_parts.cpp` give the same bits.

`frustum_planes_from_matrix` 0x4c81e0 (planes, view-projection matrix) writes six planes of four floats, normals inwards and of
length 1: far, near, left, right, bottom, top (w - z, w + z, w + x, w - x, w + y, w - y of the matrix's columns). `w` is the fourth float
of each, but the near plane's: that one is taken again from the middle of the view at depth 0, `(0, 0, 0, 1)` times the inverse.

`view_frustum_from_matrix` 0x702bf60 writes the same six planes at +0 and a record of 0x30 bytes for each side from +0x60, in the order near, far,
left, right, bottom, top: plane, a point on it (+0x10, `-w * normal`), distance (+0x20, `-w`). It writes nothing behind +0x174.

The tests take the sides in the order near, left, right, bottom, top, far. Something is beyond a side when its middle is farther
outside than it reaches along the normal.

| function | tests | returns |
|---|---|---|
| `view_frustum_test` 0x709c280 | a box in the world's axes | 0 outside, 1 when a bit is set in `[rdx]`, else 2; ORs a bit for each side that goes through the box: near 1, far 2, left 4, right 8, bottom 0x10, top 0x20 |
| `view_frustum_test_turned` 0x70117a0 | a box in its own axes: the matrix from the world, half sizes at +0x40 | 3 or 0 |
| `model_part_group_test` 0x70112a0 | a group of a model's parts, below | 1 or 0 |

## Parts (`model_part_group_test`, `model_parts_select` 0x7097000)

A group (0x18 bytes) is a radius (+0), half sizes (+4), a byte at +0x10 (its node scales it), a shape (+0x11: 0 box, 1 sphere, others are never
seen) and a node (+0x12). A sphere grows by the longest of the node's three axes. A group whose largest half size is below the
smallest asked for is not seen.

`model_parts_select` writes the numbers of the parts with a mesh that are seen. The request's culling byte says which tests run: 2 each part's
bounds against the frustum, 4 its largest half size against the smallest, 8 any test by place at all, and that only for a copy
that goes through a side of the view. A part with a set of groups (+0x14, negative: none) is seen when any group of its set is, whatever its size;
the sets are pairs (first, count) into a list of group numbers.

## Per instance (`display_list_build_cull_tests` 0x7099675)

For a bucket whose enable byte is set, in order; a failed test goes to the next instance:

1. Size: when a request flag (bit 2 of the build's flag byte `[rbx+0x90]`) is set and the job's cull
   size is above 0, an instance whose world bounds half-extent (largest axis) is below the cull size
   is dropped. The unit is world metres, not screen size: every main-view pass job passes 0.001
   (`cull_ratio_default`), the sun cascades 0.001, 0.01 and 0.1, the depth prepass
   `[renderer+0x1d468]`.
2. The request's own callback (`[[rbx+0x130]]+0x10`) when request flag 0x10 is set.
3. The view sphere (`+0x100`, `+0x110`) when its radius is set: the draw distance (below).
4. The frustum (`view_frustum_test` 0x709c280), which also returns the planes crossed.

`display_list_build_cull` (0x7099669) runs for every instance, culling bucket or not, before these
tests; the instance is `[rbx+0xd8]`, its model resource `[instance]` and the resource's name
`[[instance]+0x10]` (e.g. `wildlife_flamingo_far_bg`).

Aerial Garden's far flamingo flock is 243 level objects of `wildlife_flamingo_far_bg`
(`level.lvx`: `bg` layer, animation `fly`, `ShadowCastMode` 1) under two rotating groups,
`flamingo_far_gp1` and `flamingo_far_gp2`; no spawner or member count exists in code. At the measure
spot (Linux relink, 2026-12-06) the flock lists about 300 items a frame in the G-buffer
(`Opaque`/`Opaque` and `Opaque`/`Opaque2`) and none in the sun shadow maps or the depth prepass.

## Draw distance: the view sphere (`display_list_build_view_sphere` 0x70996c3)

Static (2026-12-09). The engine's own per-view draw distance. `display_list_build` loads the view
copy's radius (view `+0x110`) into `[rbx+0x2c0]` and camera position plus radius into `[rbx+0x270]`
(0x7098b6a..0x7098ba0), and the squared radius, broadcast, into `[rbx+0x2d0]` (0x7099044..0x70990a3).
Per instance, when the radius is above 1.2e-7 (`[0x834b004]`) and request flag bit 0 (the bit that
also gates the frustum test) is set, it clamps the camera position into the instance's world bounds
box (centre `[rbx+0x380]`, half-extent `[rbx+0x390]`) and drops the instance (to
`display_list_build_next_instance`) when the squared distance from the camera to that nearest point
is above the squared radius. So an instance is drawn while any part of its bounds box is within the
radius, in metres; a large model whose box reaches the camera is never dropped. A dropped instance
gets no item in any part, so its draws leave every pass of that view at once.

The camera views (main, depth prepass, cubemaps) get radius 0 (off) from `view_cull_defaults`, the
same constant as their screen ratio; the stores there are the only writes of those fields
(`renderer+0x335a0`, `+0x33730`), and the setter `view_set_sphere_radius` (0x7096e80,
`[rdi+0x110] = xmm0`) has no caller or pointer in the image. Retail never culls the camera views by
distance; a radius in that constant gives them a draw distance.

Other distance settings, and why they are not a draw distance:

- `DepthPrePassMaxDistance` (SceneParameter `+0x124`, renderer copy `+0x1d464`): at 0x734488d the
  prepass projection's far plane is `min([cam+0x100] + DepthPrePassMaxDistance, [cam+0x104])`,
  read as near and far; it limits what the depth prepass covers, not what the G-buffer draws.
- LOD selection mode 1 (`lod.md`): a squared distance against global thresholds picks a level,
  clamped to the coarsest; it never drops a model.

## Per part (`display_list_build_part_ratio_cull` 0x7099b07)

With view `+0x114` above 0, each part of a kept instance gets

    ratio = max(part half-extent) / (|instance bounds centre - camera| * tan(half fov))   perspective
    ratio = max(part half-extent) / half view extent                                      orthographic

(the perspective divisor is computed as `tanf(atanf(1 / [+0x24]))`), and the part is left out
(`jae` to the next part, no item, no array entries) when `ratio <= [+0x114]`. The ratio is the part's
bounding diameter over the view height, so `+0x114 = pixels / view height` drops parts that cover
fewer than about that many pixels, the same unit `ShadowRatioCullingPixelCount / map size` gives the
shadow views.

Setting these views' `+0x114` together keeps the depth prepass and the G-buffer culling
the same parts as long as their projections agree: both copy the camera position from the same
source (`[r15]` at 0x7343f35 and 0x7344971) and see the same part bounds. Not yet checked: that the
prepass projection's `+0x24` equals the main view's.

## Depth prepass and cubemap jobs

Static (2026-12-06). The pass job builder (`FUN_0734c410`) makes the main view's depth prepass job
(stage `Opaque`, bucket `ZPrepass`, view `renderer+0x33620`, cull size `DepthPrePassMinRadius`) only
when the area's `DepthPrePassEnable` (SceneParameter `+0x122`, default 1) is set
(`depth_prepass_enable_check`, the field's only reader in the renderer copy). Run with the branch
forced to skip (Linux relink, Aerial Garden measure spot, 2026-12-06): the frame looked the same, and
the 1920x1080 depth-only pass fell from 410 to 346 draws a frame; the rest of that pass is the grass
prepass (`GrassZPrepass`, about 340 game draws). `DepthPrePassMinRatio`
(`+0x12c`, default 0.02) goes to the prepass bucket's ratio (0x73525e9). The grass prepass
(`GrassZPrepass`) is a job of its own.

The cubemap capture views render only when the area's `DynamicIblBlend` (`+0x140`, default 0) is
above 0: then `DynamicIblUpdateCount` (`+0x144`, default 3) faces a frame (`cubemap_update_count`),
each with two jobs, `Cubemap`/`Opaque` and `Cubemap`/`Opaque2`, cull size 0.001, 256x256
(`cubemap_jobs`).

`OcclusionCullingEnable` (`+0x134`, default 0) reaches `display_list_build` only as an argument of the
item sort and finish `0x709d7a0` (view copy `+0x141`, pushed at 0x709ab9f); what it does there is not
read.

## Volumes

What a scene model is tested against before it is filed (`lod.md`) is a record of 0x80 bytes: six planes with normals outwards, and at +0x60 for each the number of the box corner that lies
farthest inwards (bit 0 the lower x, bit 1 the lower y, bit 2 the lower z; the table of corners is at 0x87edcc0). `view_volume_outside_test` 0x7369b20 says whether that corner is beyond any plane;
`view_volume_inside_test` 0x7369c60 whether both it and the opposite one are inside of all but the fourth plane, which it does not ask. A plane's distance counts times the fourth
number of the box's centre, 1 in a real box.

## Culling on the GPU

`display_list_execute_with_culling` 0x7094c10 is the other way to draw a list, chosen by a renderer setting. It was never seen running in
the retail build, and the port has no native code for it.
