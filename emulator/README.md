# The update in an emulator

`firmware-update.patch` is for [sinu0/pentax-kp-fw](https://github.com/sinu0/pentax-kp-fw) (made against commit `f45f38e`).
It lets the KP's firmware update itself inside that project's QEMU:

- the firmware's raw NAND read, write and erase work on a file
- the RX113 answers the update transfer
- the RELC decoder is available to the updater
- the test session also starts on macOS
- `tests/test_qemu_update.py` runs five updates and checks every flash block after them

## Use

You need that project set up and its emulator building first, with Ricoh's 1.31 file as `download/fwdc232b.bin`.

    cd pentax-kp-fw
    git apply /path/to/firmware-update.patch
    tools/qemu/build.sh
    python3 tests/test_qemu_update.py

It takes about a minute and a half and ends with `ok`. To rehearse your own file and the way back to stock:

    KP_UPDATE_FW=/path/to/changed.bin python3 tests/test_qemu_update.py patch

## What a pass does not mean

The emulator has no error correction, no spare bytes, no real RX113 and no real timing. It shows what the updater decides
and which bytes it writes. It cannot show that a camera survives it.
