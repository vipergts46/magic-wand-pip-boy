# Magic Wand Pip-Boy

Notes and tools for poking at The Wand Company's Pip-Boy 3000 (the Fallout 3 / New Vegas replica) over USB: how to connect, how to back it up, and how to put your own app on it.

> Unofficial. Not affiliated with The Wand Company or Bethesda. Everything here was tested on one unit. You can break your Pip-Boy doing this; back it up first.

## What's here

| | |
|---|---|
| [tools/](tools/) | `pipdev.py` (talk to the device), `backup.py`, `restore.py` |
| [holotapes/](holotapes/) | Apps for the Pip-Boy, and how apps work |
| [radio/](radio/) | Music stations on the stock radio page: patch script, SD card layout, bring your own music |
| [docs/HARDWARE.md](docs/HARDWARE.md) | What's on the board: parts, I2C buses, what the silkscreen says, where to tap the external bus |
| [docs/SD-CARDS.md](docs/SD-CARDS.md) | Which microSD cards work, and how to set up a new one |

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

## Apps

See [holotapes/](holotapes/). The quickest start is [Hello Wasteland](holotapes/hello/).

## Things I learned the hard way

- **Wrap what you type in `try/catch`.** An uncaught error at the prompt put up an error box and the unit rebooted a few seconds later. It came back fine.
- **Stock JS files are pretokenised**, so they look like binary on disk. To read one, let the device print it: `eval(fs.readFileSync("JS/MISC.JS")).toString()`. That defines the function without running it.
- **The device sleeps after 5 minutes idle** but still answers on serial. The backup tool pokes the idle timer as it goes.
- **`pipboy.crc` is not a plain CRC32 of `pipboy.bin`.** Read `fwupdate.js` before going anywhere near a firmware flash.
- **Memory is tiny.** Reading a 46 KB file into a string and slicing it ran the unit out of memory and it rebooted. Work in chunks of a few KB with `E.openFile`.
- **Never probe many I2C addresses in one command.** A read from an address nobody answers on blocks for about 650 ms. Twenty-odd of those in a row starved the watchdog and the unit reset. `i2cscan` probes one address per command and feeds the watchdog each time.
- **The firmware calls bus 2 "external"** (`EXT_SCL` / `EXT_SDA`), but the only thing on it is the FM tuner and it reaches no connector. See [Inside the case](docs/HARDWARE.md#inside-the-case) for where to tap it.
- **Do not hot-swap the SD card.** The unit caches the filesystem, so a card swapped in while it is on or asleep is treated as the old card, and pending writes go to the wrong one. Power it fully off with `Pip.off()` first.
- **Adding files is low risk.** Editing stock files is recoverable with `restore.py` as long as the unit still boots. The [radio patch](radio/) is the one stock file I've changed.

## Not done yet

- Restoring firmware or flash storage.
- Linux or Windows testing.
- Actually attaching a device to I2C bus 2.
