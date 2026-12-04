# Prior art

Target: Astro Bot (PS5) `PPSA21567`, content version 01.019.000. The unwrapped executable
`eboot.elf` has SHA-1 `95bcbf0b40417340b16e1f947ff5c789e979e886`; the encrypted `eboot.bin` of the
dump has SHA-1 `162df203c583cb31e667f0ed6841684b4fd13b45`. Searched 2026-12-05.

| project | URL | kind | licence | build match | what we may take |
|---|---|---|---|---|---|
| imnotsharingmyname/pcportastrobot (AstroHybrid) | https://github.com/imnotsharingmyname/pcportastrobot | PC port: the PS5 executable relinked for Windows and Linux on AnyPS5 and a Kyty-based renderer, with byte patches | none | same version (01.019.000); its relinked Linux executable is `eboot.elf` loaded 0x400000 higher (code and data both, checked on string references) | evidence only; its patch sites are checked against our own disassembly before they are named here |
| AnyPS5 | https://github.com/SomeoneIsWorking/AnyPS5 (our fork) | PS5 HLE runtime | GPL-2.0 | runtime, not title-specific | used as a pinned submodule by astrobot-linux, never copied |

No decompilation or symbol map of Astro Bot exists.

## Address spaces

Addresses here are `eboot.elf` virtual addresses (base 0). AstroHybrid's relinked Linux
executables (`Build/RunHybrid/AstroBot*`) map the same image at +0x400000.
