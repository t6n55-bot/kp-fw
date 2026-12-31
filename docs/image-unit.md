# The image unit (IIP): curves, matrices and an imitated 3D LUT

The main chip has a unit that reads a picture from RAM, sends it through colour curves and matrices, and writes it back.
The firmware calls it IIP; its registers are the block listed as IZA in [processors.md](processors.md). Marks as in the
[README](../README.md): code, emulator, camera, guess. Addresses are for firmware 1.31.

## The unit

| What | Where | Source |
|---|---|---|
| Registers | `0x20080000` | code |
| Curve tables | `0x24100000`, 0x6000 bytes: A +0, B +0x2000, C +0x4000, D +0x1000, E +0x3000, F +0x5000 | code, emulator |
| Curves | 6 tables of 1024 entries, one 16-bit value per 32-bit word; the set-up limits them to 15 bit signed | code, emulator |
| Curve input | 8, 10 or 12 bit | code |
| Matrices (`CSC`) | 4 units, each 4 x 4, 15 bit signed, 0x1000 = 1.0; the fourth input is a constant (offset) | code |
| Picture formats | YCbCr and RGB; 8 bit, 12 bit packed (3 bytes for 2 pixels) or 16 bit | code |
| Other parts | 3 loaders, spatial filter, affine, blender, `GPC` (small arithmetic unit), stores | code |

The parts are wired by port numbers, chosen for each run: `0`-`2` loaders, `0x0E` store to memory, `0x20`/`0x21`/`0x34`/`0x35`
the four matrices, `0x22` curves (tables A, B, C), `0x23` curves (tables D, E, F), `0x26` GPC, `0x28`/`0x29` blender (code).

The blender can add two pictures. Each input has its own weight, 0x100 = 1.0, and a weight can be negative: the job at
`0x403AB0BC` subtracts one picture from another (code).

There is no 3D LUT in it, but it can [imitate one](#a-3d-lut-with-the-image-unit).

## Firmware calls

| Address | Name | Path | Used by |
|---|---|---|---|
| `0x403C00E0` | `FrameLut` | loader, curves, store | message `0x10E0002` of `FrameOperationPipeService`; the only sender found is the factory test `shell_CAP_Lut` (`0x409EE8C0`) |
| `0x403C1310` | `ColorSpaceConvert` | loader, matrix 0, curves, store | no caller found |
| `0x403C1A80` | `ConvertYCbCrToRgb` | loader, matrix 0, store | two callers, one of them for the DNG thumbnail |

`FrameLut` takes 8 to 8, 8 to 12, 12 to 8, 12 to 12, 12 to 16 and 16 to 12 bit (code). A job names four
curves: three channels and alpha. The firmware loads the channels into tables A, C and E and alpha into B (code), but with 8-bit pictures the
three planes go through A, B and C, that is the job's curves 1, 4 and 2 (camera).

How 12-bit values pick one of the 1024 entries is not understood: a test with straight-line curves (16 to 12 to 16 bit) came back
neither interpolated nor simply cut (camera).

The firmware uses the unit for resizing and colour conversion too. Its own calls wait for each other; code that writes
the registers directly would not.

### Several steps in one run

The picture filters put longer chains together. Both sets of curves can be used in the same run (code):

| Job | Path in one run |
|---|---|
| `0x40597158` (its first run) | loader, matrix, curves `0x23`, matrix, curves `0x22`, matrix, one more part, store. 8-bit tables; it sets A, B, C, E and F, but not D |
| `0x404888C8` | loader, matrix, curves `0x22`, matrix, curves `0x23`, matrix, GPC with a second picture, blender with a third picture, store. The curve tables are not loaded here |

`0x40722C14` connects two parts, `0x405ADE8C` starts a run and waits for its end. No job was found that loads all six tables, or
that loads both sets and also adds a second picture. The unit can do both at once, see [below](#a-3d-lut-with-the-image-unit).

## Speed

`FrameLut` through the firmware's own service, for 24 megapixels (camera; scaled up from 6 megapixels):

| Input to output | Time |
|---|---|
| 8 to 8 bit | about 256 ms |
| 16 to 12 bit | about 580 ms |
| 12 to 16 bit | about 1062 ms |

## A 3D LUT with the image unit

The unit has no 3D LUT, but it can imitate one closely, in about half the time the ARM core needs. This runs on a KP
(camera). The code is experimental and on the [`image-unit` branch of KPx](https://github.com/t6n55-bot/KPx/tree/image-unit):
`agent-fast/unit.h` for the camera, `tools/kpunit.py` for the computer.

### How it works

The LUT becomes a sum of four branches. Each branch is one run of the unit and adds its result to the picture so far:

    picture -> matrix -> curves D, E, F -> matrix -> curves A, B, C -> matrix -> blender -> store
    picture so far ------------------------------------------------------------> blender

- All six curve tables, three matrices, two loaders and the blender work together in one run (camera). The firmware itself
  was not seen doing that.
- The picture is YCbCr 4:2:2 with 8 bits, also between the runs. The curves have 256 entries of 8 bits.
- The matrices and curves are fitted to the LUT on a computer beforehand, about ten seconds per LUT. The fit adds noise of one level
  between the parts, to stand for the rounding.
- A weaker look needs no new fit: scale the last matrix of each branch.

### How the unit calculates

This integer model gave exactly the unit's values in the rows that were compared (camera):

| Step | Calculation |
|---|---|
| Matrix | `(m0*a + m1*b + m2*c + m3*128 + 2048) >> 12`; 4096 = 1.0. With the fourth input set to 128, 32 in `m3` is one level |
| Curve | input limited to 0-255, then a plain table read |
| Blender | both weights 0x100: picture so far + branch |
| Store | limited to 0-255, so the sum is limited after every run |

### Time

Main picture of 24 megapixels (camera):

| | Without grain | With grain, added by the ARM core |
|---|---|---|
| [Table of finished colours](caches-and-memory.md#what-this-means-for-code-that-touches-every-pixel), 16 MB | about 1.2 s | 2.4 to 2.6 s |
| Image unit, four runs | about 0.6 s | 1.5 to 1.7 s |

That is about 0.15 s per run. The table's time should depend on how many different colours the photo has, the unit's should not (guess).

### Accuracy

Worked out on a computer with the model above, for 129 LUTs, in levels of 255:

| | Image unit | 16 MB table |
|---|---|---|
| Pale colours, the most common in photos, on average | about 1 | about 0.6 |
| All colours, 99 % are below | 4 to 9, depending on the LUT | 2 at most |

So the unit is faster and the table is closer to the LUT, above all in strong colours.

### Running it from your own code

- `0x40723F9C` starts a run and first waits until nobody else uses the unit. `0x40724D04` hands the unit on afterwards. The driver
  object is the word at +0x34 of what `0x40581540` returns (code, camera).
- The parts are made and wired with the firmware's own functions; the addresses are in `agent-fast/fw131.h`.
- The unit reads RAM, not the caches: write back what the ARM core wrote before a run, and invalidate before reading the result.
- Tried with bands of up to 1000 rows, 6016 pixels wide and 6144 bytes from row to row, with addresses on multiples of 64
  (camera). Other sizes were not tried.
- Runs 1 to 3 write to a scratch picture and only run 4 writes over the original, so the ARM core can still take over if
  the unit does not answer before that.

Not tried: live view and long bursts.

An earlier version of this page took the unit to be too slow for this, because the firmware seemed never to use both sets of curves in
one run. Both were wrong.
