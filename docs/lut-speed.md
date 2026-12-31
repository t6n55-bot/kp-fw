# How fast can the ARM core apply a 3D LUT?

What was tried to put a 3D LUT and film grain on a 24 megapixel picture faster, with what helped and what did not. The
background is in [caches-and-memory.md](caches-and-memory.md); the finished code is in the `agent-fast` folder of
[KPx](https://github.com/t6n55-bot/KPx). Marks as in the [README](../README.md): camera, guess. In addition, **simulated**:
worked out on a computer with photos and a model of the caches, and **estimated**: scaled from other measurements.

## Result

Whole photo with LUT and strong grain, mean of five photos each (camera; the scenes differ a little):

| Version | Time |
|---|---|
| 64 MB colour table, 64 KB grain table | 3.95 s |
| 64 MB colour table, 16 KB grain table | 2.98 s |
| 16 MB colour table, 16 KB grain table, bands of 8 rows | 2.56 s |

All three keep finished colours in a table, so that each colour is interpolated only once.

Faster still, but less exact, is not to use the ARM core for the LUT at all: the camera's image unit can imitate a 3D LUT in about 0.6 s,
where the 16 MB table takes about 1.2 s, both without grain (camera). See [image-unit.md](image-unit.md#a-3d-lut-with-the-image-unit).

## Where the time goes

Each step alone, for 24 megapixels, in a test app (camera). The app shares the core with the camera's own tasks and was
about three times slower than the real code. **Compare the numbers with each other only.**

| Step | Time in the app |
|---|---|
| Read and write the picture, nothing else | 792 ms |
| LUT, 64 MB table, colours already known | 4952 ms |
| LUT, 128 KB table | 2392 ms |
| Grain, 64 KB table | 5796 ms |
| Grain, multiplied instead of read from a table | 3436 ms |
| Grain, 16 KB table | 2648 ms |

- The arithmetic is not the problem, waiting for memory is. A grain table twice the size of the L1 was slower than multiplying;
  one half the size of the L1 was faster.
- Cache upkeep came to 180 ms in the app. That may read too low, because the clock tick may stand still during a part of it.

## Switching the L2 on for the picture

The firmware keeps pictures out of the L2. An app can map the same memory at a second address with the L2 on (entry `0x5c26`).
That works, and the pictures are the same. LUT and grain, another run of the app (camera):

| Table | L2 off | L2 on | Gain |
|---|---|---|---|
| 64 MB | 5876 and 6020 ms (start and end of the run) | 5328 ms | about 10 % |
| 64 MB, bands of 8 rows | 5556 ms | 5108 ms | about 8 % |
| 128 KB | 3664 ms | 3620 ms | about 1 % |

Smaller tables gain far more than that, and they need no second mapping of memory that the firmware also uses. KPx does not do it.

## What did not help, or cost too much

- **A 128 KB colour table** is the fastest: about 1.7 s per photo with bands of 8 rows (estimated). But colours are off by up to
  10 levels of 255, and a smooth sky gets brightness steps of up to 6 levels where the exact table has 2 (simulated, ten LUTs).
- **Sorting the 64 MB table** so that similar colours lie together gives the same picture, but slightly more misses in
  the L1 (simulated).
- **Dithering** between the cells of a small table made the average error larger in every case (simulated). Whether it hides steps
  in smooth areas was not looked at.
- **Reusing the pair before:** 16 to 31 % of the pixel pairs have the same colour as the one before (simulated). With a table of
  finished colours that saves one read, so there is little to gain.
- **Switching on the L2 prefetch**, which helps on the [PS Vita](https://github.com/devnoname120/vita_cpu_tweaks), is no option:
  on the KP it is already on.

## Papers

Read in part, for ideas that fit a core without NEON (the firmware does not switch it on):

- [SepLUT](https://arxiv.org/abs/2207.08351): curves in front of a small 3D LUT; 9 points per axis lose little against 33. It supports
  small LUTs and integer arithmetic.
- [SVDLUT](https://arxiv.org/abs/2508.16121): replaces the 3D LUT by three 2D LUTs. That is three interpolated reads per pixel
  in place of one plain read, so it should be slower here (guess).

Both speed up the interpolation, which a table of finished colours has mostly removed already.
