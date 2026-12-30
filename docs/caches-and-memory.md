# Caches and memory of the main core

How core 0 ("DspCore", the one with the menus and the image pipeline, see [processors.md](processors.md)) sees its
memory, and why its L2 cache is little help for pictures. Marks as in the [README](../README.md): code, emulator,
camera, guess. Addresses are for firmware 1.31.

## How much memory

| Memory | Size | Source |
|---|---|---|
| Main RAM, `0x40000000`-`0x7fffffff` | 1 GB | page table: camera; memory pools: code |
| On-chip RAM at `0x01000000` | 1 MB mapped, the real size is not known | camera; that it is on the chip: guess |
| NAND flash, slot for the compressed firmware | 16 MB | code |
| NAND flash, total | 128 MB: 1024 blocks of 128 KB. The first 192 are kept for the firmware, 832 (104 MB) hold the file systems | size of the file system area: camera; the 192: code |

Most of the main RAM is divided into 11 memory pools (code, emulator):

| Pool | Name | Range | Size |
|---|---|---|---|
| 0 | `IMAGE` | `0x44CC0000`-`0x7FF9FFFF` | 946.88 MB |
| 1 | `PPU` | `0x44CA0000`-`0x44CBFFFF` | 0.12 MB |
| 2 | `IQ` | `0x44BA0000`-`0x44C9FFFF` | 1 MB |
| 3 | `FACEDETECT` | `0x447A0000`-`0x44B9FFFF` | 4 MB |
| 4 | `CAPTURERECIPE` | `0x43FA0000`-`0x4479FFFF` | 8 MB |
| 5 | `WLAN` | `0x436A0000`-`0x43F9FFFF` | 9 MB |
| 6 | `USB` | `0x43620000`-`0x4369FFFF` | 0.5 MB |
| 7 | `FILE` | `0x432A0000`-`0x4361FFFF` | 3.5 MB |
| 8 | `AUDIO` | `0x43220000`-`0x4329FFFF` | 0.5 MB |
| 9 | `NEWOPERATOR` | `0x42A20000`-`0x4321FFFF` | 8 MB |
| 10 | `SYSTEM` | `0x42920000`-`0x42A1FFFF` | 1 MB |

- In live view about 583 MB of the `IMAGE` pool is free (emulator).
- No fixed address in it is safe: after a change from movie to live view the firmware also uses the low part of the pool
  (emulator). Get memory from the pool with `MemoryPool::Alloc_2` (`0x4073D680`).

## Page table

| Memory | Entry | Meaning |
|---|---|---|
| Firmware code and data | `0x5c26` | L1 and L2, write back |
| `0x41400000`-`0x7fffffff`: pictures, heap, apps | `0x4c26` | L1 write back, **not in the L2** |
| Not used | `0x4022` | no access |

- The start-up code writes the whole 16 KB table to RAM at `0x01000000` (code). The entries of the photo and heap
  memory were read back on a running camera and are as in the file (camera).
- So every miss in the 32 KB L1 data cache goes to RAM when code works on a picture.

## L2 controller

An ARM PL310 at `0xF8102000`.

| Register | Value | Meaning | Source |
|---|---|---|---|
| `0x104` auxiliary control | `0x32420000` | 128 KB, 8 ways, prefetch of data and instructions on | camera |
| `0xF60` prefetch | `0x30000000` | prefetch on, offset 0 (the next line) | camera |
| `0x108` tag RAM delays | `0x777` | set-up, read and write: 8 cycles each | camera |
| `0x10C` data RAM delays | `0x777` | set-up, read and write: 8 cycles each | camera |
| `0x908`, `0x90C` lockdown, master 1 | `0xFF` | master 1 may not fill the L2. Probably the other core (guess) | code |

Read these registers with 32-bit reads only.

### The delays are the slowest there are

Three bits each hold 1 to 8 cycles, and all six fields are at 8. The start-up code (`0x40300030`-`0x40300100`) reads
both registers and writes the same values back, so it keeps what was there before (code). That looks like a step in a template that
nobody filled in with this chip's numbers (guess). Slow values are safe: they work at every clock and temperature.
Linux once had the same problem on an ARM test board, where a boot program had left 8 cycles.

**Do not change them.** The manual (ARM DDI 0246) wants the L2 off for it, which concerns the whole camera, and too short a delay
gives wrong data without any error message, in photos and in files.

### What the L2 gains

One random read, measured by an app that shares the core with the camera's own tasks (camera; compare the numbers with each
other only; a second run gave other times in the same order):

| Data | Not in the L2 (as the firmware maps it) | With L2 |
|---|---|---|
| 16 KB, fits the L1 | 28 ns | 29 ns |
| 64 KB, fits the L2 | 566 ns | 362 ns |
| 4 MB, fits neither | 650 ns | 882 ns |

A hit in the L2 saves about a third. A miss costs about a third more, because the read asks the L2 first and RAM afterwards. If
362 ns is taken as a hit and 882 ns as a miss, the L2 pays only when more than about 45 % of the reads hit. Large tables read in random
order do not get there. Code and small data, which the firmware keeps in it, do.

## Cache upkeep

| Call | What it does |
|---|---|
| `0x40982A24` | L2: clean all |
| `0x40982A88` | L2: clean and invalidate all |
| `0x40982AEC` | L2: invalidate a range |
| `0x40982BBC` | L2: clean and invalidate a range |

These take the firmware's lock for the controller. `0x4031246C` and `0x403124A0` do the first two without the lock: another task
may then reach the controller in the middle of the work. Use the versions with the lock (code).

### What can happen without the lock

The versions with the lock work on one of the 8 ways at a time. For each they switch interrupts off, take the hardware lock at `0xFFF50200`
(`0x40748EB8`), wait until the controller is done, and release it (`0x40748EBC`) (code).

With apps that used the versions without the lock, a task of the *firmware* stopped with a data abort, in two cases (camera):

| What | Value |
|---|---|
| Tasks | `UiService`, `AppSwitcher` |
| Address | `0x403421C0`, the routine that releases the hardware lock |
| Call stack | reading the NAND (`0x4062B558`, `0x4062ADE0`) |
| `DFSR` | `0x1C06`: imprecise external abort on a write |

"Imprecise" means that the address only shows where the error was noticed, and that `DFAR` says nothing. The likely cause: the
other task reached the controller while it was still cleaning a way, and got a bus error (guess). That the versions with the lock cure it is
not shown. The emulator's L2 controller does nothing, so the error cannot appear there.

## Timers

- The A9 global timer at `0xF8100200` stands still (camera).
- The private timer at `0xF8100600` is used for the firmware's own delays (code).

## What this means for code that touches every pixel

- **Keep tables below the 32 KB of the L1.** A noise table of 16 KB in place of 64 KB took 1 s off a 24 megapixel picture (camera).
- **Work in bands of a few rows** if there are several steps, so that the pixels are still in the L1 for the next one.
- **Remember finished colours.** A 3D LUT read from a table of finished colours needs about 13 instructions per pixel in
  place of 56 (emulator). Smaller tables miss the L1 less often. Largest error and misses per pixel pair, simulated with ten
  LUTs and four photos:

  | Bits for brightness / each colour difference | Table | Misses per pair | Largest error, of 255 |
  |---|---|---|---|
  | 8 / 8 | 64 MB | 0.24 | 0 |
  | 8 / 7 | 16 MB | 0.13 | 2 |
  | 8 / 6 | 4 MB | 0.06 | 4 |
  | 5 / 5 | 128 KB | 0.003 | 9 |

  With grain on, 64 MB took about 3.0 s for a photo and 16 MB in bands of 8 rows about 2.6 s (camera).
- [KPx](https://github.com/t6n55-bot/KPx) does it this way; the code is in its `agent-fast` folder.
- What else was tried, with times: [lut-speed.md](lut-speed.md).
