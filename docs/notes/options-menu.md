# Options menu

The settings menu is level data: `data/prein/levels/ui_setting/level.lvx` holds the pages, rows, labels and tab icons, and
code only ties rows with known ids to the player's save. Static reading, 2026-12-30.

## Level

| lox | what |
|---|---|
| `ui_setting_window` | links the scroller, the button guide, `UiTab` and, with HDR on, `UiTabHdr` |
| `ui_page_scroller` | `Slots`: one page each, a link to its list and `IsHdr` (skipped without HDR) |
| `ui_selectable_list`, `ui_selectable_list_toggle` | a page; `Items` are the UUIDs of its rows |
| `ui_selectable_list_item`, `ui_selectable_list_toggle_item` | a row: `Id`, title, `ShowItems`, and `Selections` with `Order`, `Id` and highlight `Bg`; a plain row's name their value's `Text` instead, one place through which any number of values slides |
| `ui_localized_text` | `DefinitionName`, a name in `data/common/text_definitions.xml`, which gives font and text name |
| `ui_tab` | `Backgrounds`, the L1 and R1 buttons and one `Slots` entry, an icon, per page |

Texts are in `data/common/game_text.xml` under `<armadillo><langs><LANG>`; its `<ids>` are not read. A level also lists what
it loads: `Resources` (odx, text definitions, lox) and `References` (animations), each sorted.

Pages, rows and selections are counted at run time; no number is fixed in the code. Opening shows
every page at once and starts at the first; only their places keep the pages apart. A list lies at its own `Position` until the
scroller moves it: opening parks the page it was left on (x 1000) and puts the first at 0, a turn of the page parks the one it
leaves. So the first page is the only one the level may place at 0; the game's others are 40 apart.

A row that is not usable is passed over when its list is shown and hidden, and by the cursor. Two rows may lie at one place, one of
them usable.

A page's banner is a box and a text below the list. Nothing shows them but the rows that name them in `Header`; the first row
of each page does.

## Tab bar

The bar (`nx_ui_guide_tub_base`, 800x200) has the icons and the round ends painted in: camera, hand and sun; `~~option_2`
camera and hand. The lit tabs (`nx_ui_guide_tub_item`, 280x280) are shaped for their place: camera left end; `~~option_2`
hand, middle; `~~option_3` sun, right end; `~~option_4` hand, right end. The collection screen's bar has none of that:
`nx_ui_guide_tub_base~~collectible` with five marks a step of 1 apart, lit by `nx_ui_guide_tub_item~~collectible_1`;
`~~counter` is an empty bar. No other tab icon is in the game's UI textures.

A variation (`~~`) is a small `.odxb` that names its texture, `asset/graphic/prein/ui/textures/<name>.tif` for
`data/prein/ui/gfx/<name>.gnfp`. These are BC7 sRGB in 64 KB blocks, the largest mip last; a block's address bits from 4 up are
y0 y1 x0 x1 y2 x2 y3 x3 y4 x4 y5 x5 of its 4x4 texel element.

## Code

| function | address | what |
|---|---|---|
| `ui_page_options_bind` | 0x2309a40 | for each option of the game: finds its row on the page (`rdi`, a slot), selects the saved value, installs the callback. A page without the row is passed over |
| `ui_page_lists_resolve` | 0x2309850 | the slot's list link to a handle; runs before the bind |
| `ui_toggle_list_fill`, `ui_plain_list_fill` | 0x2313670, 0x23215e0 | a list's rows from its `Items`, once (+0x718) |
| `ui_toggle_list_find_row`, `ui_plain_list_find_row` | 0x2314d00, 0x2322c50 | (handle *out, list, string *id); out is null without the row |
| `ui_toggle_list_enable_row`, `ui_plain_list_enable_row` | 0x2315100, 0x2322dd0 | (list, string *id, show, cursor, at once): the row becomes usable, is shown and the cursor may be on it; the game does it with its HDR row |
| `ui_toggle_list_disable_row`, `ui_plain_list_disable_row` | 0x2315f50, 0x2324020 | the same the other way: hidden, the cursor on the usable row above |
| `ui_toggle_row_select`, `ui_plain_row_select` | 0x2318be0, 0x2327290 | (row, string *selection id): current index and highlight, no callback |
| `ui_toggle_row_previous`, `ui_toggle_row_next` | 0x2316a50, 0x2316d00 | steps with wrap, animates, calls the row's callback with a copy of the selection's id |
| `ui_plain_row_previous`, `ui_plain_row_next` | 0x23250a0, 0x23252e0 | the same for plain rows |
| `ui_scroller_value_previous`, `ui_scroller_value_next` | 0x2308b20, 0x2308c90 | the pad's left and right on the current row |
| `ui_scroller_show`, `ui_scroller_hide` | 0x2308e50, 0x2308ee0 | the scroller's vtable +0x288, +0x290: every page's list |
| `ui_scroller_update` | 0x2307880 | (scroller, seconds): its frame, vtable +0x58: its children, then its state's step, a turn among them |
| `ui_scroller_open_first` | 0x2309320 | parks the current page, places page 0 |
| `ui_scroller_page_next`, `ui_scroller_page_previous` | 0x2310a80, 0x230f1d0 | wrap over the pages; `ui_scroller_turn_update` 0x2307bb0 moves both each frame, `ui_scroller_turn_end` 0x2311170 parks the old one |
| `ui_page_place` | 0x2308220 | puts a page's list at a place |
| `ui_toggle_row_show`, `ui_toggle_row_hide` | 0x2318040, 0x2318450 | the row's `Header`, title, texts and highlight; plain rows 0x23262d0, 0x23267c0 |
| `ui_option_ids_init` | 0x2312560 | the option and selection id strings, 0xf2ad408 to 0xf2ad700 |

| object | fields |
|---|---|
| page slot | +0x110 toggle list handle, +0x118 plain list handle, +0x23f `IsHdr` |
| list | +0x658 state (0 hidden, 1 appearing, 3 shown, 4 disappearing), +0x700, +0x708 row handles, +0x718 filled, +0x71c current row, +0x808, +0x810 `Items`; vtable +0x298 shown?, +0x2a0 hidden? |
| row, both kinds | +0x640 selected, +0x641 usable, +0x644 current selection, +0x678, +0x680 selections, +0x690 callback (`std::function`), +0x700 id, +0x788 `Header` |
| selection | +0x158 id, +0x1d8, +0x1e0 highlight links |
| scroller | +0x788, +0x790 pages, +0x7a0 page, +0x7ac HDR; a turn: +0x6f8 page coming in, +0x730 page going out, +0x7a4 its time, +0x658 state (1 next, 2 previous, 3 over) |
| handle | +0 count (16 bit), +2 nonzero once the object is gone, +8 object; `handle_retain` 0x2d0 and `handle_release` 0x2e0 store the new count at `rsi`, `handle_free` 0xf0f140 at zero |
| string | 0x28 bytes: +8 16 inline bytes or a pointer, +0x18 size, +0x20 capacity (inline below 0x10) |

A `std::function` is a 0x20 byte buffer with the callable's pointer at +0x20. The callable's vtable: +0x00 copy to, +0x08 move
to, +0x10 call, +0x18 type, +0x20 destroy (`esi` 1 when it is on the heap), +0x28 target. `std_function_swap` 0xdd6ab0 puts
one in place.

## Values

| option id | get | set (value, save) |
|---|---|---|
| horizontal camera | 0x4d3e580 | 0x4d3e450 |
| vertical camera | 0x4d3e800 | 0x4d3e6d0 |
| HDR brightness | 0x4d3ea80 | |
| camera shake | 0x4d3f360 | 0x4d3f4b0 |

They are part of the player's save record; 0x4d34370 saves it. Accessibility rows also hold tilt assist, visual aid and
camera assist. No sound, language or picture option is in this menu besides HDR brightness.
