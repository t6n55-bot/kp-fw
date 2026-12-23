# The update file

`fwdc232b.bin`, firmware 1.31, exactly `0x1201610` bytes (18 880 016). All numbers are little endian unless noted.
Source: code, and Ricoh's file.

| Offset | Content |
|---|---|
| `0x0000000` | Header, `0x200` bytes |
| `0x0000200` | Main firmware, compressed |
| `0x07e0200` | Image for the RX113 (power and I/O chip), compressed |
| `0x0800200` | Resources: file table, then icons, fonts, sounds, languages |
| `0x1201600` | Footer: project marker, zero, checksum word |

The compression is an LZ variant called RELC, which the camera's chip decodes in hardware. Unpacked, the main firmware is a
flat image of about 19.9 MB that loads at `0x40000000`.

## What the updater checks

All of this happens before the first write.

| Where | Rule |
|---|---|
| file | exactly `0x1201610` bytes |
| `0x18` | project number 581 (`0x245`) |
| `0x24` | 16-bit type, 2 = user update |
| `0x1f6` | 16-bit flag, not 0: main firmware is compressed |
| `0x1f8` and `0x1201600` | marker `0x02450245`, `0xa55a5aa5` |
| whole file | sum of all 32-bit words is 0; skipped if the last word is `0xffffffff` |
| RX113 image, unpacked | project number at `0x80`; the marker at `0x70`, `0x10000`, `0x1ffc0`; its big-endian word sum is 0, skipped if the word at `0x7c` is `0xffffffff` |

There is no signature and no version check, so an older or equal version is accepted.

## What it does not check

- **Whether the main firmware can be unpacked.** A damaged stream with a correct sum is accepted, written, and
  then fails at the next start. This is the most dangerous gap for anyone who changes a file.
- The word at `0x38`. Its algorithm is unknown. The updater does not read it and the header is not written to flash.

## Changing bytes without changing the structure

About 13 % of the unpacked main firmware is stored as plain bytes in the stream. Changing only such bytes, then the
checksum word, keeps every length and copy command as Ricoh wrote it. That avoids one unknown: whether the hardware decoder
accepts streams from another packer. A changed byte that is copied later in the stream changes there too, so always
unpack the result and compare.
