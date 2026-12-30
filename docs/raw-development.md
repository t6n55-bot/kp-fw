# RAW development in the camera

How the KP turns a RAW file on the card into a JPEG (*RAW Development* in playback). Marks as in the
[README](../README.md): code, emulator, camera, guess. Addresses are for firmware 1.31. All of it was read in the code;
none of it has been run: the emulator has no RAW decoder.

## From the menu to the picture

| Step | Function | What it does |
|---|---|---|
| 1 | `ChangeCustomImage` `0x408A0B80`, `SetRawDevelopParam` `0x4089FB0C` | The development screen stores the chosen settings |
| 2 | `0x4089AA3C`, part of `RawDevelopmentExecuteMode` (`0x4089A0FC`) | Save: fills a request and hands it on through `0x406FA480` |
| 3 | `0x4099AD80` | One picture: `0x4099A950`. Several: `0x4099AB98`, which calls `0x4099A950` for one file after the other |
| 4 | `SetDevelopmentParameter` `0x40969174` | Puts the chosen settings into the parameters of this development |
| 5 | `0x4099A13C` | Prepares the recipe |
| 6 | `BackEndProcessContractor::DevelopmentRawImage` `0x408DFEC4` | Starts the development. Step 5 is its only direct caller |

`0x4099A574` takes the same way through steps 4 to 6, but leaves the picture in memory as YCbCr and does not save it.

## The save request

0x2C bytes, set up by `0x40966678` (code):

| Offset | Content |
|---|---|
| `+0x0C` | the `RawDevelopmentInformation`, from the pointer at `0x41000020` |
| `+0x24` | list of files, or 0 for one picture |
| `+0x28` | kind of save |

In a list, every file gets the same settings.

## The same pipeline as a shot?

`DevelopmentRawImage` takes a recipe of the kind that a normal shot uses and copies the shooting information of the file into it
(code). So the development probably runs through the same image hardware as a shot, with the same tables (guess).

It can take up to three RAW pictures. Its error texts name them `1st`, `HDRUnder` and `RRS2` (code). The last two look like HDR and
Pixel Shift Resolution (guess).

## Open

- **Does a colour table changed in memory reach the developed JPEG?** That depends on whether the tables of the Custom Image are
  read again or come from the file.
- **Which message starts the JPEG encoder?** A shot uses `0x00C00003`: main picture, preview and thumbnail (code, emulator).
  `0x00C00001` encodes a single picture. Which one the development sends is not known. It matters to code that waits for the
  first message to change a photo before it is encoded.
