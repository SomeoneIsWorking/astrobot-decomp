# Particle effects

An effect is a file `data/prein/effects/gfx/<name>.jpx` of a statically linked particle library; its parts each have a material
of the game's.

- `effect_load` loads a file. It keeps a context {material folder, -, begin, end, capacity} on its stack, with the address in the program's
  last thread-local word (`fs:-8`), while the library reads the file.
- For each part the library calls `effect_material_create(context, part)`: a 0x100 byte material at part +0x28, read by
  0x74b2400 and appended to the context's list.
- `effect_pass_draw(pass, entries, count)` is the library's draw callback. An entry has 0xd0 bytes: part +0x60, emitter +0x68
  (lights, null for none), position +0x80, the effect's data +0xc0 with its view mask at +0x80. It queues each part with
  `effect_part_queue`, and passes over those with stage 0.

## Stages

Material +0x5c, a byte, names the pass a part is drawn in; +0x5d is written by nothing.

| value | stage |
|---|---|
| 0 | not drawn |
| 1 | Transparent |
| 2 | TransparentBeforeCapture |
| 3 | TransparentHalfResolution: the pass `JsParticleHalfResolution`, at half width and height, joined with the picture by a last draw |
| 5 | TransparentWaterSurface |
| 7 | Distortion |
| 8 | Opaque |

219 of the 409 effects loaded with Aerial Garden have a part at half size, shots and marks among them (`enemy_spitter_bullet_*`,
`goal_minigame_target_fx`). At the start of the garden's path the pass has 70 draws: the first and the last are its own steps, the
other 68 are

| draws | effect | what it is |
|---|---|---|
| 16 | `aerial_garden_fog_wind` | drifting mist |
| 14 | `controller_ship_jet`, `controller_ship_jet_boost`, `controller_ship_wing_trail`, `controller_ship_wing_scratch` | the ship's jets and wing trails |
| 12 | `enemy_ground_sand_run_01` | sand behind running enemies |
| 12 | `speedrun_ice_waterfall_01`, `speedrun_ice_waterfall_land_01` | falling and landing water |
| 11 | `aerial_garden_wind` | streaks of wind |
| 3 | `enemy_electric_electricity_idle_01` | sparks of the electric enemies |

The level places the wind and the mist in its layer `bg_effect`.
