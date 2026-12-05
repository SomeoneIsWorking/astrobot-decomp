# Foliage

Grass is drawn by script materials (`JsA_GrassSetup`, `JsA_GrassPrepassSetup`, `JsA_GrassShadowSetup`
in `jsm_jsa_grass*.cpp`) through the display lists `DisplayListGrass`, `DisplayListGrassDither` and
`DisplayList_Grass_WithCulling`, with culling data gathered by `GatherCullingData_DisplayList_Grass`
and `GatherCullingData_ZPrepassGrass` (names from the string table). The grass settings are reflected
properties loaded from the level data.

Not yet grounded: any global multiplier on grass density, draw distance or instance cull distance.
The strings hold no grass-specific scale; general candidates not yet traced are `DistanceScale`
with `EnableDistanceScale`, `DitherDistanceScale` and `FadeoutDistanceScale`. None of the render
settings in `g_gfx_settings` read so far is applied to grass. Until one is found there is no
foliage lever.
