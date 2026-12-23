"""Tests on made-up files; no camera firmware needed. Run: python3 -m unittest discover tests"""
import os
import struct
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))
import kpfwcheck as k  # noqa: E402


def make(edit=None):
    d = bytearray(k.SIZE)
    struct.pack_into("<I", d, 0x18, k.PROJECT)
    struct.pack_into("<H", d, 0x24, 2)
    struct.pack_into("<H", d, 0x28, 0x011F)
    struct.pack_into("<H", d, 0x1F6, 1)
    for at in (0x1F8, k.FOOTER):
        struct.pack_into("<2I", d, at, *k.MAGIC)
    if edit:
        edit(d)
    struct.pack_into("<I", d, k.FIXUP, 0)
    struct.pack_into("<I", d, k.FIXUP, -k.word_sum(bytes(d)) & 0xFFFFFFFF)
    return bytes(d)


def failed(data):
    return [rule for rule, ok in k.check(data) if not ok]


class Check(unittest.TestCase):
    def test_good_file(self):
        self.assertEqual(failed(make()), [])

    def test_each_rule_fails_alone(self):
        for at in (0x24, 0x18, 0x1F8, k.FOOTER):
            with self.subTest(at=hex(at)):
                self.assertEqual(len(failed(make(lambda d: d.__setitem__(at, d[at] ^ 0x40)))), 1)
        self.assertEqual(len(failed(make(lambda d: d.__setitem__(0x1F6, 0)))), 1)

    def test_changed_byte_breaks_the_sum(self):
        d = bytearray(make())
        d[0x5000] ^= 1
        self.assertEqual(failed(bytes(d)), ["sum of all 32-bit words is 0"])

    def test_wrong_size(self):
        self.assertEqual(len(failed(make() + b"\0")), 1)

    def test_blocks(self):
        def edit(d):
            d[k.STREAM + 39 * k.BLOCK + 5] = 1
            d[k.STREAM + 39 * k.BLOCK + 9] = 1
            d[k.STREAM + 128 * k.BLOCK - 1] = 1
        self.assertEqual(k.changed_chunks(make(edit), make()), {39: 2, 127: 1})
        self.assertEqual(k.changed_chunks(make(), make()), {})


if __name__ == "__main__":
    unittest.main()
