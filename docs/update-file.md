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
- The word at `0x38`. The updater does not read it and the header is not written to flash. It is the byte sum of the unpacked
  main firmware from offset `0x300000` on, plus `0xff` x `0x2ffff8`. The formula was found by fitting; it matches Ricoh's file.

## Changing bytes without changing the structure

About 13 % of the unpacked main firmware (2 655 353 of 19 922 920 bytes) is stored as plain bytes in the stream, called
literals. The rest is produced by copy commands. Changing only literals, then the checksum word, keeps every length and copy
command as Ricoh wrote it. That avoids one unknown: whether the hardware decoder accepts streams from another packer.

How to do it:

1. Unpack the stream and note for each byte which literal it came from, or that a copy command made it.
2. Refuse the change if one of its bytes came from a copy command.
3. Put the new values into the literals and unpack again. A literal that is copied later changes there too, so the result
   must equal the wanted image everywhere. If not, refuse it.
4. Correct the sums in the header (`0x38`, `0xa4`: byte sum of the packed stream, `0xb0`: byte sum of the first `0x100b8`
   unpacked bytes) and the checksum word at the end. The updater only needs the last one.

What fits and what does not:

- Values in tables often fit. A changed colour matrix differs from Ricoh's file in 22 bytes after the header: 18 literals and
  the 4 bytes of the checksum word. It boots in the emulator (emulator).
- New code in empty areas does not fit: runs of zeros are copies.
- The emulator unpacks in software. That the camera's hardware decoder accepts such a stream is likely, because its
  structure is unchanged, but it has not been shown (guess).
