# Processors and the accelerator chip

Which processors work inside the KP, how they share the work, and what is known about the chip Ricoh calls the
"accelerator unit". Its maker and part number are **not known**. Marks as in the [README](../README.md): code,
emulator, camera, guess. "K-1 II" means that it was read there, not in the KP. Addresses are for firmware 1.31.

## The main chip

A Fujitsu/Socionext Milbeaut with two ARM cores. Each core runs its own firmware image with its own copy of Fujitsu's
REALOS; they talk through shared memory at `0x41300000` and hardware mailboxes (code).

| | Core 0, "DspCore" (DC) | Core 1, "CpuCore" (CC) |
|---|---|---|
| Image | from `0x40300000`, 16 MB | from `0x40000000`, 3 MB |
| Work | menus, display, live view, image pipeline, JPEG, movie, files, Wi-Fi | phase-detection AF, lens, metering, shake reduction, keys and dials, flash, power |

- The cores are called Cortex-A9 in most notes. [pentax-rom](https://github.com/hcarvalhoalves/pentax-rom) finds
  Cortex-A5 more likely, from a register that the start-up code changes (K-1 II, guess).
- The firmware uses no FPU: it never switches one on (code, K-1 II; the KP uses the same SDK).

Most of the picture is computed by fixed hardware blocks in this chip, which the cores only set up: B2Y (raw to
colour, `0x20060000`), ELA (noise extraction, `0x20062000`), SPR (noise reduction after B2Y, `0x200A0000`), IZA (scale,
rotate, blend, `0x20080000`), JPEG, H.264 and raw compression.

## The accelerator: "PPU"

The firmware calls it PPU. It is a separate chip between the image sensor and the main chip.

| What | From |
|---|---|
| Sensor inputs: SLVS-EC, MIPI, sub-LVDS | code (`PPU_SLVS-EC RX`, `PPU_MIPI`, `PPU_LVDSRX`) |
| Picture output to the main chip: sub-LVDS | code (`PPU_LVDSTX`, `Output SubLvds`); the direction is a guess |
| Black level and gain per colour | code (`PPU_ISP` registers `OBD...`, `GAIN_RR/GR/GB/BB`) |
| Noise reduction | code (register `NR_ENABLE`, debug switches `DISABLE_PPU_NR` and `DISABLE_PPU_NR_PARAM`); how strong is not known |
| Defect pixel correction | code (`SDP...`, `DDP_MODE`, `DISABLE_PPU_SDPC`, `DISABLE_PPU_DDPC`); the meaning of the names is a guess |
| Metering and phase-detection AF data pass through it | code, emulator (`PPU_AEWD`, `AfPPUDriver`) |
| Control: registers over SPI with DMA, from both cores | code |
| Firmware for it in the update file | none found |

On the K-1 II the commands to the PPU at ISO 400 and 6400 differ only in the gain, while ELA and SPR in the main chip
run from ISO 3200 (emulator, K-1 II). So the PPU is not the only place where noise is reduced.

### How the chip is controlled (no code or picture path)

Every PPU sub-block is configured the same way (code, decompiled). Each driver holds a shadow register image in RAM
and writes the whole image to the chip as one SPI+DMA packet; there is no separate per-register bus transaction and no
free-form command stream.

- The flush builds an 8-byte header (`00 00 60 01 ...`) followed by the register image (PDSP: `0x8a2` bytes), takes two
  buffers from the PPU memory pool, and queues it on `PPUControlSpiDriver`. A flag bit (`0x100`) chooses wait or
  fire-and-forget.
- The payloads are register/table images of at most a few KB (PDSP `0x8a2` bytes; the SDP defect table up to `0xc000`
  bytes). There is no channel that sends an image **frame** from the main chip into the PPU, and the only image output
  (`PPU_LVDSTX`) goes toward the main chip. So the PPU cannot be used as a memory-to-memory image engine: its one data
  input is the physical sensor link.
- No path downloads code to the chip, and the update file carries no PPU firmware (above). The only free-form access is
  the debug *write/burst-write PPU register* commands (around `0x40A4D5xx`), which poke individual registers over the
  same SPI driver — register access, not code. If the part is an FPGA, its bitstream does not arrive over this path.

The main chip's own image unit (IIP) is the only memory-to-memory accelerator available to code (curves and matrices,
no 3D LUT).

### The PDSP sub-block

PDSP is a spatial block inside the PPU, driven by `PPUControlPdspRegDriver` and `PDSPTuningService`
(`PDSPTuningService.cpp`). Its whole state is the `0x8a2`-byte register image at driver offset `+0xa8`, flushed in one
packet. `PDSPTuningService::UpdateParameter` (`0x4033baac`) fills it from one parameter blob in three parts:

| Part | Writer | Shape |
|---|---|---|
| **Filter** (`blob+0x04`) | `0x4033b988` | 5 header u16 + a 9-tap u16 kernel + 1 byte + a 32-tap u16 kernel + 1 u16 |
| **Mesh** (`blob+0x66`) | `0x4033b580` | enable flags + 4 u16 params + **600 × u16** grid values |
| **Pos** (`blob+0x522`) | `0x4033b68c` | 3 u16 header + 16 rows × 13 entries + a 256-entry coefficient table |

A full update writes all three and flushes (`0x403d9040`, selector `0x101`); a mesh-only fast path flushes with
`0x403d94b0`. The block is re-flushed about twice per live-view half-press, exposes a readable `AFADSET` ("AF A/D set")
register (`PPUCapturePdspDriver`, `0x404d8e34`), and has a `DISABLE_PPU_PDSP` debug switch. A mesh grid plus a position
table and resampling-filter kernels, re-tuned during AF on the sensor side, reads as a position-dependent spatial
warp / resampling stage (geometric or distortion-style correction coupled to AF windowing). The layout is confirmed;
the exact purpose is inferred.

### Which chip is it?

- **Photos.** Ricoh's picture of the K-1 II board shows a second chip marked only "PENTAX" next to PRIME IV
  ([Digital Camera Watch](https://dc.watch.impress.co.jp/docs/review/pview/1109009.html)). The same magazine says that
  Ricoh makes it ([article](https://dc.watch.impress.co.jp/docs/review/special/1120330.html)), not in which factory.
  No photo of a KP board with readable markings was found.
- **Firmware.** The only chip maker named in the readable text is Fujitsu, for REALOS and a video library.
- **`CHIP VER`** in the debug menu is the main chip: `0x408F6814` returns the top four bits of `0xD0000000` (code).
- **ID register.** None is known. The firmware is not seen to read one (emulator).
- **`Chimera Queue Index NotHit`** at `0x40706DD0` is an error text of the PPU's SPI driver. Chimera may be the code
  name of the chip or of the driver (guess).

A custom chip fits best (guess). A programmed FPGA is not ruled out.

## Asking the chip (not tried yet)

The debug command `CAP_REG_PPU` (`0x409F03AC`) prints the known PPU registers. It asks the chip for them over SPI rather
than print stored values (code, followed for the SYSTEM, ISP and PDSP blocks). It has **not** been tried on a camera for this page.

- Its output goes to the firmware's log, not to `printf`, so the KPx agent's `AGENT.OUT` does not contain it. The app
  `fwlog` of [sinu0/pentax-kp-fw](https://github.com/sinu0/pentax-kp-fw) writes that log to the card.
- `SYS_log level DEBUG` lets all log lines through; the setting is in RAM (code).
- Live view should be on, so that the PPU is in use.

Lines for the agent, in `KPHB\AGENT.IN` on a card with KPx, with `fwlog.kphb` copied to `KPHB\APPS\FWLOG.KPH`:

    sleep 30000
    ping
    shell SYS_log
    shell SYS_log level DEBUG
    spawn C:\KPHB\APPS\FWLOG.KPH
    sleep 3000
    shell CAP_REG_PPU
    sleep 8000
    ping
    spawn C:\KPHB\APPS\FWLOG.KPH
    sleep 2000

Switch to live view within the first 20 seconds and leave the camera alone for 90. `ping` should report mode 3 both
times. The result is in `KPHB\FW.LOG`. The agent deletes `AGENT.IN` before it runs it. If the camera hangs, take the
battery out and delete `AGENT.IN` from the card.

This can show that the chip answers, and gives a baseline. It will probably not name the chip. Reading addresses that
the firmware never reads might, but reads can have side effects, and nobody has tried it.
