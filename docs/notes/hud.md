# HUD

The HUD is drawn by its own render pipeline (`GfxRenderPipelineHud.cpp`, `hud_pipeline_fn_a`,
`hud_pipeline_fn_b`) into a texture of its own (`hudTexture`), and the final output pass
(`GfxRenderStageFinalOutputVsPs`/`Cs`) samples it as `in_hud` and composites it over the scene
(`final_output_params_init`). Per the port's runtime notes the target is 3840x2160 RGBA16F.

UI assets include world-anchored ones: `nx_ui_marker_2d_arrow`, `nx_ui_marker_2d_icon`
(loaded at 0x68f6c86), `nx_ui_target_arrow`, `nx_ui_target_ring` (0x4753f20); other HUD
widgets: `EnergyGaugeHud`, `DispTimerHud`, `HudAlphaScale`, `HudFadeTime`, `ColorBlendHUD`.

Open: which pipeline draws each item (scene or HUD layer). The pipeline is table-driven, so the
string references stop at the stage level; a capture of the HUD target at the final output pass
answers it.
