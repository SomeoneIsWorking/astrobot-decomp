# Display list arrays

`display_list_fill_arrays` 0x709d7a0 runs once at the end of `display_list_build` (call at 0x709abd5) and turns the list's
items into the arrays the shaders read. It is the only writer of the culling records. Static reading of the whole body,
2026-12-29; checked against a rewrite by running both on the same lists (astrobot-linux `native/`).

## Arguments

`rdi` a block that receives the array pointers, `rsi` the frame allocator (slot +0x10: size, alignment), `rdx` a scratch
allocator, `rcx` the list, `r8d` what the pass job wants (job +0xc8), `r9` the size of all material data; on the stack the
material data sources, the view matrix (job +0x50), its inverse and the job's byte +0xd1. Returns 1.

## Arrays

| when | array | source | block | list |
|---|---|---|---|---|
| always | model matrices, 0x40 each | item +0x00 | +0x00 | +0x10 |
| job flag 0x10 | a second set, treated the same | item +0x08 | +0x08 | +0x18 |
| job flag 0x2 | one over the sum of the model matrix's rows, 0x10 each | item +0x00 | +0x10 | +0x30 |
| job flag 0x8 | matrices, copied | item +0x18 | +0x18 | +0x20 |
| job flag 0x4 | matrices, copied | item +0x10 | +0x20 | +0x28 |
| job flag 0x20 and job byte +0xd1 | place in the group, 4 each | grouping | +0x28 | +0x40 |
| the same | index of the item's culling bounds (-1: none), 4 each | item +0x38 | +0x30 | +0x48 |
| the same | one record per group, 0x20 each | mesh, grouping | +0x38 | +0x58 |
| size and sources given | material data, each aligned to 0x10 | sources or the material (slot +0x1c0) | | +0x38 |

The number of groups goes to list +0x254. An item's +0x58 is an index into the sources on entry and the offset of its
data on return, -1 when its material has none (slot +0x1d0 gives the size).

A record: index count (mesh slot +0x30), instances, first index (slot +0x40), base vertex (slot +0x38), 0, first item, items,
one word not written. The names of the slot +0x38 and +0x40 values follow from their place in a D3D12-style indexed draw.

## Camera-facing models

Material flag (+0x20) 0x200 keeps the model's position and the lengths of its axes and replaces the axes with the
camera's, the rows of the inverse view matrix. With flag 0x400 too, the model's second axis is the world's and the model only
turns about it.

## Grouping

The walk's rule (display-list-walk.md) without a listener: a new group at 64 items, on another mesh, pass, material key or
flag, and at an item that cannot merge. Two differences from the walk matter if a list ever breaks them: items without a
mesh or material are not skipped but dereferenced, and an item that cannot merge does not close its own group, so an item
that can merge and is otherwise the same would join it while the walk draws the two apart. From there on, the walk would
take each draw's record from the wrong group.

## Lists without culling records

With job flag 0x20 set and job byte +0xd1 clear, `display_list_build` still sets list +0x50 (the bounds: centre and half-extent,
0x20 each, their number at list +0x258) and +0x60 (0x100 zeroed bytes per bounds), but the index list, the bounds indices and
the records stay null. That is the list `display_list_draw_items_culled` draws from address 0.
