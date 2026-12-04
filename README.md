# Magic Wand Pip-Boy

Notes and tools for poking at The Wand Company's Pip-Boy 3000 (the Fallout 3 / New Vegas replica) over USB: how to connect, how to back it up, and how to put your own app on it.

![Hello Wasteland running on the device](docs/screenshot.png)

*Captured from the device's own screen buffer. The real screen is amber or green.*

> Unofficial. Not affiliated with The Wand Company or Bethesda. Everything here was tested on one unit. You can break your Pip-Boy doing this; back it up first.

## What was tested

| | |
|---|---|
| Device | Pip-Boy 3000, USB name `Pip_Boy 3000`, VID `0x0483` PID `0xA4F1` |
| Board (as the firmware reports it) | `SAPLING`, hardware rev 1 |
| Firmware | Espruino `2v29.421`, Wand OS `1.2.0` |
| Host | macOS, Python 3, no extra packages |

The TV-series Pip-Boy 3000 Mk V is a different board (`PIPBOY` in the [Espruino source](https://github.com/espruino/Espruino/blob/master/boards/PIPBOY.py)). Nothing here has been tried on it.

## How to connect

The Pip-Boy runs [Espruino](https://www.espruino.com/), a JavaScript interpreter. Plug it in over USB, turn it on, and it shows up as a serial port with a live JavaScript prompt.

**Option A: the official web IDE**

1. Open <https://pip-boy-tools.thewandcompany.com/ide> in a Chromium-based browser (it needs Web Serial).
2. Click **Use Pip-Boy here** and pick the Pip-Boy from the port list.
3. Type JavaScript at the prompt, for example `process.env` or `Pip.settings`.

**Option B: these scripts**

```bash
python3 tools/pipdev.py run 'process.env.VERSION'
```

The scripts find the port themselves (`/dev/cu.usbmodem*` on macOS; `/dev/ttyACM*` on Linux is wired in but untested). Set `PIPBOY_PORT=/dev/...` to pick one by hand.

**Only one program can hold the port.** If the browser IDE is connected, the scripts fail with `Resource busy`. In my testing the IDE's disconnect button did not release it; closing the IDE tab did. Check who has it with:

```bash
lsof /dev/cu.usbmodem*
```

## Back it up first

```bash
python3 tools/backup.py ./pipboy-backup
```

This copies the whole SD card, the files in flash storage, and a raw image of the MCU flash, and writes a `MANIFEST.json` with a SHA-256 for every file. It only reads from the device. Every chunk is CRC-checked in transit. It is resumable: run it again and it skips what it already has.

- Expect about 27 KB/s. A stock unit (roughly 49 MB) takes about 30 minutes.
- Leave the Pip-Boy plugged in and do not reconnect the browser IDE while it runs.
- **Do not publish your backup.** It contains copyrighted firmware, game data and audio. `.gitignore` here excludes `pipboy-backup/`.

## Check and restore

```bash
python3 tools/restore.py ./pipboy-backup verify
```

Compares every file on the SD card against the backup and lists what is missing or different. It only reads, and only checksums cross USB, so the whole card takes about 3 minutes. Expect `SETTINGS/DEVICE.JSON` and `SETTINGS/PLAYER.JSON` to differ: the device rewrites those itself.

```bash
python3 tools/restore.py ./pipboy-backup restore JS/QUESTS.JS
```

Puts named files back (or `--changed` for everything that differs). Each file is written to a temporary name, checksummed against the backup, and only then swapped into place. Add `--prefix SOMEDIR` to restore into a scratch folder first if you want a rehearsal.

What has been tested: restoring a missing file, a file with the wrong size and a file with one flipped byte in a scratch folder, and a real stock page (`JS/QUESTS.JS`) renamed away and restored, after which it loaded and rendered normally.

What this does **not** cover: the firmware and the UI code in flash. If the unit no longer boots to a prompt, this tool cannot help.

## Replacing the SD card

The card sits under the battery: remove the brown padded cuff, undo the battery door screw, lift out the battery. The board is marked "MicroSD max 32GB"; the firmware's FAT driver has no exFAT, so 64 GB and larger cards will not mount as shipped.

**Size is not the problem. Write stalls are.** The SD driver gives up on any single write that takes more than a couple of hundred milliseconds (`SD write error 4` is the driver's data-timeout code). Some cards pause that long now and then while they tidy up internally. When that happens the filesystem wedges, every later file call fails, and if it hits while the UI is saving `SETTINGS/PLAYER.JSON` the file is cut short and the unit boot-loops.

What I tried:

| Card | Prepared with | Result |
|---|---|---|
| Stock 256 MB (FAT16) | Factory | Works |
| Old 4 GB (2010) | macOS Disk Utility | Failed: write timeout, truncated `PLAYER.JSON`, boot loop |
| Samsung EVO Plus 32 GB (new) | macOS Disk Utility | Booted, passed 50 small rewrites, then a 64 KB write stalled 587 ms and the filesystem wedged |
| Same Samsung | `require("fs").mkfs()` on the device | Format itself failed at sector 1094 (284 ms stall) |
| Same Samsung | Official Factory Reset | Failed |
| onn 32 GB A1 V10 (Walmart store brand, new) | Official Factory Reset | **Works.** 50 rewrites, 64 KB and 512 KB streams all clean; slowest write 58 ms |

So: a big-name card failed and a $5 store-brand card passed. The A1/A2 and speed ratings on the packet do not predict this. The only real test is the stress test below. Buy two different brands and keep the receipt.

**Setting up a new card:** use the official Factory Reset. Hold Power + STATS for 15 seconds until the logo stays up, then on <https://thewand.co/pip-boy> click Connect, Advanced Options, Factory Reset. It formats the card and loads the current software over USB. It is also the quickest way to find a bad card, because the format alone is a heavy write.

**Then test it:** rewrite a small file 50 times and stream 64 KB and 512 KB to a scratch file, reading each back. Look for errors and for any single write over about 100 ms. Delete the scratch files afterwards.

**Then put your own data back.** Factory Reset returns your character, perk, skill and reputation picks and device settings to defaults, and removes any apps you added. From a backup:

```bash
python3 tools/restore.py ./pipboy-backup restore SETTINGS/PLAYER.JSON SETTINGS/DEVICE.JSON SETTINGS/GENERAL.JSON SETTINGS/REP.JSON \
  SETTINGS/F3_PERKS.JSON SETTINGS/F3_SKILLS.JSON SETTINGS/NV_PERKS.JSON SETTINGS/NV_SKILLS.JSON
```

Reboot straight afterwards (`E.reboot()`), before touching the controls; otherwise the running UI can save its in-memory defaults over the restored `PLAYER.JSON`. Expect `DEVICE.JSON` to differ after boot: the unit updates its clock-drift correction every time.

A stock card that has been upgraded over time also carries leftovers the current software no longer reads (for example `DATA/*/PERK.DAT` next to the `PERKS.DAT` it actually uses, and the `pipboy.bin` firmware update files). A Factory Reset card does not have them, so `restore.py verify` against an old backup will list them as missing. That is expected.

If you prepare a card on a Mac instead, copy with `cp -X` and delete any `._*` files. macOS litters them everywhere, and the ones in `APPINFO/` break the app list.

## Tools

`tools/pipdev.py`:

| Command | What it does |
|---|---|
| `run 'JS'` | Evaluate an expression on the device and print the result |
| `push LOCAL REMOTE [--force]` | Copy a file to the SD card and verify its CRC. Refuses to overwrite without `--force` |
| `rm REMOTE` | Delete a file from the SD card |
| `launch REMOTE [JSON]` | Start a holotape app, optionally with parameters |
| `shot OUT.png` | Save what the UI is currently drawing as a PNG |
| `i2cscan I2C1` or `I2C2` | List the I2C addresses that answer. Takes about 75 seconds per bus |

## Install the example app

```bash
python3 tools/pipdev.py push holotapes/hello/HOLO/HELLO/APP.JS HOLO/HELLO/APP.JS
python3 tools/pipdev.py push holotapes/hello/APPINFO/HELLO.info APPINFO/HELLO.info
python3 tools/pipdev.py launch HOLO/HELLO/APP.JS
```

It then appears on the device under **ITEMS > Misc** as "Hello Wasteland". It greets the character name set on your device and shows the clock, battery, MCU temperature, accelerometer tilt and free memory. The scroll wheel cycles the UI colour, pressing it beeps, and any mode button exits.

To remove it, delete the two files:

```bash
python3 tools/pipdev.py rm HOLO/HELLO/APP.JS
python3 tools/pipdev.py rm APPINFO/HELLO.info
```

## How apps ("holotapes") work

An app is two things on the SD card:

1. **A manifest**, `APPINFO/<NAME>.info`. JSON with `id`, `name`, `version`, `files`, `src` (the entry file) and `icon`. The Misc page lists every `.info` file it finds.
2. **An entry file**, usually `HOLO/<NAME>/APP.JS`. It must be a single function expression. The OS `eval`s it, calls it, and expects back an object with an `id` and a `remove()` function that cleans up when the user leaves.

Inside the app:

- **Drawing:** draw into the global `h`, a 480x320 Espruino `Graphics` buffer with 4 shades (colours 0 to 3). The OS copies it to the LCD on a timer and applies the palette and scanline effect.
- **Fonts:** `Monofonto14/16/18/23/28/36/96`, `Fixedsys16`, plus Espruino's built-ins.
- **Input:** `Pip.on("knob1", fn)` for the scroll wheel; `fn(0)` is a press, non-zero is a turn. Remove your listeners in `remove()`.
- **Sound:** `Pip.playSound("TAB")` for built-in blips, `Pip.audioStart("path.WAV")` for files.
- **Colour:** `setRGB(0xRRGGBB)` re-tints the whole UI. `C.GREEN`, `C.AMBER`, `C.WHITE` and `C.BLUE` are predefined.

[holotapes/hello/HOLO/HELLO/APP.JS](holotapes/hello/HOLO/HELLO/APP.JS) is commented and meant to be copied.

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
| `SD1`, "MicroSD max 32GB" | A standard microSD socket. The stock card is about 256 MB. Pulling the card and using a reader is far faster than USB for backup, restore and loading files. Not every card works: see [Replacing the SD card](#replacing-the-sd-card) |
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

[holotapes/busprobe](holotapes/busprobe/HOLO/PROBE/APP.JS) is a small app that switches one bus line between 0 V and 3.3 V every 3 seconds so you can find it with a multimeter. Each wheel press moves to the next phase and beeps that many times, so it works with the screen face-down: 1 beep is clock, 2 beeps is data, 3 beeps is idle. It only ever drives the pins open-drain, and it hands the bus back to the tuner when you leave it or after 15 minutes.

```bash
python3 tools/pipdev.py push holotapes/busprobe/HOLO/PROBE/APP.JS HOLO/PROBE/APP.JS
python3 tools/pipdev.py launch HOLO/PROBE/APP.JS
```

Use the microSD socket's metal shell as ground. Unplug the battery before lifting the board or soldering.

If the unit loses all power (battery unplugged and USB out), its clock resets to 23 October 2077.

## Things I learned the hard way

- **Wrap what you type in `try/catch`.** An uncaught error at the prompt put up an error box and the unit rebooted a few seconds later. It came back fine.
- **Stock JS files are pretokenised**, so they look like binary on disk. To read one, let the device print it: `eval(fs.readFileSync("JS/MISC.JS")).toString()`. That defines the function without running it.
- **The device sleeps after 5 minutes idle** but still answers on serial. The backup tool pokes the idle timer as it goes.
- **`pipboy.crc` is not a plain CRC32 of `pipboy.bin`.** Read `fwupdate.js` before going anywhere near a firmware flash.
- **Memory is tiny.** Reading a 46 KB file into a string and slicing it ran the unit out of memory and it rebooted. Work in chunks of a few KB with `E.openFile`.
- **Never probe many I2C addresses in one command.** A read from an address nobody answers on blocks for about 650 ms. Twenty-odd of those in a row starved the watchdog and the unit reset. `i2cscan` probes one address per command and feeds the watchdog each time.
- **The firmware calls bus 2 "external"** (`EXT_SCL` / `EXT_SDA`), but the only thing on it is the FM tuner and it reaches no connector. See [Inside the case](#inside-the-case) for where to tap it.
- **Do not hot-swap the SD card.** The unit caches the filesystem, so a card swapped in while it is on or asleep is treated as the old card, and pending writes go to the wrong one. Power it fully off with `Pip.off()` first.
- **Adding files is low risk.** Editing stock files is recoverable with `restore.py` as long as the unit still boots.

## Not done yet

- Any deliberate change to a stock file.
- Restoring firmware or flash storage.
- Linux or Windows testing.
- Actually attaching a device to I2C bus 2.
