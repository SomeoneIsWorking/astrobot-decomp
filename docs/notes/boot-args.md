# Boot arguments

The game reads its engine arguments from `/app0/args.txt`. The retail file holds:

```
-package -sequence product -mode product -odxBinary -perfDisplay false -debugDisplay false -debugInput false
```

`boot_parse_args` (0x6e65f20) walks `g_boot_args` (argc at +0xf8, argv at +0x100) with `strcmp`
against each option in turn and sets the boot state, logged as
`ProductNextSequence::EnterState %d -> %d`:

| option | effect | state |
|---|---|---|
| `-lvl <name>` | the next argument names the level to start; looked up in a table first (0x6e75af0, its string at entry +0x18), otherwise used as given; stored at `this+0x8a8` and at `g_play_session+0x38` | 7 |
| `-finalStage` | starts `final_stage` | 0xd |
| `-title` | the title screen | 3 |
| `-worldmap`, `-skipIntro` | the world map | 6 |
| `-showLogo` | the logos | 2 |
| `-intent <name>` | what the console passes when it starts an activity (0x6e75cb0): finds the level through the save and the level table | 7 |

The states are those of [level-flow.md](level-flow.md), which also says what follows. Without an option it is 2 or 3.

Other options in the executable's strings: `-room`, `-test`, `-automation`, `-debugSettings`,
`-debugHostRead`, `-forceBaseMode`, `-noResident`, `-viewer`.

Checked in the running game (AstroHybrid Linux, 2026-12-05): `-lvl underwater_aerial_garden`
appended to the retail line boots straight into Aerial Garden (`StartLevel aerial_garden` at 0:23
of game time, no menus). The `-lvl` name is the level's resource name (`LoadLevelResources: <name>`),
not the name `StartLevel` logs.
