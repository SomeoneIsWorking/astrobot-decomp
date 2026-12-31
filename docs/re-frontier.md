# Astro Bot RE frontier

## AB-00: Identify the build
- status: grounded
- evidence: `eboot.elf` SHA-1 `95bcbf0b…` (docs/prior-art.md); the Linux relink's +0x400000 offset checked on four string references.

## AB-01: Start a level directly
- status: grounded
- deps: AB-00
- evidence: `boot_parse_args` reads `-lvl <name>` (docs/notes/boot-args.md); in the running game `-lvl underwater_aerial_garden` boots into Aerial Garden.

## AB-02: Dynamic resolution levels
- status: grounded
- deps: AB-00
- evidence: the controller's step, base and clamp, and each level's render size from the eleven inlined lookup arrays (docs/notes/drs.md); rewriting them moves the G-buffer to 1280x720 in the running game.
- gap: where `drs_min_step` gets its floor; what `drs_width_ratio`'s output (`+0x7be8`) drives; whether the tiled-lighting shaders also derive the grid from the render size.

## AB-03: Function boundaries
- status: partial
- evidence: entries come from a frame-pointer prologue scan (tools/ghidra/DecompileAt.java) on an un-analysed import.
- gap: a full Ghidra analysis of `eboot.elf`, so entries and calling conventions are confirmed.

## AB-04: Level-of-detail bias
- status: partial
- deps: AB-00
- evidence: `lod_select` and its two bias settings in `g_gfx_settings`, zeroed by `gfx_settings_ctor` and written again only by a debug command; which of the three LOD choices in `model_lod_job_b` each bias reaches, and the running maximum ratio both jobs store (docs/notes/lod.md).
- gap: the unit of the screen ratio and the models' threshold values; which passes `model_lod_job_a` and `_b` feed; what `lod_ratio_max_read` decides from the running maximum; the effect in the running game.

## AB-05: Directional shadow map size
- status: partial
- deps: AB-00
- evidence: the three persistent sun shadow textures, the four readers of the renderer's `DirShadowMapSize` (three texture choices, the size constant) and the stage viewport taken from the bound texture (docs/notes/shadows.md).
- gap: how the lighting shaders use the size constant; whether the game thread reads the frame data's copy of the size; the effect in the running game.

## AB-06: Shadow cascades and caster culling
- status: partial
- deps: AB-05
- evidence: `DirShadowCascadeCap` clamped into the shadow setup state, the cascade count `min(cap, 3)` and one caster job per view and cascade; `ShadowRatioCullingPixelCount` over the map size as each shadow view's cull ratio, tested per part in `display_list_build` (docs/notes/shadows.md, docs/notes/culling.md).
- gap: how the cascade splits change with fewer cascades and how the lighting shaders treat a missing one; per-area values in the level data; the draw counts in the running game.

## AB-07: Foliage passes and density
- status: partial
- deps: AB-06
- evidence: the grass buckets and their pass jobs (`pass_job_init`), the three grass sun shadow pass job blocks and where each resumes; the display list layout, its walk (`display_list_draw_items`, merging consecutive items into instanced draws whose arrays are indexed by item position) and the two grass call sites, traced at run time; statically, the draw requests per bucket, the per-frame list build into a bump allocator and its per-instance cull point, and the registry the stages read; at run time, every pass job's build (sun shadows included) through `display_list_build` with its bucket hash in the caller's frame, model instances shared by all passes, and the one canopy in the grass buckets filed as a `JsA_Grass1` material (docs/notes/foliage.md).
- gap: where a material's `grassMaterialId` value lives (the game does not use it to file or cull; nothing in the build tells a canopy from grass); the GPU-culling branch of the grass sites; whether anything counts the shadow jobs per cascade.

## AB-08: Main view small-part culling
- status: partial
- deps: AB-07
- evidence: `display_list_build`'s per-instance tests (world size, callback, sphere, frustum) and per-part screen ratio test; the renderer constructor leaves the main, depth prepass and six cubemap views' screen ratio at -1, so only shadow views cull by screen size (docs/notes/culling.md).
- gap: whether the prepass projection matches the main view's; the draw counts and popping with a ratio set in the running game.

## AB-10: Main view draw distance
- status: partial
- deps: AB-08
- evidence: `display_list_build`'s view sphere test drops an instance whose bounds box lies wholly beyond the view's radius (`+0x110`) from the camera; the renderer constructor gives the camera views radius 0 (off) and nothing else writes it; `DepthPrePassMaxDistance` only shortens the prepass far plane and LOD mode 1 only picks a level (docs/notes/culling.md).
- gap: the draw counts and the far edge with a radius set in the running game; which buckets of the main view clear request flag bit 0 and so ignore the radius.

## AB-09: Controller and microphone input
- status: partial
- deps: AB-00
- evidence: every input and pad-output import named from its NID with its call sites; `pad_open` and `pad_poll_info` read only `connected` and the touch pad resolution from the controller information; the mic module, the player's mic queries and six consumers that feed full input when the mic is muted or not the pad's own; the shipped levels' `mic_blower_trigger` objects and control-type values; the settings menu's items and option keys (no Mic support option in 01.019; Controller Tilt Assist is `gyro_enable`); the install's AudioIn answers, which take the unusable-mic path (docs/notes/input.md).
- gap: what writes player input +0xac; the Tilt Assist code path; `LocoRocoPlayerInputType`'s default; the consumers of `TouchGesture`; a mic blower observed in the running game.

## AB-11: Options menu
- status: partial
- deps: AB-00
- evidence: the menu's level data, the function that ties rows to the player's save, the row, list and scroller functions, and the layouts they read (docs/notes/options-menu.md).
- gap: a page added to the level seen in the running game; the save record's layout beyond four values.

## AB-12: Sound engine
- status: partial
- deps: AB-00
- evidence: the 32 categories with their names and what the shipped banks put in each, how a category's gain is made up, who sets which slot, the types of the output ports and what each grain hands to them (docs/notes/sound.md).
- gap: no category of speech was found; the duckers' requests; the scripts' opcodes beside 0xd5 and 0xd6.

## AB-13: Title, map, levels and checkpoints
- status: partial
- deps: AB-01
- evidence: the sequence's coroutine, its state table with the ways between the states, the respawn manager from the request to the restore, the unused checkpoint file with its record kinds, and which event writes what to the save (docs/notes/level-flow.md); the save after a `-lvl` start seen in a run, its fields in five saves.
- gap: states 0x12, 0x16 and 0x18; a checkpoint restored after a fresh start seen in the running game, with the objects whose own state the file leaves out.
