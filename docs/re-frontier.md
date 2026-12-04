# Astro Bot RE frontier

## AB-00: Identify the build
- status: grounded
- evidence: `eboot.elf` SHA-1 `95bcbf0b…` (docs/prior-art.md); the Linux relink's +0x400000 offset checked on four string references.

## AB-01: Start a level directly
- status: grounded
- deps: AB-00
- evidence: `boot_parse_args` reads `-lvl <name>` (docs/notes/boot-args.md); in the running game `-lvl underwater_aerial_garden` boots into Aerial Garden.

## AB-02: Dynamic resolution levels
- status: partial
- deps: AB-00
- evidence: the controller's step, base and clamp (docs/notes/drs.md).
- gap: the render size of each level, and where the budget comes from.

## AB-03: Function boundaries
- status: partial
- evidence: entries come from a frame-pointer prologue scan (tools/ghidra/DecompileAt.java) on an un-analysed import.
- gap: a full Ghidra analysis of `eboot.elf`, so entries and calling conventions are confirmed.
