# Pentax KP firmware notes

What is known about the firmware of the Pentax KP (version 1.31): the update file, what the camera does during an
update, how it boots, and why a failed flash is still a one-way street. With a small file checker and an emulator patch
that runs the camera's own updater on a PC.

**This is research, not a custom firmware.** There is nothing here to put in your camera.

## Where things stand

| Question | State |
|---|---|
| Update file format and checksums | Known. Simple sums and markers, no signature |
| What the updater checks and writes | Known, read from the code and run in an emulator |
| Changing a few bytes and repacking | Works in the emulator |
| Going back to the original firmware | Works in the emulator, as long as the camera still boots |
| A modified firmware on a real KP | **Not known to have been done** |
| Recovering a KP that no longer boots | **No known way** |

The last row is why nothing here should be flashed. The updater is part of the firmware: if the firmware does not start,
neither does the updater.

If you want to change what your KP does today, use something that loads from the SD card into memory and is gone after
a power cycle: [sinu0/pentax-kp-fw](https://github.com/sinu0/pentax-kp-fw), or [KPx](https://github.com/t6n55-bot/KPx), which builds on it.

## What is here

- [docs/update-file.md](docs/update-file.md): the layout of `fwdc232b.bin` and its checks
- [docs/update-process.md](docs/update-process.md): what the camera does after you press Start
- [docs/boot-and-recovery.md](docs/boot-and-recovery.md): the boot chain and every recovery idea so far
- [docs/processors.md](docs/processors.md): the two cores, the image hardware, and the accelerator chip (PPU)
- [docs/caches-and-memory.md](docs/caches-and-memory.md): how much memory there is, what is cached, the slow L2, and what that means for picture code
- [docs/lut-speed.md](docs/lut-speed.md): applying a 3D LUT faster: what helped, what did not, with times
- [docs/image-unit.md](docs/image-unit.md): the unit for curves and matrices, its firmware calls, and how it imitates a 3D LUT
- [docs/raw-development.md](docs/raw-development.md): how the camera develops a RAW file into a JPEG
- [docs/gps-astrotracer.md](docs/gps-astrotracer.md): the data of the O-GPS1 and what Astrotracer does with it
- [docs/k10d.md](docs/k10d.md): what carries over from the K10D firmware work
- [tools/kpfwcheck.py](tools/kpfwcheck.py): checks an update file and lists the flash blocks it would change
- [emulator/](emulator/): run the update in an emulator

## Further reading

[sinu0/pentax-kp-fw](https://github.com/sinu0/pentax-kp-fw) has much more about firmware 1.31. These documents are sinu0's work and are not repeated here:

- [Autofocus](https://github.com/sinu0/pentax-kp-fw/blob/master/docs/af.md): phase and contrast autofocus and their parameters
- [Temperature](https://github.com/sinu0/pentax-kp-fw/blob/master/docs/temperature.md): sensors, warnings and the overheating shutdown
- [Movie bitrate](https://github.com/sinu0/pentax-kp-fw/blob/master/docs/bitrate.md): bitrates and recording limits
- [Icons](https://github.com/sinu0/pentax-kp-fw/blob/master/docs/icons.md): the icon format and how to replace one
- [RX113](https://github.com/sinu0/pentax-kp-fw/blob/master/docs/rx113-boot.md): what the power and I/O chip does at start
- [SD Writer](https://github.com/sinu0/pentax-kp-fw/blob/master/docs/sdwriter.md): the factory program that writes the flash
- [Settings](https://github.com/sinu0/pentax-kp-fw/blob/master/docs/sysparam.md): `SYSPARAM.TXT` and the settings store
- [Menu map](https://github.com/sinu0/pentax-kp-fw/blob/master/docs/menu-map.md): the camera's menu pages
- [USB commands](https://github.com/sinu0/pentax-kp-fw/blob/master/docs/ptp-vendor-ops.md): Pentax's own PTP operations
- [Hardware memory map](https://github.com/sinu0/pentax-kp-fw/blob/master/docs/mmio.md): addresses of the peripherals

## Check a file

Python 3, nothing to install. Get the firmware from Ricoh's download page; it is not included here.

    python3 tools/kpfwcheck.py fwdc232b.bin
    python3 tools/kpfwcheck.py changed.bin fwdc232b.bin

The second form also shows which flash blocks would be rewritten. A pass means that the updater would accept the file,
**not** that the camera would start with it.

Tests: `python3 -m unittest discover tests`

## How sure is this?

The documents mark where a statement comes from:

- **code**: read in the disassembled firmware 1.31
- **emulator**: seen when that firmware runs in QEMU
- **camera**: read from a real KP
- **guess**: fits the rest, not shown

## Help wanted

- Where on the board is the strap that makes the boot ROM start from an SD card?
- What triggers the factory update modes in the firmware?
- How does the RX113 (the power and I/O chip) program its own flash, and what if that is interrupted?
- Who makes the accelerator chip (PPU)? A sharp photo of a KP main board with its markings would help.

Please do not post firmware files, memory dumps or calibration data in issues. Dumps contain serial numbers.

## Credits

- [sinu0/pentax-kp-fw](https://github.com/sinu0/pentax-kp-fw): the KP toolkit and emulator that this work uses
  and patches; much of the file format and updater analysis was first done there
- [hcarvalhoalves/pentax-rom](https://github.com/hcarvalhoalves/pentax-rom): Pentax firmware in QEMU
- [Penth4x/k10d-firmware-c](https://github.com/Penth4x/k10d-firmware-c): the K10D firmware in C, and the idea of
  rehearsing a flash in an emulator and comparing every byte
- pfwtool by Tao Wang: the first decoder for this compression

## Licence and disclaimer

GPL-2.0 ([LICENSE](LICENSE)), like the emulator it patches. No warranty: a wrong firmware can permanently disable a
camera. Not connected to Ricoh. Pentax is a trademark of its owner.

Created and maintained with the help of agentic ai coding tools.
