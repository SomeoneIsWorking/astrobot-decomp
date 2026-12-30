# Astro Bot decomp

Reverse engineering of **Astro Bot** (PS5, `PPSA21567`, version 01.019.000): a symbol map made
for this repository, notes on how the game works, and the tools that produced them. No matched C yet.

[astrobot-linux](https://github.com/SomeoneIsWorking/astrobot-linux) consumes this repository as a
submodule.

## Progress

| `eboot.elf` | functions |
|---|---|
| in matched C | 0 of 316,255 (0.000 %), no code bytes |
| named in the symbol map | 195 of 316,255 (0.062 %) |
| of these, described by a note | 134 of 316,255 (0.042 %) |

Counted by `tools/progress.py`.

## Bring your own game

No game bytes are ever committed here. The tools take your own unwrapped executable (`eboot.elf`,
SHA-1 in `docs/prior-art.md`) as an argument; Ghidra projects and decompiled output stay in the
gitignored `env-assets/`.

## Layout

| path | what |
|---|---|
| `symbols/eboot.csv` | the symbol map: address in `eboot.elf`, kind, name, note |
| `docs/notes/` | how the game works, per subsystem |
| `docs/re-frontier.md` | the ordered RE evidence chain |
| `docs/prior-art.md` | other work on this build and what may be taken from it |
| `tools/progress.py` | counts the Progress section from the executable and the symbol map |
| `tools/xref.py` | code that loads a given string or datum (`uv run --frozen python tools/xref.py --help`) |
| `tools/ghidra/DecompileAt.java` | Ghidra headless: decompiles the functions holding given addresses |

```sh
analyzeHeadless env-assets/ghidra astrobot -import eboot.elf -noanalysis -processor x86:LE:64:default \
    -scriptPath tools/ghidra -postScript DecompileAt.java env-assets/decomp 0x6e799e1
```

Licence: MIT. Built with AI assistance (Claude and other LLMs).
