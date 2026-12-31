# Draw threads

Static (2026-12-31): the whole of `draw_thread_loop`, `draw_worker_loop` and the jobs, and the part of the frame function 0x2a37f0 that hands over.
The program's app object is the draw thread's object; its constructor part 0x2a0bf0 makes the workers and starts the thread.

## Threads

| thread | object | priority, cores | what it draws |
|---|---|---|---|
| the program's main thread | app | | runs the world, prepares the frame |
| DrawThread | app `+0xc0` | 0x2a8, 0xff | `draw_thread_loop`: G-buffer and stage 6 prepares, the flip |
| Draw Geometry | app `+0x170` | 0x2a8, 0xf00 | `draw_geometry_job`: a render graph, then stage 0 |
| Draw Extra Geometry | app `+0x178` | 0x2a8, 0xf00 | `draw_extra_geometry_job`: stage 9 |
| Draw Shadow | app `+0x180` | 0x2a8, 0xf00 | `draw_shadow_job`: stage 1 prepare |
| Draw Decal | app `+0x188` | 0x2a8, 0xff | `draw_decal_job`: stage 10 prepare |
| Draw Hmd | app `+0x190` | 0x2a7, 0xf00 | 0x2b0e20: stage 3, headset only; its kick count is the frame's number in every mode |
| Draw SocialScreen | app `+0x198` | 0x2a6, 0xf00 | 0x2b1030: stage 4, headset only |
| Draw SS Shadow | app `+0x1a0` | 0x2a9, 0xf00 | 0x2b0f20: stage 5 prepare, headset only |

## Main thread and draw thread

One mutex (app `+0x130`), one condition (`+0x158`) and one word (`+0x168`): 1 the frame is handed over, 2 it is drawn. It starts at 2.

1. The main thread locks, waits for 2, and holds the mutex while it prepares the frame: what the draw thread reads (`+0x5c`, `+0xb5` whether anything is drawn, `+0xb6`), the
   app's virtual `+0x28`, then with `+0xb5` 0x703f8b0, 0x73706a0 and 0x736f2b0. It stores 1, signals and unlocks.
2. The draw thread waits for 1 and holds the mutex for its whole frame. It stores 2, signals and unlocks.

So the two never run their parts at the same time, and the main thread's work outside the mutex (the world) runs beside the drawing of the frame before. The signal wakes one thread; no third one
waits there.

## Draw thread and workers

Each worker has a mutex (`+0x70`), a condition (`+0x98`), a word (`+0xa8`) and a kick count (`+0xac`). The word: 1 kicked, 0 taken or idle, -1 done.

- Kick: lock, count + 1, word = 1, signal, unlock.
- The worker (`draw_worker_loop` 0x2a99e0, one per thread) waits for 1 and stores 0. Still under the mutex it empties its list of command buffers (`+0x108`) and fills it again: each maker
  (`+0xe8` to `+0xf0`, a std::function every 0x30 bytes) gives the buffer of this kick count. It unlocks. Without the mutex it begins the buffers (virtual `+0x10`), stamps its timer, runs its job
  (std::function at `+0xb0`), stamps again and ends the buffers (`+0x18`). It locks, stores -1, signals and unlocks.
- Await: the draw thread locks, waits for -1, stores 0 and unlocks.
- Submit: after all are awaited, the draw thread takes each worker's mutex and calls virtual `+0x20` of its buffers.

There are three sets of buffers; a kick count modulo 3 names one. The makers read the worker's own count, the draw thread the one of Draw Hmd.

## A frame of the picture (`app+0x1a8` bit 1)

1. `0x7370020` with `+0xb5`; `+0x1b0` = nothing is drawn, or one of the first frames (`+0x1ac` counts down).
2. Lock the submit mutex (`[g_gfx_settings+0x323d10]` + 0x100), which is held to step 8. Under a mutex of its own, 0x7023460 takes the finished texture requests.
3. Draw Hmd's count + 1 is the frame's number; `g_draw_contexts` (0xee2a010) gives its buffers and twelve label pairs, which are set to 0. `app+0xc20` and `+0xc28` point to them; stages wait for each
   other on the GPU through them.
4. Kick Draw Geometry, Draw Extra Geometry, Draw Decal, Draw Shadow.
5. Begin the thread's two buffers. `stage_prepare_job` for stage 2 (the G-buffer), then for stage 6 with the picture to be shown; without `+0xb5` 0x6ff7580 clears that picture instead.
6. With `app+0x6c` the overlay of both users' contexts (0x445b00, virtual `+0x1a0`). End the two buffers.
7. Await Draw Geometry, Extra Geometry, Decal, Shadow.
8. Unlock the submit mutex. `frame_flip_wait` 0x2ac180: sleep 0.1 ms at a time while 3 or more flips are pending (not in mode 12), then sceAgcSuspendPoint.
9. Submit the thread's first buffer, then Geometry's, Extra Geometry's, Decal's and Shadow's, in that order; 0x4a6490 adds the flip to the second buffer and submits it.
10. The GPU's frame ring at `[gpu_resource_registry]+8`, when it is on: this frame's number goes into its slot (`+0x1178`, 24 bytes each), and the next slot is taken.

The order of the GPU's work is that of step 9 and the labels, not that of the threads.

`frame_timer_lap` 0x5add60 and the 0x50-byte timers of the app (`+0x1b8` on) measure all this for the debug overlay: start, time and calls of the frame, and their mean over 60 frames.

## What nothing orders

- Stage 9 reads what the stage 2 prepare writes, and stage 0 what the stage 1 prepare writes, on other threads: `foliage.md`, "Who runs what".

## Headset (bit 2)

Modes 12 and 0x22 look like those of a headset, by what they draw. With bit 2 the loop kicks Draw Geometry, Decal, Shadow and Draw Hmd, and with `+0xb6` the two of the social screen, then draws the overlay for each eye. Read, never seen running.
