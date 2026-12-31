# Model files

A level's models are files `data/prein/<folder>/gfx/<model>.jxm`, and each lies in exactly one folder
(1,086 loaded models of Aerial Garden checked):

| folder | what is in it |
|---|---|
| `bg` | scenery: rocks, moss, plants, panels, fallen leaves, far backgrounds |
| `common` | what the player uses or picks up: `coin`, `treasure_box_*`, `puzzle_piece`, `powerup_*`, ladders, ropes, `soccerball`, `goal_base` |
| `characters` | Astro, bots, enemies (`enemy_*`) and all animals (`wildlife_*`), the unreachable `wildlife_flamingo_far_bg` among them |
| `effects`, `ui` | meshes of effects and of the interface |

A few models in `bg` are used by the player all the same: `artifact_*`, `headbuttboard*`, `secret_room*`, `sound_outro*`,
`water_garden_goal*` and `water_garden_jump*`. Names that end in `_far_bg` are backgrounds in any folder.

## From an instance to its file

A `ModelInstance` (`DrawRequest` +8) lies inside an object of the level with the vtable `vtable_model_holder`:

| field | |
|---|---|
| holder +0x28 | the instance's address |
| holder +0x40 | the definition |
| definition +0x38 | pointer to the text of the file's path |

The instance starts 0x280 to 0x3e0 bytes after its holder, in steps of 0x20. In a capture of Aerial Garden 3,318 of 3,318
held instances lead to the path of their own model. 273 instances have no holder: the prototypes of the loaded models, and
some of the level's geometry.

Nothing in a holder tells what its model is a piece of. In the same kind of capture 6,679 holders of models were looked at up to
+0x2c0: no field points to another holder regularly. A tree is a trunk (`veg_tree_*`) and one instance for each crown
(`veg_tree_*_foliage_*`), at the same place and in different draw lists; what grows on a wall, its panels and its clamps are
instances of their own too.
