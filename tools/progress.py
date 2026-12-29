"""Counts how much of the executable is understood and rewrites the README's Progress section.

The executable's unwind table (`.eh_frame_hdr`) gives the number of functions. Prints the section; `--write` puts it into
README.md.
"""

from __future__ import annotations

import argparse
import csv
import re
import struct
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
PT_GNU_EH_FRAME = 0x6474E550
# version 1, 4-byte pc-relative frame pointer, 4-byte count, table of 4-byte pairs relative to the section
EH_FRAME_HEADER = bytes((1, 0x1B, 0x03, 0x3B))


def function_count(executable: Path) -> int:
    with executable.open("rb") as file:
        header = file.read(64)
        table, count = struct.unpack_from("<Q", header, 32)[0], struct.unpack_from("<H", header, 56)[0]
        file.seek(table)
        segments = [struct.unpack("<IIQQQQQQ", file.read(56)) for _ in range(count)]
        for kind, _, offset, *_ in segments:
            if kind == PT_GNU_EH_FRAME:
                file.seek(offset)
                head = file.read(12)
                if head[:4] != EH_FRAME_HEADER:
                    raise SystemExit("the unwind table has another encoding than expected")
                return struct.unpack_from("<I", head, 8)[0]
    raise SystemExit(f"{executable} has no unwind table")


def section(functions: int) -> str:
    with (REPO / "symbols" / "eboot.csv").open(newline="") as file:
        named = {int(row["address"], 16): row["name"] for row in csv.DictReader(file) if row["kind"] == "function"}
    words = set(re.findall(r"\w+", "\n".join(path.read_text() for path in (REPO / "docs").rglob("*.md"))))
    addresses = {int(word, 16) for word in words if re.fullmatch(r"0x[0-9a-f]+", word)}
    described = sum(name in words or address in addresses for address, name in named.items())

    def share(count: int) -> str:
        return f"{count:,} of {functions:,} ({100 * count / functions:.3f} %)"

    return ("## Progress\n\n"
            "| `eboot.elf` | functions |\n|---|---|\n"
            f"| in matched C | {share(0)}, no code bytes |\n"
            f"| named in the symbol map | {share(len(named))} |\n"
            f"| of these, described by a note | {share(described)} |\n\n"
            "Counted by `tools/progress.py`.\n\n")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("executable", type=Path, help="the unwrapped or relinked executable")
    parser.add_argument("--write", action="store_true", help="rewrite the section in README.md")
    args = parser.parse_args()
    text = section(function_count(args.executable))
    print(text, end="")
    if args.write:
        readme = REPO / "README.md"
        before, _, rest = readme.read_text().partition("## Progress\n")
        if rest:
            rest = rest[rest.index("## "):]
        else:
            head, mark, tail = before.partition("## Bring your own game\n")
            before, rest = head, mark + tail
        readme.write_text(before + text + rest)


if __name__ == "__main__":
    main()
