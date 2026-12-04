"""Lists the RIP-relative `lea` instructions in an x86-64 ELF that point at given file offsets.

Finds the code that uses a string or datum found with `strings -t x`: each argument is a file
offset (hex), each output line names it, its virtual address and the address of the `lea` that
loads it. Only `lea reg, [rip+disp32]` with a REX.W prefix is matched, which is how this compiler
loads string addresses; other loads are not found.
"""

from __future__ import annotations

import argparse
import re
import struct
import sys
from pathlib import Path

LEA_RIP = re.compile(rb"[\x48\x4c]\x8d[\x05\x0d\x15\x1d\x25\x2d\x35\x3d]", re.S)
PT_LOAD = 1


def load_segments(data: bytes) -> list[tuple[int, int, int]]:
    """(file offset, virtual address, file size) of each PT_LOAD."""
    phoff = struct.unpack_from("<Q", data, 0x20)[0]
    phnum = struct.unpack_from("<H", data, 0x38)[0]
    segments = []
    for index in range(phnum):
        kind, _, offset, vaddr, _, size = struct.unpack_from("<IIQQQQ", data, phoff + index * 56)
        if kind == PT_LOAD:
            segments.append((offset, vaddr, size))
    return segments


def to_vaddr(segments: list[tuple[int, int, int]], offset: int) -> int | None:
    for start, vaddr, size in segments:
        if start <= offset < start + size:
            return vaddr + offset - start
    return None


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("elf", type=Path, help="the ELF (eboot.elf, or the relinked Linux executable)")
    parser.add_argument("offsets", nargs="+", help="file offsets of the targets, hex")
    args = parser.parse_args(argv)
    data = args.elf.read_bytes()
    segments = load_segments(data)
    targets = {}
    for text in args.offsets:
        vaddr = to_vaddr(segments, int(text, 16))
        if vaddr is None:
            raise SystemExit(f"{text} is in no loaded segment")
        targets[vaddr] = int(text, 16)
    code_offset, code_vaddr, code_size = segments[0]
    for match in LEA_RIP.finditer(data, code_offset, code_offset + code_size):
        at = match.start()
        target = code_vaddr + at - code_offset + 7 + struct.unpack_from("<i", data, at + 3)[0]
        if target in targets:
            print(f"{targets[target]:#x} (vaddr {target:#x}) loaded at {code_vaddr + at - code_offset:#x}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
