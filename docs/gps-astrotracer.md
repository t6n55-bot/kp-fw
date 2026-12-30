# The O-GPS1 and Astrotracer

How the KP talks to the GPS unit O-GPS1 on the hot shoe, and what Astrotracer calculates from it. Marks as in the
[README](../README.md): code, emulator, camera, guess. Addresses are for firmware 1.31. Read in the code only; no unit was
connected for this page.

Core 1 (CC) talks to the unit and moves the sensor. Core 0 (DC) uses a copy of the data for the menus, the compass and EXIF. The cores are
described in [processors.md](processors.md).

## Asking the unit

- The poll `0x40025A9C` sends command `0x0A` (code).
- If bits 0 and 7 of the unit's status are set, it sends `0x14`, then works out the longest exposure (`0x400CF630`) (code).
- Commands start at `0x400C49F4` and go through the dispatcher `0x400CAE24`. The parser of the answers stores the data at `0x400CBF54`
  (code).

## The data block

160 bytes, at `+0xBE` of the GPS object on core 1. Numbers are big-endian. Latitude and declination are sign and
magnitude: bit 31 is the sign.

| Offset | Content | Source |
|---|---|---|
| `0x00` | latitude, DDMM.MMMM x 10000, bit 31 = south | code |
| `0x04`, `0x08` | longitude, altitude | guess |
| `0x12`, `0x16` | time, date | guess |
| `0x6D` | bits 6-7: state of the fix. If bit 7 is set and the low 6 bits are below 2, the firmware sets status bit 6 | code; the meaning is a guess |
| `0x88` | magnetic declination, in 0.01 degree | code |
| `0x8F`, `0x91`, `0x93` | magnetic field X, Y, Z, 16 bit | code |
| `0x95`, `0x97`, `0x99` | gravity X, Y, Z, 16 bit | code |
| `0x9E` | status: bit 0 = unit present, bit 7 = needed for tracking | code; "present" is a guess |

Not known: which way the axes point, and the formats of altitude and date.

## Astrotracer

| Function | What it does |
|---|---|
| `0x400CF5B0` | Runs once a second during the exposure and calls the next one |
| `Orbit_calc` `0x400D04FC` | Turns the angles, the focal length and the time into three 16-bit values for the shake reduction: x, y and roll |
| `0x400CFCA0` | Calculates the angles from the block |
| `0x400C10A0` | Focal length, in 1/8 mm |

- From the block it uses **only** latitude, declination, magnetic field and gravity. Longitude and time play no part (code).
- The block is read again every second, so new data changes a running exposure (code).
- **The rate of rotation is that of a 24 hour day.** The constant at `0x400D07D0` is `7.27221e-5` rad/s, one turn in 86,400 s. The sky turns
  once in about 86,164 s (`7.29212e-5`), 0.27 % faster (code). If nothing else makes up for it, a star on the celestial equator would drift by
  about 1 µm on the sensor in 60 s at 100 mm, and by about 18 µm, 4 to 5 pixels, in 300 s at 300 mm (calculated, not
  measured). Errors of the compass are probably larger.

## The copy on core 0

- The block is mirrored in shared memory at `0x41300A00`. `SetGpsData` (`0x404EF3D8`) takes it from there for EXIF, the compass
  screens and the menus (code).
- `0x404E5354` decides whether the menu offers Astrotracer (code).

## A position over Wi-Fi is something else

`PUT /v1/params/device`, handled at `0x40437BA4`, accepts a position as `gpgga` and `gprmc` together, or as `latlng` (code). It goes into a separate
record for EXIF, **not** into the block above. So a position sent by a phone does not make Astrotracer available.
