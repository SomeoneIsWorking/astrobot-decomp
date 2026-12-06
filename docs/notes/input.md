# Controller and microphone input

What the game imports for input and pad output, where it calls each import, and the gameplay
behind it. Import names come from the NIDs in AstroHybrid's `AstroBot.registry.json` (the import
stubs sit at the end of the code segment, 0x74b6fb0 on); call sites are every `call rel32` to a
stub in `eboot.elf`.

## Imports

| library | functions | call sites |
|---|---|---|
| libScePad | `scePadInit`, `scePadOpen`, `scePadClose`, `scePadRead`, `scePadGetControllerInformation`, `scePadSetTiltCorrectionState`, `scePadSetVibration`, `scePadSetLightBar`, `scePadSetTriggerEffect`, `scePadGetTriggerEffectState` | `scePadRead` once (0xfe9813, `PsPadPpr.cpp`); `scePadSetTriggerEffect` 115 sites, `scePadGetTriggerEffectState` 96 sites across the gadgets |
| libSceAudioIn | `sceAudioInOpen`, `sceAudioInHqOpen`, `sceAudioInInput`, `sceAudioInClose`, `sceAudioInGetSilentState`, `sceAudioInIsPadEmbeddedMic` | the mic module 0x1011960..0x1012330, and the player's mic queries 0x66e66c0..0x66e69e0 |
| libSceAudioOut | `sceAudioOut2*` only (context, user, port, speaker info) | `os_ppr_audio_out.c`, 0xecc000..0xecf000 |
| libSceMouse | `sceMouseInit`, `sceMouseOpen`, `sceMouseRead` | 0x10a530c, 0x10a5331, 0x10a55ab |
| libSceUserService | `sceUserServiceGetAccessibilityTriggerEffect`, `...Vibration`, `...GetGamePresets` among ten | 0x2b7aa8, 0x2b7a7f, 0x2b79bc |

Not imported: libSceCamera, any VR library, `scePadResetOrientation`,
`scePadSetVibrationMode`, `scePadSetMotionSensorState`, a light bar read-back,
`sceNpTrophy2Unlock` (libSceNpTrophy2 is imported for context and handle calls only). The
executable's library names (its strings) list no camera or VR library either.

## Pad

`pad_open` (0xfe92f0) opens the user's pad (`scePadOpen(user, 0, 0, 0)`) and turns tilt
correction on (`scePadSetTiltCorrectionState(handle, 1)`); a failure only logs
`scePadSetTiltCorrectionState error 0x%08x`. `pad_poll_info` (0xfe93f0) reads
`scePadGetControllerInformation` for two fields only: `connected` (+0xc), logged as
`Controller %s for %s`, and the touch pad resolution (+0x4), kept at pad +0x300. The device
class and connection type are not read, so nothing branches on DualSense against other pads.

Trigger effects: the gadgets set an effect and read the state a DualSense reports for it
(`scePadGetTriggerEffectState`); the frog-glove punch waits on that state.

## Microphone

`mic_capture_thread` (0x1011960) opens a port with `sceAudioInHqOpen(user, 1, 0, 128, 48000, 2)`
or `sceAudioInOpen(user, 0, 0, 256, 16000, 1)` and loops on `sceAudioInInput` until a stop flag
(+0xd4) or a negative return. `mic_port_add` (0x1012650) creates a port record for a user;
`mic_port_find` (0x1012dc0) finds the user's record and returns null when there is none.

The player's queries, each through `mic_port_find` for the player's user:

| function | returns |
|---|---|
| `player_has_mic` (0x66e67f0) | a port record exists |
| `player_mic_muted` (0x66e66c0) | bit 0x4 of `sceAudioInGetSilentState`; 1 without a record |
| `player_mic_is_pad` (0x66e68b0) | `sceAudioInIsPadEmbeddedMic == 1`; 1 without a record |
| `player_mic_unusable` (0x66e69e0) | muted, or not the pad's own mic |

Every mic consumer read so far runs the same test before reading the level: with a port record,
a word at player input +0xac whose bit 31 is clear, and the mic muted or not the pad's own mic,
it feeds 1.0 (full blowing) into its input average instead of the mic level. Otherwise it feeds
`max(0, (level - InputMinLevel) / (1 - InputMinLevel))`. Elsewhere the same word is read as a
button bitmask (0x66f5a88, `bt` with a configured button index); bit 31 of a pad's buttons is the
intercepted flag.

| consumer | class | test at |
|---|---|---|
| `mic_blower_trigger` | `MicBlowerTrigger` (level object `mic_blower_trigger`) | 0x4b75dce |
| `construction_mic_blower` | `ConstructionMicBlower` (PS5 Builder) | 0x28114d8 |
| PS5 Builder GPU | `PriConstructionGpuProp.cpp` | 0x2d54f87 |
| `MicTrigger` | level trigger `micTrigger` | 0x63d8bf5 |
| ball rolling windmill | `PriBallRollingGimmicks.cpp` `WindMillRift` | 0x5278dea, 0x527a369 |
| `BondController` | muted state only (1.0 when muted) | 0x5921230 |

Placed `mic_blower_trigger` objects in the shipped levels (level data, `OneShotByMicTrigger`
true, threshold 0.6 over 15 samples): `mini_astro_clock_tower` (soap bubble area),
`mini_giants_garden` (sublevel `level_mic`, dandelions), `time_stopper_ghost_world`
(`sub_area_mic`), `light_gadget_graveyard` (castle interior `mic_platform1`, pinwheels),
`hero_kratos` (`breakable_pillar_Special|mic`). `ps5_builder_gpu` has the `EventFlagGpuBlow` step.

This build (`contentVersion` 01.019.000) has no Mic support option. The text table carries
"Mic support: Change mic input operation to button operation." (`options_acc_mic_title`,
`options_acc_mic_exp_01`), beside hold, double-push, time-limit and photo-mode texts that are also
unused. The settings menu is the level `ui_setting`, and its only accessibility items are
`ui_selectable_list_item_gyro`, `_visual_support`, `_camera_shake` and `_camera_reset`. The
executable's only option keys are `gyro_enable`, `visual_support_enable`,
`camera_shake_reduction_enable` and `camera_reset_enable`. No capability check hides a mic entry;
there is none to hide.

With the AstroHybrid install's libSceAudioIn, the unusable-mic path is the one taken.
`sceAudioInHqOpen` (prx 0x1a740) takes the game's arguments (48000 Hz, grain 128, type 1,
index 0) and returns a port even when `SDL_OpenAudioDevice` fails. `sceAudioInGetSilentState`
(0x19ee0) returns 1 without a device and 0 with one, never bit 0x4, so the game's muted query is 0.
`sceAudioInIsPadEmbeddedMic` (0x1ad00) returns 0 for an open port. So `player_mic_unusable` is 1,
and each consumer feeds 1.0 while the +0xac bit 31 is clear.

## Motion

Tilt correction is on from `pad_open`; the game imports no orientation reset and resets its own
("MOTION SENSOR FUNCTION RESET", `ps5_builder_gyro_reset`). The gyro calibration prompt is off in
the data (`prein.xml` `GamePad/Gyro/CalibrationInput` None). Gadget control types offering gyro:
`HubBotGroupActionLiftControlType::kGyro` (every placed hub lift, `ControlType` 2),
`SpringControlType`, `JumpingFlashControlType`, `JetpackControlType`, `PogoStickControlType`,
`BigHandStrongmanDoorInputType`, `LocoRocoPlayerInputType`. The accessibility option "Controller
Tilt Assist: Replaces the motion sensor function with the left stick." (`options_acc_gyro_title`)
covers them; its code path is not traced. Accelerometer shake (`Shake`, `AccelThreshold`) belongs
to ball rolling, which no shipped level places.

## Touch pad

Touch gestures live in `TouchGesture.cpp` (0xfe2c00..0xfe5100). Touch control types:
`BallRollingControlType::kTouchpad` (not placed in a shipped level),
`LocoRocoPlayerInputType::kTouchpad` (not set in `hero_locoroco`'s level data; the code default is
not read), `GyroCalibrationInputType::kTouchpadClick` (calibration is off). No shipped level
object sets a touch control type.

## Open

- What writes player input +0xac, which decides whether an unusable mic feeds full input.
- The code paths of the Mic support and Controller Tilt Assist options.
- `LocoRocoPlayerInputType`'s default and the consumers of `TouchGesture`.
- The port types the game passes to `sceAudioOut2PortCreate` (0x100 at five sites, a variable at
  0xecea77).
