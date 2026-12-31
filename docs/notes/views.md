# Views

Static (2026-12-31), read whole; the port's `view_setup.cpp` leaves the same bits.

`view_setup` 0x73485b0 (renderer, index, camera; out: view-projection, view, projection; stack: a word that keeps the range) makes the
renderer's record of one view and the constants its shaders read. It does nothing while the renderer has no records (`+0x1d318` = `+0x1d320`).

## In order

1. The camera (0x1f4 bytes) is copied. Unless the last argument is set, its range is limited: a far plane beyond 100000 becomes 100000, and `renderer+0x1d558`
   replaces it when above 0. When one of the two happened, a near plane less than a millionth of the far one becomes that, a far plane not past the near one becomes near + 100,
   and the projection is made again from the window: `camera_perspective_set` 0x73ea920 for a perspective, in place for a parallel one. Other kinds keep theirs.
2. The record is filled, with the inverses of the view, the projection and their product.
3. The projection is multiplied by `g_depth_from_zero` (depth -1..1 to 0..1), and with the jitter block on, lanes 0 and 1 of its row 2 take the offset of `taa_jitter_current`,
   for the width and height the constants already hold. The jitter in clip space is asked for when `g_gfx_settings+0x308adf` and `renderer+0x1d8e8` are both set.
4. The constants (0x240 bytes) are filled and copied to where the shaders read them (`+0x240`).
5. A second set, `[record+0x2c0]`, is the same without the jitter: its projection and what follows from it, no offsets, and the last frame's offset taken out of row 2 of the matrix at `+0x140`.

## Camera

| where | what |
|---|---|
| `+0x18` | kind: 1 perspective, 2 parallel |
| `+0x20`, `+0x60` | view, projection |
| `+0xa0` | the matrix that goes to the constants' `+0x140` (the last frame's, by its use) |
| `+0xe0`, `+0x120` | two more matrices, not named |
| `+0x160` | field of view, aspect, near, far |
| `+0x170` | window at the near plane: left, right, bottom, top |
| `+0x190`, `+0x1c8` | a string, a counted reference |
| `+0x1dc` | jitter block, 0x18 bytes (`drs.md`) |

## Record

0x380 bytes each, from `[renderer+0x1d318]`; `[renderer+0x1d330]` points to the main view's.

| where | what |
|---|---|
| `+0x0`, `+0x40` | view, its inverse |
| `+0x80`, `+0xc0` | projection, its inverse |
| `+0x100` | near, far, field of view, aspect |
| `+0x110` | window |
| `+0x120`, `+0x160` | view times projection, its inverse |
| `+0x1a0`, `+0x1e0`, `+0x220` | the camera's `+0xa0`, `+0xe0`, `+0x120` |
| `+0x260`, `+0x270`, `+0x280` | position, forward, up |
| `+0x290` | the point of the near plane straight ahead |
| `+0x2a0`, `+0x2b0` | the camera's `+0x180` and its byte `+0x1da` |
| `+0x2b8`, `+0x2c0` | the constants, with and without jitter |
| `+0x368` | jitter block |

## Constants

| where | what |
|---|---|
| `+0x0`, `+0x40`, `+0x80` | view times projection, view, projection, depth 0..1 and jitter in it |
| `+0xc0`, `+0x100` | inverse of the view, of the projection |
| `+0x140` | the record's `+0x1a0` |
| `+0x180` | jitter in texture coordinates, y down: this frame's x and y, the last one's; also kept at `renderer+0x1e8f0` |
| `+0x190` | position |
| `+0x1a0` | f / (f - n), -n f / (f - n), n, f |
| `+0x1b0` | width and height of the picture, set elsewhere |
| `+0x1b8` | 1 or 2 when `g_app_config+0x584` says so, else 0 |
| `+0x1c0` | window at depth 1: top, bottom, left, right |
| `+0x1d0` | the main view's position, and this view's index as a float |
| `+0x1e0` | tan(field of view / 2) f aspect, the same without aspect, width, height |
| `+0x1f0` | `renderer+0x1e1a0` (xyz) and `+0x1e1b0`, not named |
| `+0x200` | the record's `+0x1e0` |
| `+0x240` | pointer to the copy the shaders read |
