# Draw layer

What a display list walk (`display-list-walk.md`) calls for each group: the bindings, the draw, and `gfx_state_flush`
0x4828d0, which writes the changed state into the command buffer. Static reading, 2026-12-30; checked against a rewrite by
running both on the same random states (astrobot-linux `native/`).

## Context state

The context's first word points to the state; the state's first word is the device (+0xd0 the GPU buffer table, +0x1f8 the
vertex layout table, both 0x80-byte slots).

| offset | what |
|---|---|
| +0x8 | shader constants object: slot +0x28 write by name, +0x50 bind by slot, +0x60 flush (dirty bit 59) |
| +0xe28, +0xe30 | the pipeline; a number for the viewports, the pipeline's kind by its use |
| +0xe50 | command buffer; its shader stage records from +0x38 (state +0xe88), 0x70 bytes each |
| +0x1208 | register writer |
| +0x13f4..+0x144f | rasteriser registers with a byte each at +0x13fc..+0x1400 that says they changed |
| +0x1450, +0x5670, +0x71a8 | shader resources by stage |
| +0x5740, +0x5d60 | what the pixel and the vertex shader write to (dirty bit 51), 0x310 bytes each |
| +0x6070 | dirty bits, 64; +0x6078 0x40 bytes more; +0x60b8 and +0x60ba a bit for each changed viewport and scissor |
| +0x60c0, +0x6378 | targets, viewports |
| +0x62a8, +0x62ac, +0x62b0 | depth (bits 0..7), stencil read (8..15) and write (16..23) mask: wanted, allowed by the target, both |
| +0x6618..+0x6670 | depth and stencil state |
| +0x6678, +0x6680, +0x6688 | index count, index size, index buffer |
| +0x6690 | vertex buffer; +0x66a0 its mode, +0x66a8 32 streams read by the vertex layout, +0x6ba8 32 that are an attribute each, +0x70a8 the vertex layout id, byte +0x70aa single streams set |
| +0x70c8.. | blending of colour targets 1..7, 0x18 bytes each, then target 0 at +0x7170: byte on, +8 factors, +0x10 register entry |
| +0x7188.., +0x7198.. | blend constant; alpha to coverage |
| +0x8cd0, +0x8cd8, +0x8cdc | primitive type, instance count and first vertex last written |
| +0x8d00 | a GPU-culled draw ran, so the instance count is unknown |

A stage record: +0 the shader (+0x28 -> +0x18 the draw modifier, its top three bits zero for a shader that draws nothing),
byte +0x58 in use, byte +0x68 written since the last draw.

## Register writer

`register_writer_put` 0x6ef2400 (shader), `register_writer_put_context` 0x6ef22b0 and `register_writer_put_user_config`
0x6ef2550 are one function over three banks. The writer: +0 command buffer, +8 the allocator, then per bank the open packet
(+0x10, +0x20, +0x30), its block of 8-byte entries (+0x18, +0x28, +0x38), entries left (+0x40, +0x44, +0x48) and block size
(+0x50, +0x54, +0x58); +0x4c the least block size. A put into an open packet with room only copies the entries and raises the
packet's count. Otherwise it opens a packet (`sceAgcDcbSet*RegistersIndirect`), and with no room takes a new block from the
top of the allocator (+0x10 bottom, +0x18 top, +0x20 refill, +0x28 its argument, +0x30 words kept free). Every draw closes
the three packets.

## Draws

`gfx_draw_indexed_instanced` 0x483c20 (state, primitive type, index count, instances, first index, first vertex): writes the
primitive type (`gfx_primitive_type_set` 0x45d9c0), instance count and first vertex when they changed, flushes the state,
then `sceAgcDcbDrawIndexOffset` with the modifier of the last vertex stage in use (record 5, 7, 3, 4, 6 or 2).
`gfx_draw_indexed_indirect` 0x484300 takes the instance count from an argument buffer and does nothing when the buffer's id
is 0xffff or its slot empty.

`mesh_bones_bind` binds a skin's matrices and last frame's at 0x30 bytes each; it returns early when the thread's last bones
(thread word -0x28) are the same. `instance_arrays_bind` 0x4adf40 binds the list's arrays by the slots the material names; its
fourth array (vectors) goes to the slot of the first, not to its own. `material_state_apply` 0x4aedd0 writes the material's
blending, cull mode, depth and stencil state and marks only what differs.

## Flush

In order: render targets (bits 0..10), viewports (11..14), the pipeline (bit 44, then always slot +0x20), vertex buffers
(21), index count, size and buffer (15, 16, 17), depth and stencil control (18), stencil references (19), stencil operations
(20), depth bounds (58), the register at +0x6670 (60), blending per target (22..29), blend constant (30), alpha to coverage
(31), shader resources by pipeline kind (32..43, 45..50), what the shaders write to (51), constants (59), shader resources (52..57), then
the rasteriser registers. Bits 11..14 survive the end of a flush; all others are cleared.

## Shader resources

A pipeline's kind (slot +0x38) says which stages it has and which shader record runs each (`table_shader_records` 0x8490920):

| kind | stage: record |
|---|---|
| 1 vertex and pixel | 0: 2, 4: 1 |
| 2 geometry | 0: 4, 3: 6, 4: 1 |
| 3 tessellation | 0: 5, 1: 7, 2: 2, 4: 1 |
| 4 tessellation and geometry | 0: 5, 1: 7, 2: 4, 3: 6, 4: 1 |
| 5 compute | 5: 0 |

Slot +0x28 with a stage number gives what the stage reads, lists of slot numbers with their counts: buffers +0x58, textures
+0x78, samplers +0x88, constant blocks +0x98. The 15 `gfx_stage_set_*_flush_*` functions are three loops over them, compiled
once per kind.

A resource goes to an argument of the record: its layout (record +8) holds the argument number per slot, 16 bits each,
textures and buffers at +8 (count +0x2e), samplers at +0x18 (count +0x32). Arguments below 32 are words at record +0x10, the
others at record +0x18; a slot the layout lacks goes to argument 0x7fff.

- Samplers: 16 of 0x44 bytes a stage, 0x484 apart, with a bit each at +0x480 once made; bit 32 + stage writes all, bit
  38 + stage all border colours, and the words at state +0x6078 single ones. A border colour that is not transparent, black
  or white goes into a table of 128 taken from the command buffer (state +0x8cc0).
- Textures and buffers: 0x580 bytes a stage, what was written at +0 and what is wanted at +0x2100: 128 ids (bit 15 for a
  buffer), a byte that says the shader writes to the texture, the address last written. A texture's 32 bytes are its own +8
  or what its slot +0x40 returns; a buffer's 16 are at +0x18. A buffer with byte +0x270 set is copied into the command buffer
  at every flush.
- Constant blocks: one a stage, data and version, 0x10 bytes apart, wanted at +0x60; copied whole.

## Shader constants

The object at state +0x8 (vtable 0x88eef18) keeps the constant slots of the six stages, 0x248 bytes a stage from +0x50, and the
pipeline and its kind at +0xe00 and +0xe08. In a stage: +0 its arena, from +0x8 fourteen slots of 0x28 bytes, +0x238 a mask of
changed slots, +0x240 the pipeline's stage. A slot: +0 its state (1 own data, 2 an address given, 0 none), +0x8 data, +0x10 size,
byte +0x14 already copied, +0x18 its 16-byte descriptor. Vtable slots: +0x20 set the pipeline, +0x28 write a block by name,
+0x40 bind a buffer resource by stage and slot, +0x50 bind an address by slot, +0x60 flush.

An address bound by slot gets a descriptor of stride 16 and (size + 15) / 16 records. The flush is one function per pipeline kind
(`table_shader_constants_flush` 0x8d426f0) and goes over every constant slot the pipeline's stage reads (list +0x68, count +0x70),
changed or not: own data is copied into command buffer memory once, then the descriptor goes to the argument the layout names
(+0x20, count +0x34). So a draw writes the descriptors of all its constant slots again, also when one changed.

A changed pipeline or resource first gives the shader record new memory (`shader_record_renew` 0x4713e0, from the pipeline's slot
+0x20): a new block for the arguments in registers, with the old values copied, and new memory for the arguments past 32. The
memory a stage reads its arguments from is therefore at a new address in every draw that changed one.

## Vertex buffers

`gfx_vertex_buffers_flush` 0x49fba0 copies the buffer's descriptors (+0x28, count +0x230) and passes its offset list (+0x228)
to the vertex record. `gfx_vertex_layout_flush` 0x49fcd0 reorders both by the vertex layout: for each of its attributes (+0x408
of them, 0x20 bytes from +8, meaning +8 and index +0xa) the buffer's attribute of that meaning (four bits each at +0x250 and
+0x260), the first of the same meaning when the index is missing, and the layout's first when there is none.

`gfx_vertex_streams_flush` 0x4a0100 (mode 1) makes the descriptors itself. A stream is 0x28 bytes: +4 a descriptor, of which it takes the address, +0x14 stride, +0x18 first and +0x20 last byte from
that address, no last byte for an unset stream. An attribute of the vertex layout: +0 its name, 0 for an unused one, +0xc format, +0x10 stream, +0x14 offset in the element. The format's low byte
gives the element layout (`table_attribute_layouts`), bits 8..11 the number type, bits 12..23 where the four channels come from; layout and number type give the chip's format
(`table_attribute_formats`). `gfx_buffer_descriptor_init` 0x6eed0d0 then leaves the descriptor zero when the format is none of a buffer's (above 0x4d), a channel does not exist in the layout, address or
stride is not a multiple of the component's size (at most 4), or the element is larger than the stride. The words that say which descriptor an attribute reads are numbered 0 to the layout's count, top five bits kept; memory
is taken only for the attributes in use, so with unused ones the last words land in memory taken before.

`gfx_instance_streams_flush` 0x4a04c0 (byte +0x70aa) copies the descriptor of each of the other 32 streams that has a stride and a last byte, with an offset word that keeps its top five bits. Only
pipelines of kind 1 and 2 get them.

## Targets

`gfx_render_targets_flush` 0x49bba0 (state +0x60c0). Eight colour targets and the depth target, 0x38 bytes each: +2 slice, negative for all, byte +4 mip level, +8 the texture, +0x10 depth and byte +0x14 stencil the depth
target is cleared to, +0x28 two words of clear colour.

- Colour target n (bit n): sixteen register entries from the texture's slot +0x18 (mip), or `registers_color_target` without one. A slice replaces first and last slice of the view (entry 1), and a target with fast clear (entry 2 bit 13)
  takes the clear colour (entries 7 and 8). The registers are always those of the defaults, moved by n * 15 for the first ten and by n for the others.
- Depth target (bit 8): seventeen from the texture's slot +0x30, or `registers_depth_target` without one or when neither depth nor stencil has an address (entries 2, 6 and 3, 7). Entry 11 is the view with the slice.
  With compression (entry 0 bit 29) the clear values go to entries 15 and 16, and into the texture's own entries as well.
- Bit 9: the channels written, wanted (+0x1dc) and allowed (+0x1e0), result at +0x1e4. Bit 10: the same for depth and stencil at +0x1e8, +0x1ec and +0x1f0, then the samples, unless neither colour nor depth is written.

Samples: +0x1fc colour and +0x204 depth, each two bytes that say there are several and at +4 the logarithm of how many. The colour's count when colour is written, else the depth's, gives the places of the samples
(`gfx_sample_places_make` 0x49c560, the same in all four pixels) and the farthest one (`gfx_sample_distance` 0x49ca60). Byte +0x210 set: the caller's own nineteen entries at +0x21c with their logarithm +0x214 and
distance +0x218, and all bits of the sample mask. Last the rates (`register_sample_rates`) from the depth's count when depth is written, else the colour's, with the output's at +0x20c.

## Viewports

`gfx_viewports_flush` 0x49dd60 (state +0x6378): sixteen viewports of 0x18 bytes (x, y, width, height, near, far), +0x180 a bit for each with a scissor of its own, +0x184 sixteen scissors (left, top, right, bottom), +0x284 and +0x288 the size of the
targets.

Bit 11: the size, the screen's middle in sixteenths of a pixel (at most 0x1ff, a multiple of 4), and the guard band: how many times half the target fits between its middle and the end of the chip's coordinates (32,768 either way), the
smaller side. Then the changed viewports (+0x60b8) and scissors (+0x60ba), whether their bits 12 and 13 are set or not: all sixteen when the number at +0xe30 is 2 or 4, else only the first, and the bit stays set
while others are changed. Both write the same ten registers of a viewport. A changed viewport opens its scissor to the size of the targets; a changed scissor takes its own, or the viewport's size from the corner 0. Bit 14 is only cleared.

## What shaders write to

`gfx_stage_counters_flush` 0x48a270 for the vertex shader (record 2) and the pixel shader (record 1). Of 0x310 bytes: eight textures of 0x30 (byte +4 mip level, +8 the texture, +0x10 its eight words), from +0x180 eight buffers of 0x30 (+8 the
buffer, +0x10 the one whose counter it uses, +0x18 the counter's first value, +0x20 the one last written, +0x28 state), +0x300 where the stage's counters lie in the chip's global data share, +0x308 a bit for each slot in use, +0x30c the
slots with a buffer. A stage's list is at +0x48 (count +0x50), its arguments in the shader layout at +0x10 (count +0x30).

A shader that takes counters gets their place and size (0x20) as its argument 0. A texture's descriptor goes in with the one mip level as first and last, unless it is multisampled. A buffer's is at the buffer's +8.
A buffer with byte +0x26f set has an append counter, at its address (+0x18, +0x1c) plus +0x238, rounded up to 4. State 3: the first value is written to memory and to the share with `sceAgcDcbDmaData`; state 1: the share
is loaded from memory; both then wait with `sceAgcCbReleaseMem` and become state 2.
