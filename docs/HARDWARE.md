# Hardware

## What's on the device

Read from the running unit, not from documentation:

| Part | Detail |
|---|---|
| MCU | 192 KB RAM, 512 KB flash; about 6300 JS variables, roughly half free at idle |
| Display | 480x320, 16-bit; the stock UI renders 2-bit and palettes it |
| Storage | About 240 MB FAT volume, plus 128 KB of flash storage holding the UI code |
| Audio | Codec, speaker enable, headphone detect; stock sounds are 16 kHz mono WAV (IMA ADPCM or 16-bit PCM) |
| Radio | FM tuner, exposed as `Pip.radio` |
| Sensors | Accelerometer (`Pip.accel`), battery voltage, MCU temperature |
| Controls | STATS / ITEMS / DATA buttons, analog mode selector, two encoders, power button |
| Lights | RGB LED, torch LED |
| I2C bus 1 (B8 / B7) | `0x10` audio codec, `0x19` accelerometer |
| I2C bus 2 (B10 / B11) | `0x10`, `0x11`, `0x60`: the three addresses of the RDA5807 FM tuner, and nothing else |
| Other | USB HID functions (`E.setUSBHID`, `E.sendUSBHID`) are present |
| Wireless | None found |

SD card layout: `JS/` (one file per menu page), `HOLO/` and `APPINFO/` (apps), `INV/`, `DATA/`, `MAP/` (Fallout 3 and New Vegas content), `SETTINGS/` (JSON), `SOUND/`, `LOGS/`, plus `FW.JS` (the core UI) and `pipboy.bin` (the firmware image).

## Inside the case

Read off the board silkscreen with the back shell removed (hardware rev 1):

| Marking | What it is |
|---|---|
| `SD1`, "MicroSD max 32GB" | A standard microSD socket. The stock card is about 256 MB. Pulling the card and using a reader is far faster than USB for backup, restore and loading files. Not every card works: see [Replacing the SD card](SD-CARDS.md) |
| `U10`, marked `5807M` | The RDA5807M FM tuner, the only chip on I2C bus 2 |
| **`R121`** | **I2C bus 2 clock (SCL, MCU pin B10)** |
| **`R122`** | **I2C bus 2 data (SDA, MCU pin B11)** |
| `TP61` | Steady 3 V. Not a bus line; probably the tuner's supply, unconfirmed |
| `TP62` | Not a bus line |
| `CN7` "USB", `TP45`-`TP48` | USB leaves the board on a 4-wire harness; the four pads beside it are presumably the USB lines (unconfirmed) |
| `CN6` | Battery plug (3.7 V 2500 mAh LiPo) |
| `CN5` "WHEEL" | Second encoder, in the other shell half |
| `CN1` "HP" | Headphone jack harness |
| `CN2` "SPEAKER" | 8 ohm 2 W speaker |
| `CN3` "ROT-SW" | Mode selector: a resistor ladder on a small daughterboard, read as an analog voltage |
| `CN4` | Unpopulated 2-pin footprint, purpose unknown |
| `SW1` / `SW2` | Reset / power |

There is no dedicated pad or header for I2C bus 2. R121 and R122 sit next to the tuner and are the practical tap points. A device added there must avoid addresses `0x10`, `0x11` and `0x60`, and the firmware runs the bus at 80 kHz.

### How the bus lines were found

With the [bus probe app](../holotapes/busprobe/), a multimeter, and the microSD socket's metal shell as ground.

If the unit loses all power (battery unplugged and USB out), its clock resets to 23 October 2077.

[Back to the main README](../README.md)
