# Display list walk

Two functions turn a display list into draws: `display_list_draw_items` 0x4a9e00 (instance counts from the CPU) and
`display_list_draw_items_culled` 0x4aaec0 (instance counts written by the GPU culling pass). They are the same walk apart
from the points under "Culled walk". Static reading of both bodies, 2026-12-29; checked against a rewrite by running both on
the same lists (astrobot-linux `native/`).

## Arguments

| | plain | culled |
|---|---|---|
| `rdi` | statistics, 0x20 bytes (returned) | the same |
| `rsi` | the list | the list |
| `rdx` | graphics context; its first word is the state | the same |
| `rcx` | instance block (slot +0x10 binds) | material hook |
| `r8` | material hook | hook value, item flag 0 |
| `r9` | hook value, item flag 0 | hook value, item flag 1 |
| stack | hook value for flag 1, binding hook, its value, listener, pass override | binding hook, its value, listener |

A hook is a libc++ `std::function` (0x20-byte buffer, pointer at +0x20; slots +0 clone, +0x10 call, +0x20 destroy). An empty
one falls back to the list's own at list +0x70 (material) or +0xb0 (binding); a zero value falls back to list +0xa0 or +0xe0.

Statistics: items +0, draws +4, material binds +8, bone binds +0xc, indices +0x10, indices times instances +0x14,
microseconds +0x18.

## An item (0x60 bytes)

+0x20 material reference (+0 material, +8 its binding data, +0x10 pass), +0x28 mesh draw, +0x30 bone binding with its three
values at +0x40, +0x48 and byte +0x5c, +0x50 the listener's value, +0x58 per-item data offset (negative: none), byte +0x5d a
flag that picks the material hook's value.

## The walk

1. An item without a mesh, material reference or material is skipped.
2. The pending group is drawn before the item when it holds 64, or when the item has another mesh, flag, pass or material key
   (material +0x4c), when its material refuses merging (slot +0xc0), or when it cannot merge at all: a listener or a bone
   binding is present, or the mesh refuses (mesh slot +0x10).
3. A new material, pass or flag binds: the material's fixed state (list byte +0x250), the stencil registers (list byte
   +0x251), the material (slot +0x10), the listener, then the binding hook or seven constant blocks at list +0xf0, +0x170,
   +0x130, +0x1b0, +0x1f0, +0x230, +0x240, then the material hook.
4. A new mesh binds its buffers (mesh slot +0x18 gives a vertex and an index buffer id). When either resource is missing the
   item is dropped.
5. The material's halfword +0x5c is a vertex layout id written to the state (+0x70a8, with +0x66a0 = 2, or 0 for 0xffff);
   `gfx_state_flush` picks the vertex descriptors by it (`draw-layer.md`).
6. The item joins the group; one that cannot merge is drawn at once.

A group is drawn by the item's bone binding, the instance block, the material's per-item data (slot +0x40), then the
material's draw (slot +0x48 plain, +0x50 culled). A draw that returns 1 makes the next item bind its mesh again.

## Culled walk

- The instance block is built inside the walk, and its bind takes the culled index list (fourth argument 1).
- Before every draw the list's argument address (list +0x58) is written into the placeholder buffer whose id is list +0x25c,
  with size 0x20. Draw n reads the record at n * 32.
- The walk ends by setting the state's byte +0x8d00.
- It never fills the list's index list (+0x40), which the plain walk does.

## Lists without culling arguments

`display_list_build` sets list +0x58 only for a pass job with flag 0x20 and the byte at job +0xd1. The culled walk does not
check it: with a null address it records a null argument base and draws from it. `display_list_execute_with_culling` refuses
such a list before the walk (the culling arrays +0x40, +0x50, +0x60); `display_list_execute_culled`, which the grass depth
prepass uses, does not.
