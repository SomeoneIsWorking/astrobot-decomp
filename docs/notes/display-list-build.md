# Display list build

`display_list_build` 0x7098730 turns one bucket's draw requests into a display list for one view. It decides which instances
and parts are drawn at all; the walk (display-list-walk.md) only merges what it is given. Static reading of the whole body,
2026-12-29.

## Arguments

`rdi` the build job (made from a pass job, draw-requests.md), `rsi` services (+0 scratch allocator, +8 frame allocator, +0x10 mesh picker, +0x18 the thread's number),
`rdx` the holder of the request array, `rcx` a filter, `r8d` room for items, `r9d` number of requests, on the stack a
`std::function` that makes sort keys (may be empty). Returns the list; null without a scratch allocator, room or requests.

| build job | |
|---|---|
| +0x10, +0x50 | projection and view matrix |
| +0x90, +0xa0 | camera position, view radius (0: none) |
| +0xa4 | smallest share of the screen height a part must cover (0: off) |
| +0xa8 | cull at all |
| +0xb0, +0xb8, +0xc0 | start, end and duration in microseconds, written |
| +0xc8, +0xd1 | wanted arrays, GPU culling (display-list-arrays.md); 0x40 asks for the request's copy flags |
| +0xd0 | keep one copy's parts in layer order |

| filter | |
|---|---|
| +8, +0xc | smallest world half size; sort front to back |
| slot +0x10, +0x18, +0x20 | accepts a bounds box, a material, a model instance |

## A request (0x9c bytes used; who files them: draw-requests.md)

+0x00 model, +0x08 model instance, +0x10 part bounds, +0x18 which part groups show, +0x20 parts, +0x28 node matrices, +0x30
and +0x38 copies' matrices and the previous frame's, +0x40 per-copy data (0x10 each), +0x48 per-copy flags, +0x50 per-part values (0x50 each), +0x58 materials by
the part's slot, +0x60 per-part data, +0x68 the listener's value, +0x70 bounds, +0x90 number of copies (0: the model itself),
+0x94 number of parts, +0x9a options (1: one depth for all parts, 2: no culling bounds, 4: a single part), +0x9b culling (1 view, 2 bounds per
part, 4 smallest size, 8 the same for groups, 0x10 the filter's test).

A part (0x20): +0 mesh, +8 node, +0xc material slot, +0x10 group (negative: none), +0x18 added to its depth, +0x1c the FNV-1a of its bucket's name.

## Steps

1. For each copy: its box, the size, filter, radius and frustum tests, then `model_part_group_test` and `model_parts_select`
   for the parts of a copy that a frustum plane cuts.
2. For each part: left out without a mesh, below the screen share, when its group is hidden, without a material, or when the
   filter refuses the material. The rest get a model matrix, a depth in the view, bones, data, material binding (once per
   material and list, marked at material +0x60 + 4 * thread) and pass (slot +0x130, then the instance's overrides).
3. `display_list_init` makes the list; every item gets a sort key; the sorter orders them.
4. `display_list_fill_arrays` fills the arrays.

A part without a material still takes a culling bounds entry. A copied part without a node reads the matrix before the node
array when the previous frame's matrices are wanted.
