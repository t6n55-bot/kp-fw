# What happens during an update

Firmware 1.31. Function addresses are for the unpacked image at `0x40000000`.

Start: hold MENU while switching on, with `FWDC232B.BIN` in the root of the card. The screen shows both versions, with
*Cancel* preselected. Nothing has been written at this point.

| Step | What happens | Function |
|---|---|---|
| 1 | Read the file, check the battery, unpack the RX113 image | `0x405f8158` |
| 2 | Check the file ([rules](update-file.md)) | `0x405f6ae4` |
| 3 | Send the RX113 image: 128 blocks of 1 KiB, each answered with `0xF0` and an 8-bit sum, 3 tries | `0x405f617c` |
| 4 | Write file bytes `0x200` to `0x1000200` as they are to NAND blocks 1 to 128, 128 KiB each | `0x405f5a98` |
| 5 | Update block 0 (header and block tables) if it differs | `0x405f585c` |
| 6 | Write the resource files to the internal `A:` drive, 3 tries | `0x405f5698` |

`B:` and `E:`, with settings and calibration, are not written by a user update.

## Only blocks that differ are written

For each block the updater reads the flash and compares it with the file. If they are equal it goes on. If not, it
erases the block, writes it and compares again (`0x405f59b4`). A block that fails is skipped and the data goes to the next
one; the block tables in block 0 record where everything is.

So a small change to the main firmware touches a single block. That shortens the dangerous moment but does not remove it, and steps
3 and 6 run in full every time.

## Seen in the emulator

The camera's own updater, running from its own flash image ([how](../emulator/README.md)):

| Update | Result |
|---|---|
| 1.31 over 1.31 | no block erased or written; RX113 image sent; 23 files rewritten |
| 18 bytes changed in a colour table, over 1.31 | 1 block rewritten, boots |
| 1.31 over that | flash identical to the start, boots |
| wrong checksum | refused, nothing written or sent |
| one worn-out block | data moves around it, boots |
| power lost after the erase of one block | firmware cannot be unpacked, **no start** |

Not modelled: error correction and spare bytes of the NAND, the RX113's own flash, the erase of the `A:` partition, and real
timing. None of this was run on a camera.

## Reading the flash correctly

Before raw access the updater sets the NAND controller's register `0x230` to 0 and restores it afterwards (`0x40357ffc`,
`0x40357678`). In Linux's driver for the same controller family (Denali) this is the number of spare bytes to skip.
A dump made with the raw read `0x4062d5f8` alone has the end of every page shifted by 2 bytes. That this setting is the
cause is a guess that fits both the code and the dumps.
