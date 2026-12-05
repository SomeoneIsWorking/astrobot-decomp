# Shadows

## Directional (sun) shadow map

`dir_shadow_declare_resources` (0x73e5070) declares the render-graph texture
`sytx_dirlight_shadowmaps`: width and height 2048 (`dir_shadow_map_width_init` 0x73e5179,
`dir_shadow_map_height_init` 0x73e5196), 3 slices, 1 mip, format 0x28, when the stage is on
(`[this+0x11]`); otherwise a placeholder. Each size is a `{std::string, int}` parameter whose string
is empty here, so the int is the size.

`dir_shadow_stage_draw` (0x73e3b00) finds the texture by name hash (FNV-1a of
`sytx_dirlight_shadowmaps`, 0x4083c27b), binds slice `esi` as the depth target and sets the viewport
to `(0, 0, width, height)` of the texture itself (u16 pair at `+0x1a` of its pool entry, 0x4561e0).
The cascade index is `esi % 3`, the view `esi / 3`. So the rendered area follows the declared size.
Three more passes look the texture up by the same hash (0x73e04e3, 0x73e17a3, 0x73e39e3) and bind it
as a shader resource.

Not yet grounded: how the lighting shaders address the map (normalised coordinates or texel
offsets from a constant), and who reads `SceneParameter.DirShadowMapSize`.

## Scene parameters

`SceneParameter` is per-area data from the level (`scene_parameter_register` 0xc63f90 lists each
field's name and offset; `scene_parameter_ctor` 0x74058a0 sets the defaults). The shadow fields:

| field | offset | default |
|---|---|---|
| DirShadowType | +0xdc | |
| DirShadowMapSize | +0xe0 | 1536 (enum: 2048, 1536, 1024) |
| DirShadowFar | +0xe4 | |
| DirShadowSplitLogRatio | +0xf4 | |
| DirShadowCascadeBlendRatio | +0x104 | |
| SpotShadowMapSize | +0x110 | 1024 |
| DirShadowCascadeCap | +0x114 | 3 (range 1..3) |
| DepthPrePassMaxDistance | +0x124 | |
| ShadowRatioCullingPixelCount | +0x130 | 0 |

The declared texture stays 2048 whatever `DirShadowMapSize` says, and the viewport follows the
texture, so the property does not size the rendered area; its reader is not yet found.

## Spot shadow maps

`spot_shadow_declare_resources` (0x73e2f40) declares `sytx_spotlight_shadowmaps`: 1024x1024,
8 slices.
