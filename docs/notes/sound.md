# Sound

The game mixes its sound in its own engine ("sndz", 0xe00000 to 0xecffff) and hands the result to `sceAudioOut2`. Static
reading of the code and of the 11,672 shipped banks (`data/prein/sound`, `data/prein/haptics`, `.szd`), 2026-12-30.

## Categories

Every voice may belong to one of 32 categories. A bank names it in a `CT` block (`43 54 04 00`, then the category in a byte);
the names are in `Next Gen/pri_category.szd`, whose list starts at category 1.

| category | name | what is in it |
|---|---|---|
| 1, 2, 3, 4 | player, bot, enemy, object | effects and voices of each |
| 5, 6 | ui, big_moment | |
| 7 | for_duck | nine jingles |
| 8 | cinematics | cutscenes, their music (two banks) included |
| 9, 13 | boss_b, boss | |
| 10 | bgm | the levels' music, 155 banks |
| 11, 12 | amb, wildlife | |
| 14, 15, 16 | gadget, plant, ps5_construction | |
| 17 | for_duck_2 | music of the time stop, two banks |
| 18 to 23 | vip_bot, congtroller_ship, test, bot_stream, npc_chara, enemy_big | |
| 24 | bgm_second | no bank |
| 30 | Haptics | 988 of the 1,033 vibration banks; 29 name none, 16 are in 1, 4 and 10 |

Voices of characters (`_vo`) are spread over the categories of who speaks; there is no category of speech.

`sndz_faders_init` 0xe7c540, then `sndz_engine_init` 0xe80310, start the engine from a config (counts at +0x80, +0x9c,
+0xa0, +0xa4, +0xb8) and an arena; `g_sndz_engine` 0xeecbae0 is 0 before. `sndz_category_param_fade` 0xe896a0 fades a slot's
parameter (2 is the gain) from where it is, `sndz_category_pause` 0xe89840 pauses or resumes and sets the gain unless it is
below 0, `sndz_fader_update` 0xe7e770 steps a fader's running fades, `sndz_category_state` 0xe89a80 reads the result.

A category's gain is the product of its two slots, its pause fade and its mute fade, then of the duckers that target it.

| object | fields |
|---|---|
| engine | category n at n * 0x1138; eight duckers of 0x128 at +0x22d70, eight more by id 0x400 at +0x236b0 |
| category | +0x670 name, +0x770 lock and +0x778 fader of slot 0, +0xdd8 and +0xde0 of slot 1, +0x1770 voices, +0x1778 pause gain, +0x1780 mute gain (+4 their speeds) |
| fader | +0x48 set bits of 0xa0 parameters, +0xac their values; running fades in a list |

The sound events of the game's code work on slot 0. Slot 1 belongs to the scripts in the banks: opcode 0xd5
(`SET_CATEGO_PARAM`, 0xe9ba20) and 0xd6 (0xe9bb30, pause and gain). `gameplay_TV_pad` and `gameplay_Headphone` of
`pri_category` use 0xd6 to give every category its level for the output in use.

## Output

| port | type |
|---|---|
| main | 0 |
| voice, one a player | 2 |
| controller speaker, one a player | 3 |
| controller vibration, one a player | 6 |
| two single ones | 1, 5 |
| objects, one channel each | 0x100 |

0xece8e0 makes the ports with a fixed place (its argument 0 to 0x13 picks the type); 0xeccff1, 0xecd094, 0xecd6cc, 0xece030
and 0xece160 make those of the objects.

All five calls of `sceAudioOut2PortSetAttributes` (0xeccc48, 0xeccdf3, 0xecce65, 0xecd4a2, 0xecdbd1) pass the grain's samples
(attribute 0) and one gain per channel (attribute 1) together. An attribute is an id, a pointer and a size, 0x18 bytes. The
game does not import the older `sceAudioOutOutput`.
