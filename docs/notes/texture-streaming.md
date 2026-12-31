# Texture streaming

How the game decides which textures it holds in full. Read from the disassembly of `eboot.elf`; not measured in a run.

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
refines what was drawn. What was drawn, and at which level, comes from the table at `g_gfx_settings`+0x323e70.

- The debug switch `Suspend Texture Streaming` is `g_gfx_settings`+0x308ad1; the thread sleeps while it is set.
- The jobs that load a level's parts (0x66dafc0) pause the thread and let it go on when they are done. The context's update
  (0x671d520) lets it go on in the frame in which a level has come in (+0xfcc).
- The title and the flight to a level set the mode to 1. `sequence_preload_wait`, which `start_level` always runs, sets it
  back to 0, so a mode does not outlive the start of a level.
