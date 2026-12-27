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
