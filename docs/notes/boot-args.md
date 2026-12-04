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
| `-lvl <name>` | the next argument names the level to start; looked up in a table first (0x6e79af0, its string at entry +0x18), otherwise used as given; stored at `this+0x8a8` and at `(*0xf27bb50)+0x38` | 7 |
| `-finalStage` | starts `final_stage` | 0xd |
| `-title` | the title screen | 3 |
| `-skipIntro` | | 6 |
| `-worldmap`, `-showLogo` | checked in the same chain; effect not yet read | |

Other options in the executable's strings: `-room`, `-test`, `-automation`, `-debugSettings`,
`-debugHostRead`, `-forceBaseMode`, `-noResident`, `-viewer`, `-intent`.

Checked in the running game (AstroHybrid Linux, 2026-12-05): `-lvl underwater_aerial_garden`
appended to the retail line boots straight into Aerial Garden (`StartLevel aerial_garden` at 0:23
of game time, no menus). The `-lvl` name is the level's resource name (`LoadLevelResources: <name>`),
not the name `StartLevel` logs.
