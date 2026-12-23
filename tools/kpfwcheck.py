#!/usr/bin/env python3
"""Check a Pentax KP update file (fwdc232b.bin) and show which NAND blocks it would change.

  kpfwcheck.py FILE           the header, marker and checksum rules of the camera's updater
  kpfwcheck.py FILE BASE      also: which flash blocks differ from BASE (the firmware now in the camera)

Read only; it never writes a firmware file. Standard library only. Exit status: 0 all checks pass, 1 a check
fails, 2 wrong usage. The rules were read from firmware 1.31.

A pass is NOT proof that a file boots. The updater never decodes the main stream, and neither does this tool.
The checks inside the packed RX113 image are not done here either: they need the RELC decoder.
"""
import struct
import sys
from array import array

SIZE = 0x1201610            # the updater wants exactly this
PROJECT = 0x245             # 581, "KB581"
MAGIC = (PROJECT * 0x10001, 0xA55A5AA5)
STREAM, SUB, RESOURCES = 0x200, 0x7E0200, 0x800200
BLOCK, CHUNKS = 0x20000, 128
FOOTER, FIXUP = SIZE - 16, SIZE - 4


def word_sum(data):
    words = array("I", data)
    if sys.byteorder == "big":
        words.byteswap()
    return sum(words) & 0xFFFFFFFF


def check(data):
    """[(rule, passed)] in the order of the camera's own checks."""
    if len(data) != SIZE:
        return [(f"file size is {SIZE:#x}", False)]
    u16 = lambda at: struct.unpack_from("<H", data, at)[0]
    u32 = lambda at: struct.unpack_from("<I", data, at)[0]
    pair = lambda at: struct.unpack_from("<2I", data, at)
    return [
        (f"file size is {SIZE:#x}", True),
        ("0x024 firmware type is 2 (user update)", u16(0x24) == 2),
        ("0x1f6 main stream is flagged as compressed", u16(0x1F6) != 0),
        ("0x018 project number is 581", u32(0x18) == PROJECT),
        ("0x1f8 project marker", pair(0x1F8) == MAGIC),
        (f"{FOOTER:#x} project marker", pair(FOOTER) == MAGIC),
        ("sum of all 32-bit words is 0", u32(FIXUP) == 0xFFFFFFFF or word_sum(data) == 0),
    ]


def changed_chunks(data, base):
    """{chunk: number of different bytes} for the 128 chunks of 128 KiB that go to NAND."""
    out = {}
    for n in range(CHUNKS):
        at = STREAM + n * BLOCK
        a, b = data[at:at + BLOCK], base[at:at + BLOCK]
        if a != b:
            out[n] = sum(x != y for x, y in zip(a, b))
    return out


def main(argv):
    if len(argv) not in (1, 2) or argv[0].startswith("-"):
        print(__doc__)
        return 2
    files = []
    for path in argv:
        with open(path, "rb") as f:
            files.append(f.read())
    ok = True
    for path, data in zip(argv, files):
        print(path)
        for rule, passed in check(data):
            print(f"  {'ok  ' if passed else 'FAIL'} {rule}")
            ok = ok and passed
        if len(data) == SIZE:
            print(f"       version field: {data[0x29]}.{data[0x28]:02d} (shown on the screen, not checked)")
    if len(files) == 2 and all(len(f) == SIZE for f in files):
        data, base = files
        chunks = changed_chunks(data, base)
        print(f"flash blocks that differ: {len(chunks)} of {CHUNKS}")
        for n, count in chunks.items():
            print(f"  chunk {n:3} -> NAND block {n + 1:3} (without bad blocks): {count} bytes")
        print("  RX113 image differs:", "yes" if data[SUB:RESOURCES] != base[SUB:RESOURCES] else "no", "(sent on every update)")
        print("  resources differ:   ", "yes" if data[RESOURCES:FOOTER] != base[RESOURCES:FOOTER] else "no")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
