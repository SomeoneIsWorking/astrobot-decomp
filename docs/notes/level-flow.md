# Title, map, levels, checkpoints and the save

How the game gets from the boot to a level, back to a checkpoint after a death, and what reaches the save. Read from the
disassembly of `eboot.elf` (addresses are its virtual addresses); what was also seen in a run says so.

## The sequence

`ProductNextSequence` (vtable 0x8d16ac8, 0xa70 bytes) is one object with a coroutine of its own. Slot +0xe0 is the
coroutine's body, `boot_parse_args` (0x6e65f20); slot +0xe8 (0x6e65720) gives the frame back and returns false when the wait
should end. The body sets the first state, reads the boot arguments and then calls `sequence_update` (0x6e67260) once a
frame for ever. Inside a state the update waits by calling slot +0xe8 in a loop, so one call can last many frames.

| field | what |
|---|---|
| +0x820 .. +0x840 | five app contexts: the one played, +0x828 the map's, +0x830 and +0x838 preloaded levels, +0x840 the pause menu's |
| +0x878 | state |
| +0x87c | state to go to next, for the states that take it from outside |
| +0x888 | level being entered |
| +0x8a8 | level chosen next (string at +0x8b0, length +0x8c0) |

An app context has the level it runs at +0xf40 and the one asked for at +0xf68; +0x530 is its loading state (4 and 5: loaded).

| state | what | goes to |
|---|---|---|
| 2 | logos | 3 |
| 3 | title; logs `Playing: %s, Continue: %s` | 4 or the state chosen |
| 4 | leaving the title | 5 |
| 5 | first load after the title | 0x11 or a level |
| 6 | world map | 8, 0xd, 0x11, 6 |
| 7, 9 | `sequence_enter_level` | 6, 0xa, 0xc, 0xd |
| 8 | flight from the map to a level | 7 |
| 0xa | main level | 0xb, 0xd, 0xf, 0x11, 0x15, 0x16, 0x17 |
| 0xb | main level to hub (`UpdateMainToHub`) | 0xc |
| 0xc | hub | 0xd, 0x11 |
| 0xd | final stage | the state chosen |
| 0xe | another level out of the pause menu | 8 |
| 0xf | main level to main level (`UpdateMainToMain`) | 6, 0xa |
| 0x11 | opens the pause menu over the state it came from, which it keeps in +0x87c (5, 6, 0xa or 0xc) | 0x10 |
| 0x10 | pause menu open | 0x12, 0x13 |
| 0x12 | the pause menu closes | the state in +0x87c |
| 0x13 | carries out the pause menu's answer (`g_play_session`+0x3d8) | 3, 6, 7, 0xe |
| 0x14, 0x15, 0x17 | ways back into a main level; one of them is `UpdateSecretExit` | 0xa |
| 0x16 | the `collectible_viewer` level, from the main level when `g_play_session`+0x171 is set | 0xa, 0xd |
| 0x18 | never entered | 3 |

The pause menu is a level of its own in the context at +0x840: `pause_menu`, `pause_menu_hub`, `pause_menu_simple` or
`pause_menu_cinematics`. Which of 0x14, 0x15 and 0x17 is the secret exit is not settled.

`pause_menu_input` (0x4c493b0) takes the buttons; the entry chosen is at +0x9e8 of the menu (0 resume, 1 and 2 restart and leave,
3 title). `pause_menu_answer` (0x4c4a950) carries it out through `g_play_session`+0x3d8. An entry with the flag +0x48f has to be
held, and so has the title's button: the gauge at +0x128 of the entry has +0x970 how full it is, +0x974 held in this frame,
+0x976 full. Its settings `Hold` (0x68ed2c0) give 0.7 s, or 5 s where +0x978 of the gauge is set, and `prein.xml` changes neither.
In the running game a press of 1.2 s on "Leave planet" did nothing (2026-12-31), so which of the two counts there is open.

`sequence_enter_level` (0x6e771b0) compares the next level with the map's name (state 6) and the final stages' (0xd),
otherwise copies it to +0x888 and to `g_play_session`+0x10, clears the session's fields and picks the hub (0xc) for level
type 7 and 8 or the main level (0xa). The map (6, 8, 7) and `-lvl` (7) meet here.

A level can also be asked for by the console (the PS5's activity cards) or by `-intent`. `sequence_activity_start`
(0x6e75cb0) checks the request (the first user's save, the level table's activities, the installed chunks, and that the
title has been passed: +0x948 and `g_play_session`+0x4b1) and puts it in the queue at +0x950; `sequence_activity_take`
(0x6e766e0) makes the first one the next level (+0x8a8) and forgets the rest.

`start_level` (0x6e79450) starts it: it writes `PlayingLevelId` to the save and asks for a save, except for level type 0xa
or without a user. A hidden run of 2026-12-31 with `-lvl underwater_aerial_garden` shows the save written right after
`StartLevel aerial_garden`.

Four steps of `sequence_update` beside these:

- `sequence_flight_start` (0x6e780e0), from the map (6) and from the pause menu (0xe): loads the level `transition_next`, the
  ship's flight, into the context at +0x838, waits for it and enters it.
- `sequence_visit_begin` (0x6e779c0), leaving the title (3) and in 0x13: for `hub_crashsite` and `symbol_challenge_all` it empties the list at
  `g_play_session`+0x3f0.
- 0x6e7b650, at the head of most states: a developers' input (code 0xa) shows one context alone, kept at +0xa68.
- 0x6e7c490, mostly as the pause menu closes (0x12): sets the targets of the two fades at +0x720 and +0x780, below 0 for "leave it".

The title's Continue starts the map whatever `PlayingLevelId` says: every play log with a level under way reads
`Playing: <level>, Continue: worldmap`; only a save without a level reads `Continue: intro`.

## Checkpoints

`RespawnManager` is `g_main`+0xf8.

| field | what |
|---|---|
| +0x18 | state: 0 while the player plays, 1 to 6 on the way back after a death; `respawn_set_state` |
| +0xc0 | handle of the last checkpoint's marker, empty for one without a marker (logged as `(runtime)`) |
| +0xd0 | its place, 4x4 |
| +0x110 | id of the marker to come back to, only for a restore from outside; 0 again once it was looked up |
| +0x114 | the same for the active `GameMode` |
| +0x118 | a restore is running; requests are declined |
| +0x119 | a checkpoint is asked for |

**The empty room.** While a level loads, `app_context_enter` (0x671e490) already puts its document (+0x8 of the room's
objects) in place and the room is started: `Level has started:` is logged without a name, and a checkpoint is taken at
(0, 0, 0). Seen in the running game on 2026-12-31, 4 s before `Level has started: spin_drill_natural_cave`. The name of the
document (+0x50) is empty until the level is in; that tells the two apart. +0xfcc of the context does not: it is set for
one frame only (0x671d82b). Document +0x2ee and room +0x510 say that something still loads (0x671a920, 0xd4f620).

**Markers.** A checkpoint is an object `respawn_marker`. The level's `.lvx` files under `data/prein/levels/<resource name>/`
are XML and name each with its `Uuid`, `Trigger` and `Locator`; the id of an object at run time is the FNV-1a of that
`Uuid` in capitals. The room's objects hold two
maps by that id: +0x1f0 gives the handle of the living object, +0x448 what the level's file says of it (seen in the running
game on 2026-12-31, 2874 and 593 entries in `spin_drill_natural_cave`). An object has its own handle at +0x110.

When the player comes into a level (0x64542c0) and neither +0x110 nor +0x118 is set, he asks for a checkpoint at his start
marker. So a level's first checkpoint is always its start.

**The states of the way back.** Each has an enter and an update function, set up in 0x644a940.

| state | on entering | goes on when |
|---|---|---|
| 0 | | a player's slot +0x308 asks for it: to 1 |
| 1 | 0x644dd20: context +0xfc8 cleared, the wipe shuts, picture and sound fade | 0x644e150: the wipe is shut and nothing loads (the room's objects have +0x37 set meanwhile) |
| 2 | 0x644e2c0: slot +0x2e0 of every player | 0x644e630: a time of the respawn settings is over |
| 3 | 0x644e7f0: with a marker in +0x110 tells that of +0xc0; asks for the room's reset | `respawn_restore` |
| 4 | | 0x644ea30: every `respawn_marker` is ready |
| 5 | 0x5c30ec0 | a time is over |
| 6 | `respawn_arrival_enter` (0x644f230): marker and place, by the id at +0x110 if there is one; slot +0x2e8 of every player that is out; the game mode of +0x114; then the wipe opens and picture (context +0x334) and sound (+0x4c0) come back | `respawn_arrival_update` (0x644fac0): once the wipe is done, +0x118 is cleared and state 0 follows |

`checkpoint_restore` enters at 3, so whoever calls it while the player plays gets no wipe and leaves the players in.

**The room's reset** is the app context's +0xd10: 0 done, 1 asked, 2 running (`m_ResetState` in the asserts, updated in
0x105bc70). State 3 asks for it. `checkpoint_restore` does nothing while it is not 0, and it did not end while `respawn_restore`
was held back (seen in the running game on 2026-12-31: 2 for 50 s, with only the sky drawn). So a checkpoint from outside has
to be in place before state 3. State 3 reads it from where `checkpoint_store_level` puts it, which is what
`checkpoint_apply_music` and `checkpoint_apply_objects` fill; state 6 takes marker, game mode and place from the manager's
+0x110, +0x114 and +0xd0, and +0x118 keeps other checkpoints out until it is over. With these set while the player plays, state
1 can be entered as by a death.

1. Something asks with `checkpoint_request` (0x644cdc0), 14 callers. One is `pickup_checkpoint` (0x575d410): a found bot or
   piece asks at its own place when its property `EnableRegisterRespawnTransform` is set, otherwise again at the last
   checkpoint when `EnableReactivationOfLastCheckPoint` is set (the default).
2. `respawn_update` (0x644bd60) sees the request and calls `checkpoint_activate` (0x644bed0), which logs
   `ActivateCheckPoint: name (place) (level)` and
   - keeps the level's state in memory with `checkpoint_store_level` (0x66d9560): the music requests, the sound engine's numbers
     and switches, which objects are gone, and each object's own state (object vtable +0x1e8);
   - keeps the player's progress (0x5fc1bf0);
   - banks the coins picked up since the last one and saves (`save_set_coins`, 0x4d34a90).
3. After a death `respawn_restore` (0x644c8f0) runs in state 3 of the manager: it waits until the room can be reset, puts the
   player's progress back, then the level (0x66d96d0), drops the coins not banked, and goes to state 4. Every object restores
   itself (object vtable +0x238). In a play log this is `SubLevelLocator ..., restore to 6 (current: 7)`.

Of the 2168 object vtables, 521 have a store of their own (197 functions) and 462 a restore (235 functions).

## A checkpoint on file

The retail executable still has the developers' way to write a checkpoint to a text file and to start from it. Nothing in the
retail game reaches it: its callers are debug keys, commands, a developer's web page and a share function.

`checkpoint_write_file` (0x11da960, object and path) stores the level as a checkpoint does and writes

```
Level <level> <checkpoint> <marker id> <x> <y> <z> <facing x> <facing z>
<kind> <uuid> <type> <name>
```

with tabs between the fields; ids are eight hex digits. The kinds of a record:

| kind | what | gathered by | put back |
|---|---|---|---|
| `B`, `V` | a music request (JSON), a music variable | 0x17a53e0 | yes |
| `N`, `S` | a number and a switch of the sound engine | 0x1017560 | no |
| `D` | an object that is gone | 0xd4db70 | yes |
| `R` | an object that was made while playing or is marked for the reset | 0xd4db70 | yes |
| `L` | a flagged part of the `R` object before it | 0xd4db70 | yes |
| `M` | the active `GameMode` (class 0x5792e860, +0x608 set) | 0x11da960 | as +0x2c of the arguments |
| `A`, `v` | an object with its values; also `V` with an id. Only read, never written | | yes |

`checkpoint_read_file` (0x11dd240) reads it. When another level runs it starts the right one (0x671e2c0) and puts the
checkpoint back by a callback once it is loaded.

`checkpoint_restore` (0x11dde20, the parsed arguments) puts it back into the level that runs. It returns 0 and does nothing
while the context is loading (+0xfcc, +0xd10) or the room is not started (+0x31). Otherwise it puts back the music and the
object records, writes marker id and place into the respawn manager, sets +0x118 and takes the manager to state 3: from
there it is the way back after a death.

The arguments: records of 0x38 bytes in a vector at +0x0, the facing at +0x20, marker id +0x28, the `GameMode` +0x2c, place +0x30.
The facing is (-x, z) of the third row of the place; the game builds the place from it and keeps the direction on the ground only.

**What the file does not hold:** the objects' own states of step 2 above, and the player's progress. After a fresh start an
object restores what it had when the level loaded.

## The save

One block of 2 MB through `sceSaveDataSetupMemory2`, `Get` and `Set` (0x10a3ff0, 0x10a44c0, 0x10a4730). It holds XML text:
`User1` to `User3`, each with `Common`, `Progress`, `Customization`, `Hub`, `Level`, `World`, `ShipPiece`, `Symbol`, `Bot`,
`Blueprint` and more, and one `Common` with the settings. Checked in five saves.

| when | what is written |
|---|---|
| a level starts | `PlayingLevelId` |
| the map picks a level (states 6 and 8) | `LastEnteredLevelId` |
| a bot is rescued (`save_bot_rescued`, 0x17f7640) | its `IsRescued`, at once |
| a piece is found (0x604f790, five kinds) | its `IsGot`, at once |
| a checkpoint | `NumCoin` |
| a level is finished (0x4d27d00) | `IsCleared` and what it unlocks |

`save_request` (0x4d34370) writes at once: `save_section_request` turns each of the user's two sections into text and hands it
to the save memory's own `save_memory_set`, which returns when `sceSaveDataSetSaveDataMemory2` has. There is no queue. A
checkpoint asks for a save only when coins were picked up since the last one.

Of a level under way there is nothing else: no checkpoint, no place, no state of the level. `IsEverEntered` and the other
fields of a level are written by the map's functions.

`save_bot_rescued` also adds the bot to the list at `g_play_session`+0x3e8, the bots of this visit. That list is in memory only.

### What the map puts right

At every start of the map `map_agree_with_save` (0x6c32900, "SetConsistentToSaveData") brings the levels' records into line with
each other. It goes by the save and two fields of the session: the level before (`g_play_session`+0x38, written by `start_level`)
and the mark of a secret exit just found (+0x408, cleared by `sequence_enter_level`). A level's entry in the level table has its galaxy
at +0x0, its type at +0x4 and the levels leading to it at +0x160.

- `map_lock_secret_level` (0x6c3a120), for each level of the lost galaxy (6): unlocked, but none of the levels leading to it cleared, and
  the whole record goes back to its defaults (`save_level_reset`, 0x4d36450). Otherwise `IsUnlockSequenceOnMapPlayed` becomes true.
- When the level before is in none of the galaxies 1 to 9: a boss level loses its silhouette and a hero level is unlocked once a level
  leading to it is cleared; a secret level of galaxies 1 to 5 whose leading levels are all cleared is locked, so that its unlocking plays.

`secret_exit_found` (0x4d61580) marks the level cleared, unlocks the one behind the exit and sets +0x408, so a save made in play has
nothing to lock. One edited to unlock such a level alone loses that level's record at the next map.
