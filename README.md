# Astro Bot decomp

Reverse engineering of **Astro Bot** (PS5, `PPSA21567`, version 01.019.000): a symbol map from our
own work, notes on how the game works, and the tools that produced them. No matched C yet.

[astrobot-linux](https://github.com/SomeoneIsWorking/astrobot-linux) consumes this repository as a
submodule.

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
| `docs/prior-art.md` | other work on this build and what we may take from it |
| `tools/xref.py` | code that loads a given string or datum (`uv run --frozen python tools/xref.py --help`) |
| `tools/ghidra/DecompileAt.java` | Ghidra headless: decompiles the functions holding given addresses |

```sh
analyzeHeadless env-assets/ghidra astrobot -import eboot.elf -noanalysis -processor x86:LE:64:default \
    -scriptPath tools/ghidra -postScript DecompileAt.java env-assets/decomp 0x6e799e1
```

Licence: MIT. Built with AI assistance (Claude and other LLMs).
