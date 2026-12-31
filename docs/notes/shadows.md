# Shadows

## Scene parameters

`SceneParameter` is per-area data from the level (`scene_parameter_register` 0xc63f90 lists each
field's name and offset; `scene_parameter_ctor` 0x74058a0 sets the defaults). The shadow fields:

| field | offset | default |
|---|---|---|
| DirShadowType | +0xdc | 0 (the fit by spheres; the state's `+0x37ec`) |
| DirShadowMapSize | +0xe0 | 1536 (enum: 2048, 1536, 1024) |
| DirShadowFar | +0xe4 | |
| DirShadowSplitLogRatio | +0xf4 | |
| DirShadowCascadeBlendRatio | +0x104 | |
| SpotShadowMapSize | +0x110 | 1024 |
| DirShadowCascadeCap | +0x114 | 3 (range 1..3) |
| DepthPrePassMaxDistance | +0x124 | |
| ShadowRatioCullingPixelCount | +0x130 | 0 |

The game thread fills a `SceneParameter` per frame and hands it to the frame data with
`scene_frame_set_scene_parameter` (0x73e92b0, a 0x23e-byte copy to frame `+0x120`; three callers).
`renderer_begin_frame` (0x733cfa0) copies it again into the renderer at `+0x1d340`
(0x733d03c), before anything in it reads a setting: `renderer_prepare_frame` below is a part of the same function, which
ends at 0x73485b0. Every shadow reader below reads that renderer copy, so field `+N` is renderer
`+0x1d340+N`.

`renderer_prepare_frame` (the code around 0x7345ae9..0x7345be7) turns the copy into the renderer's
per-frame shadow state:

- `[renderer+0x22e78]`: the sun map size, 3072 when the render flag `g_gfx_settings+0x308b09` is
  set, otherwise `DirShadowMapSize` (`dir_shadow_size_constant`).
- `[renderer+0x1f6b0]`: `DirShadowCascadeCap` clamped to 1..4 (`shadow_cascade_cap_clamp`).
- `[renderer+0x22e84]`: `SpotShadowMapSize`.
- `[renderer+0x26a54]`: `ShadowRatioCullingPixelCount` (`shadow_ratio_culling_load`).

The struct at `renderer+0x1f690` is the shadow setup state: those three land at its `+0x20`,
`+0x37f4` and `+0x73c4`, and the sun map size at `+0x37e8`.

## Directional (sun) shadow map

`dir_shadow_textures_create` (0x73df720) creates three persistent square textures, three slices
each, at 1024, 1536 and 2048 (handles at `+0x766e`, `+0x766c`, `+0x766a` of the shadow resource
object), and a fourth at 3072 (`+0x7668`) only when `g_gfx_settings+0x308b09` is set.

Each frame one of them is bound to the render-graph resource `sytx_dirlight_shadowmaps` (FNV-1a
0x4083c27b): the flag picks the 3072 texture, otherwise `DirShadowMapSize` does, 0x400 the 1024
texture, 0x600 the 1536 one and anything else the 2048 one. Three sites make that choice the same
way (`dir_shadow_select_a`..`_c`, at 0x7086c3c, 0x739aefc and 0x73e16d0; the last is where the
handle is bound to the graph resource). A fourth copy, `dir_shadow_texture_for_size` (0x73e09e0),
has no caller, jump, rip-relative reference or relocation.

`dir_shadow_declare_resources` (0x73e5070) declares the graph resource as 2048x2048x3, format 0x28
(`dir_shadow_map_width_init`, `_height_init`). That is only the descriptor: the resource resolves to
the bound persistent texture, and `dir_shadow_stage_draw` (0x73e3b00) sets its viewport from that
texture's own extent (u16 pair at `+0x1a` of its pool entry, 0x4561e0). The slice is `esi`, cascade
`esi % 3`, view `esi / 3`. Three more passes bind the same resource as a shader resource
(0x73e04e3, 0x73e17a3, 0x73e39e3).

So `DirShadowMapSize` decides the texture, the viewport, the size constant `[renderer+0x22e78]`
(which the per-frame shadow constants block carries to the shaders) and the caster cull ratio
below. A mod that lowers the map size must lower the value the game reads, at every reader,
not the declaration.

Not yet grounded: how the lighting shaders use the size constant (texel size for filtering is the
likely use); whether anything on the game thread reads the frame data's copy of the size.

## Cascades

`dir_shadow_cascade_setup` (0x70b30d0, called with the shadow setup state) stores
`min([+0x20], 3)` to `+0x24` (0x70b399b), the cascade count. The cascade loop in
`shadow_cascade_jobs` (0x734cd20) runs per view (`[renderer+0x1f6b8]`) and per cascade
(`[renderer+0x1f6b4]`, the `+0x24` above), and starts one caster culling and draw job per pair,
named `DirShadow` / `Shadowmap` (0x734ce98), with a 0x190-byte record per cascade. So
`DirShadowCascadeCap` is the number of sun shadow caster passes per frame: a lower cap drops the
farthest cascades and every draw in them. The game's own property allows 1..3.

`dir_shadow_cascades_fit` (0x70b7c30, called by the setup with the state, the camera, the sun's direction, a light record and two flag words) fits the cascades.
The code is read whole. In order:

1. `shadow_splits` 0x4d0010 divides the camera's range: slice i of n begins at a blend of the even step `near + (far - near) i / n` and the logarithmic one
   `near (far / near)^(i / n)`, by `+0x37dc` (0 even, 1 logarithmic). It ends where the next begins, the last at the camera's far plane.
2. With `+0x37ec` (the level's `DirShadowType`) clear, a slice gets a sphere: its centre is on the camera's axis, where a corner in front is as far away as one behind, at most the slice's
   far distance past its start; its radius reaches the farthest of the eight corners, rounded up to an even number and times the light record's `+0x3c`. The corners are taken from the
   inverse of the camera's view and projection at the slice's depths; those are applied twice, as a depth in clip space and then as a part of the way between the two corners.
   `shadow_sphere_view` 0x4d03e0 looks at the centre along the sun's rays from 5.25 radii away, without perspective; its depth covers 1.25 times that distance.
   The y axis is up, or -z for a sun steeper than 0.99. The projection is then moved so that the world's origin falls on a corner of a texel: the map's texels stay in place while the camera moves.
3. With it set, the map is warped (light space perspective): the axes are the sun's direction, the way across it and the camera's view, and the third; the bounds are those of the slice's
   corners and of the same corners moved towards the sun by `+0x37e0`. A perspective across the rays begins at (zn + sqrt(zn zf)) / sine, the sine between the sun and the view, at least 0.0001,
   so that what is near gets more of the map. Its y axis becomes the map's depth, 0 on the sun's side. No sphere is written then.
4. The records below are filled. The bias goes along the depth of the view: its z, or its y with a warped map.

What it leaves, all matrices for row vectors:

| where | what |
|---|---|
| `[+0x88]` + 0x40 i | projection, depth 0 to 1 |
| `[+0x88]` + 0x100 + 0x40 i | view, its depth less the bias `+0x37d8` |
| `[+0x88]` + 0x200 + 0x10 i | the light's position |
| `[+0x88]` + 0x240 / 0x250 / 0x268 | sun direction / split distances / flags |
| `[+0x98]` + 0x40 i | world to map coordinates (0 to 1, y down), transposed, without the bias |
| `[+0xb8]` + 0x40 i | its inverse, transposed |
| `+0x3820` + 0x10 i | sphere: centre and squared radius |
| `+0x3854` | distance of the camera's far corners |
| `+0x3cb0` + 0x190 i | caster view record: projection, view `+0x40`, light position `+0x100`, cull ratio `+0x114`, six planes `+0x130` |

`shadow_cascade_jobs` hands cascade i the sphere of cascade i - 1 (radius times 1 - `[renderer+0x22e74]` with the 3072 map), and zeros to the first;
casters inside it are taken not to be needed again. The setup also copies the first two spheres and the three map
matrices into the lighting constants.

`dir_shadow_stage_draw` clears its slice with `gfx_depth_target_clear` (0x480300, a draw with depth 1) and then draws the
cascade's lists. The slices persist, so a pass that neither clears nor draws keeps last frame's map.

Not yet grounded: which function drops the casters inside the given sphere, and how the lighting shaders treat a
missing cascade.

## Caster culling by size

`ShadowRatioCullingPixelCount` sets a minimum caster size per shadow map. The sun shadow setup
(0x70ba629) computes `count / DirShadowMapSize` (setup state `+0x73c4` over `+0x37e8`) and the spot
setup (0x70b616b) `count / SpotShadowMapSize` (`+0x73c4` over `+0x37f4`); a count of 0 or less gives
-1, no culling. The ratio goes into each shadow view's record at `+0x114`, the record the caster
jobs above receive. The default is 0, so retail areas cull nothing this way unless their level data
sets it.

`display_list_build` tests it per part: a caster part whose largest half-extent over the view's half
extent is not above the ratio gets no item (`culling.md`). Not yet grounded: the values the levels set.

## Distances

`DirShadowFar` is read at 0x734437d (`vaddss` with a camera term) and `DepthPrePassMaxDistance`
at 0x734488d and 0x7344d77. Neither is scaled anywhere a constant could reach; a mod would need
new code, so they have no lever.

## Spot shadow maps

`spot_shadow_declare_resources` (0x73e2f40) declares `sytx_spotlight_shadowmaps`: 1024x1024,
8 slices. As with the sun, the same sites pick a persistent texture from `SpotShadowMapSize`
(`[renderer+0x1d450]`: 0x200 the texture at `+0x7674`, 0x600 the one at `+0x7670`, anything
else the one at `+0x7672`).

## GPU time of the sun shadow pass

On the Linux port at the Aerial Garden measure spot (astrobot-linux plan 0001 step 2), the three
cascades in the 2048 texture take 2.9 ms per frame unmodded and 1.55 ms with
`ShadowRatioCullingPixelCount` 16 and the grass caster passes skipped. Half of the rest is one
depth-only vertex shader (`vs_70c651c06dbbf1ce`, 539 draws, 9.7 M vertices). Halving the render size
changes it by 7 %: the pass is bound by geometry, not by the map's texels.
