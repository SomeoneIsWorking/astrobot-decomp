# Texture streaming

How the game decides which textures it holds in full. Read from the disassembly of `eboot.elf`; the amounts were read
from the memory of a running game in `natural_cave`.

`GfxTextureStreamer` is part of the graphics settings, at `g_gfx_settings`+0x323d20. `texture_streamer_thread` (0x740bca0,
thread `GfxTextureStreamerThread`) does the work. The loader it asks is at `g_gfx_settings`+0x323d10 (vtable 0x8d33ca0); its
slot +0x28 (`texture_pool_usage`, 0x7376590) gives the bytes used and the size of the pool, 0x120000000 (4608 MB) always.

| field of the streamer | what |
|---|---|
| +0x60, +0x68 | textures asked for that are not loaded yet, a vector |
| +0x80 | mutex `GfxTextureStreamderRequestMutex` |
| +0xa8 | condition that wakes the thread |
| +0x130 | 0 runs, 1 a pause is asked for, 2 paused |
| +0x134 | nothing is left to do; `start_level` and the flight to a level wait for it |
| +0x136 | mode: 0 in play; other than 0 only the coarse levels are fetched, below 2 only of textures that were drawn |
| +0x137 | set by `start_level` for another level than the last; cleared once the pool is more than 0.85 full |

A pass fetches **only the coarse levels** when the mode is not 0 or the pool is more than 0.9 full; otherwise it also
refines what was drawn. What was drawn, and at which mip level (0 the finest, up to 8), comes from the table at
`g_gfx_settings`+0x323e70 (`texture_use_get`).

- The debug switch `Suspend Texture Streaming` is `g_gfx_settings`+0x308ad1; the thread sleeps while it is set.
- The jobs that load a level's parts (0x66dafc0) pause the thread and let it go on when they are done. The context's update
  (0x671d520) lets it go on in the frame in which a level has come in (+0xfcc).
- The title and the flight to a level set the mode to 1. `sequence_preload_wait`, which `start_level` always runs, sets it
  back to 0, so a mode does not outlive the start of a level.

## When nothing is left to do

The thread sleeps between two passes only when the last one asked for nothing; otherwise the next follows at once. `app_frame`
wakes it once a frame unless it is paused. A counter of its own decides +0x134, which is set while the counter is 0. Each pass counts it down by one, or sets it:

| pass | counter |
|---|---|
| fine levels are wanted and less than 0.8 of the pool (0x834ae20) is used | 10 |
| only the coarse levels, and something is made coarse | 10 |
| a texture of the list at +0x60 was asked for, loaded or not | 5 |

- **Wanted** is a coarse texture that is drawn now, the finest level first. The pass asks for them one by one until one cannot be
  loaded or more than 0.85 (0x834af00) is used; so one missing file holds up all behind it.
- **Made coarse** are fine textures that were not drawn for 61 frames, above 0.85, at most 32 a pass. In a pass for only the
  coarse levels it is every fine texture last drawn at a level above 0, as many as there are; one that was never drawn is left
  alone. The pass after one with
  a failed load is of that kind, so a missing file makes the others coarse again and again.
- A failed load of a wanted texture is asked for again in every pass, so +0x134 stays clear for as long as it is drawn.
- While the thread is paused or suspended +0x134 is set. `texture_streamer_resume` clears it, but only after a pause; during a
  pass the old value stands.
- `texture_request` (0x7375d90) and `texture_make_coarse` (0x7375f90) are slots +0x10 and +0x18 of the loader. Byte +0xc of a
  texture's data tells coarse from fine. What they load goes into the vector at +0x10 and is put in place by `texture_put` at the end
  of the pass. When the coarse levels cannot be loaded, an empty texture takes their place.

## What a pass costs

- The coarse version of a texture takes 128 KB, about its levels from 256x256 down. The fine one of 2048x2048 takes 5.7 MB in
  BC7, 4096x4096 22.5 MB. A texture drawn at a level the coarse version holds looks the same with both; the game fetches the
  fine one all the same.
- A pass that refines has no limit, and nothing it fetched is put in place before its end. So a pass that begins in one scene
  holds up the next: one that began at the start of `natural_cave` fetched 587 textures, about 2.1 GB, in 17 seconds, 533 of
  them last drawn at level 3 or above; a player taken to a checkpoint meanwhile sees coarse textures until it ends.
- That start fills the pool above 0.9, and from there on the scene at the checkpoint is not refined further.
- Mode 1 set each frame until the player is where he plays keeps such a pass from beginning.
