# Render graphs

Static (2026-12-31), read whole.

A graph object points to its data at `+0x8`. `render_graph_execute` 0x702da50 (graph, context, argument) runs it: the data's virtual `+0x38` (argument), the graph's `+0x40` (argument: which
nodes there are), `render_graph_times_read`, the data's `+0x40`, then `node_execute` for each of `+0x110` nodes. The CPU time of the first part goes to `+0xf0` in microseconds; `+0xf8` is set meanwhile.
0x702db50 is the first part alone, without the data's virtuals.

`node_execute` 0x702dbe0 (graph, node, unknown, context, argument) opens a scope (0x702f6b0; closed by 0x702f810), which marks the commands with the graph's name and the node's number when `+0x118`
is set, and measures the node on the GPU when `+0x119` is. With `+0x117` it sets the whole graphics state first (0x47ee00). Then the graph's virtual `+0x48` draws the node. Its CPU time goes to `+0xe0`, with `+0xe8` set meanwhile.

`render_graph_times_read` 0x7031b00 (data) reads the GPU times. The data's `+0x58` points to a ring of queries: entries of 0x18 bytes at `+0x8` to `+0x10` (query index, result, asked), `+0x20` queries
per frame, `+0x24` the slot being written. The slot after it is the oldest: each query that was asked there is read (virtual `+0x30` of the query object: 0 done, 5 not yet) and gets its result, or
the one read a frame ago when it is not done yet. Then that slot becomes the one to write.
