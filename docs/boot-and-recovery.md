# Boot and recovery

**There is no demonstrated way to recover a KP whose flash holds a firmware that does not start.** Everything below is
what we know about why, and what might change it.

## How the camera starts

1. The RX113 switches on the main chip, a Fujitsu/Socionext Milbeaut with two ARM Cortex-A9 cores.
2. The main chip runs its boot ROM, which reads the boot mode from pins (`0xd0000000`).
3. Normal mode: it reads block 0 of the NAND (header `FUJITSU!` and two block tables), then blocks 1 to 128. The hardware
   unpacks them to `0x40000000` and the ROM jumps to `0x40300000`.

There is no second-stage loader in flash and the ROM code shows no signature or hash check (code, camera).
Everything after the ROM, including the updater, is the firmware being replaced.

## When something goes wrong

| Case | Result |
|---|---|
| File refused by the updater | Camera unchanged |
| Main firmware damaged, block 0 intact | The ROM loads a broken image. It does **not** fall back to anything else |
| Block 0 damaged | The ROM waits as an I2C device for commands |
| RX113 image interrupted | Unknown |

The second case is the realistic one, and the one without an automatic way out.

## Ideas for recovery

| Way in | What it could do | What is missing |
|---|---|---|
| Boot ROM, mode 4 | Loads and starts a program from the SD card, no signature check found | The board pin that selects mode 4 |
| SD Writer, a factory flash tool at the start of the main image | Writes a complete NAND from the card | Runs only in boot modes 0 and 4, and is itself loaded from flash or by mode 4. The button combination in the code does not work on the retail board |
| Boot ROM, link download | Accepts a program over a serial link | Mode 4, and an enable flag that nothing in the ROM sets |
| Boot ROM, I2C | Reads and writes memory, starts code | A pin or a damaged block 0, and the location of the bus on the board |
| JTAG, or programming the NAND chip directly | Everything | Not explored |
| Ricoh service | Repair | |

One found pin would change the picture: mode 4 with the SD Writer would be a real recovery path.

## Before anyone flashes a modified file

- Show recovery on hardware first, not only on paper.
- Have a full backup of flash and calibration data from that camera, stored twice.
- Rehearse the exact file and the way back in the emulator, and compare the flash after each step.
- Use a full battery. The updater refuses a low one but cannot foresee one that dies.

## Do not

- Run commands that write calibration data or format the NAND from the debug menus.
- Trust a file because the updater accepts it.
