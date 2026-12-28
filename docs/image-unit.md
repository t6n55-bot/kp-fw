# The image unit (IIP): curves and matrices from memory to memory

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

The parts are wired by port numbers, chosen for each run: `0`-`2` loaders, `0x0E` store to memory, `0x20` matrix 0, `0x22`
curves (three channels), `0x23` curves (one channel), `0x26` GPC, `0x28`/`0x29` blender (code).

There is no 3D LUT in it.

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

## Speed

`FrameLut` through the firmware's own service, for 24 megapixels (camera; scaled up from 6 megapixels):

| Input to output | Time |
|---|---|
| 8 to 8 bit | about 256 ms |
| 16 to 12 bit | about 580 ms |
| 12 to 16 bit | about 1062 ms |

## Could it stand in for a 3D LUT?

Only roughly. A sum of branches, each made of matrix, curves, matrix, curves, matrix, can imitate a 3D LUT. Fitted on a computer
with the unit's precision, four branches came within about 1 level of 255 (RMSE) on photo colours and 2 to 3 levels
over all colours, for three film LUTs. Each branch needs one to three runs of the unit, and pictures of 12 or 16 bit in
between, so with the times above it is slower than a [table of finished colours](caches-and-memory.md#what-this-means-for-code-that-touches-every-pixel)
on the ARM core. Whether both sets of curves can be used in one run is open: the firmware never does it.
