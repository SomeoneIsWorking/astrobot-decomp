# Render path

A render path is the set of stages that draws a view at one render level; `render_path_init` (0x7384f20) builds five. Its
stages are members at fixed offsets, its graph is at +0x110, and `render_path_execute` (0x70b12e0) runs a compiled list
of 83 stages, the same for all five levels: node = `[path+0x128]`, `[node+0x180]` the array of steps, `u32 [node+0x198]`
their count, `[step+8]..[step+0x10]` pairs of stage and index.

`render_graph_node_execute` (0x702dbe0) runs a step and puts a marker around it in the command buffer. The markers reach
the renderer (NOP packets, kinds 0x2c push and 0x30 pop, the name as the payload), so a pass in a capture is named by the
marker around it: `DeferredLighting_0` on the graphics queue, `ScreenSpaceShadow` on compute queue 64.

| stage | path offset | execute (vtable +0x50) |
|---|---|---|
| ResizeDepth | +0x7910 | |
| Ssao | +0x10a0 | |
| Ssr | +0x17b0 | |
| ScreenSpaceReflection | +0x7b58 | |
| ScreenSpaceShadow | +0x7c10 | `contact_shadow_execute` 0x73c3650 |
| Classification | +0x7b30 | 0x7474a90 |
| DeferredLighting | +0x860 | `deferred_lighting_execute` 0x73b43d0 |
| OpaqueForward | +0x920 | 0x7458ca0 |

A stage's node is `[stage+8]`: its name at node +0x20, a tree of ports at `[node+0x88]` keyed by the FNV-1a hash of the
port's name. The per-frame setup 0x7398e80 writes the scene's settings into the stages.

## Lighting

`deferred_lighting_execute` has two ways, chosen at `deferred_lighting_tiled_test` (0x73b4522) by byte +0x1e of the block
at `[stage+0xa0]`, which is `SceneParameter` +0x776 in the renderer's copy (renderer +0x1da98 + 0x1e):

- set: by tiles, four indirect dispatches over the lists `Classification` made. Reads the ports `in_sss0` and `in_sss1`,
  the images `ScreenSpaceShadow` writes.
- clear: `deferred_lighting_draw_full_screen` (0x7443210), one draw. It binds albedo, specular, normal, light, velocity,
  depth, reflection and the shadow maps, and not `in_sss0` or `in_sss1`.

`DeferredLighting` is the only stage besides `ScreenSpaceShadow` itself with a port for those images.

The executables `AstroBot-NonRT*` of the Linux install hold `jmp 0x73b4e19` at 0x73b4522: the lighting is always the
full-screen draw, the setting (1 in every block of a frame in Aerial Garden) has no effect, and nothing reads the contact
shadows. A captured frame agrees: `DeferredLighting_0` has no dispatch, and its shader binds neither image.

`deferred_lighting_execute` first writes two packets to the thread's compute context, a release at `[stage+0xa8]+0x38`
and a wait at +0x170; its graphics side releases +0x170 at the end.
