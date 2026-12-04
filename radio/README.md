# Radio stations

I wanted the Pip-Boy's radio to play actual stations, not just the FM tuner. So I patched the stock radio page. It keeps every FM control and adds a list of music stations below them, grouped by game. Each station is just a folder of WAV files on the SD card.

**No music is included.** You bring your own and convert it. Instructions are below.

If you own the games, [EXTRACT-WITH-AI.md](EXTRACT-WITH-AI.md) has the prompt I'd give an AI assistant to pull the actual radio stations and DJ lines out of your Fallout 3, New Vegas, 4 and 76 installs.

| Stock | Patched |
|---|---|
| ![Stock radio page](screens/stock.png) | ![Patched radio page](screens/menu.png) |

![Scrolling through the stations and switching between them](screens/demo.gif)

*Scrolling the list and switching stations. 2× speed, no sound.*

## What it does

- The FM controls stay on top, unchanged: Power, Seek, Threshold, Volume, RSSI.
- Below them are your stations, grouped under headers like `- FO3 -` and `- FONV -`.
- Pick a station and it shuffles the songs. The dial sweeps to that station's frequency, and the oscilloscope draws the song's waveform.
- If a station has a `DJ` folder, a DJ clip plays between songs about half the time, never two in a row.
- **The music keeps playing when you leave the Radio tab**, like FM does. Turning FM **Power** on, or unchecking the station, stops it.
- Tab clicks mix over the music. The random static burst on some tab switches is skipped while a station plays, because it would cut the song.
- Item and weapon sounds (using a stim, equipping a gun) are loaded into memory and mixed over the music, like the clicks, so the song keeps going. The Pip-Boy can only play one sound *file* at a time, so this is the only way to layer them.
- A few system sounds still take over: the torch, screen on/off, USB connect, holotape start/stop, the theme songs, and any item sound too big for free memory. They cut the song, and the next one starts after. The Pip-Boy can't resume a song partway through.
- Holotape games pause the station. It comes back on a new song about a second after you're back in the menus. The alarm does the same.
- Sleep or power off stops it, same as FM.
- **Volume** controls stations and FM alike. The stock row only set the FM input level, so it did nothing for stations. It now sets both that and the master speaker volume (the same one as Settings → Sound, which the clicks follow too), and saves them the same way.

![A station playing](screens/playing.png)

## What you need

- A backup of your Pip-Boy (see the [main README](../README.md#back-it-up-first)). This replaces a stock file.
- Python 3 and [ffmpeg](https://ffmpeg.org/).
- A microSD card reader, and a card the Pip-Boy accepts (FAT32, 32 GB max; see [SD-CARDS.md](../docs/SD-CARDS.md)).
- Your own music.

## 1. Set up the SD card

Stations live in a `RADIO` folder at the root of the card. One folder per station:

```
RADIO/
  FO3_GNR/
    001.WAV
    002.WAV
    ...
    DJ/              optional: clips that play between songs
      001.WAV
      ...
  FONV_RADIONV/
    ...
  OLDIES/            no game prefix: listed under "- MP3 -"
    ...
```

**Folder names**

- A prefix of `FO1_`, `FO2_`, `FO3_`, `FONV_`, `FO4_` or `FO76_` puts the station under that game's header. Games are listed in that order.
- A folder without one of those prefixes goes under `- MP3 -` at the end.
- The menu label comes from the `names` table in [patch_radio.py](patch_radio.py). If a folder isn't in the table, the label is just the name without the prefix.
- About 10 characters fit on screen, so keep names short.
- The dial position comes from the `freqs` table. A station that isn't in the table plays fine; the dial just doesn't move.

**Audio format**

The Pip-Boy only plays WAV: mono, 16 kHz, 16-bit PCM.

**Don't compress the music to ADPCM.** The Pip-Boy plays IMA ADPCM WAVs at a quarter of the size, and I tried it. Sounds mixed over ADPCM music come out squelched, and so does everything over 32 kHz music. Plain 16-bit at 16 kHz is the only format where stims and clicks mix cleanly. It's about 2 MB a minute, and a 32 GB card holds plenty.

**Number your files** `001.WAV`, `002.WAV`, and so on, in every folder including `DJ`. The player then keeps only the numbers in memory, not the names. That's what lets my Diamond City DJ folder hold 994 clips. Gaps in the numbering are fine. A folder with other names still works, but it loads every filename, so keep those folders small (a hundred or so files).

This converts a folder of MP3s into a station:

```bash
mkdir -p RADIO/OLDIES
n=0; for f in ~/Music/oldies/*.mp3; do n=$((n+1)); ffmpeg -nostdin -loglevel error -i "$f" -ac 1 -ar 16000 -c:a pcm_s16le -af loudnorm=I=-18:TP=-1.5 -map_metadata -1 "RADIO/OLDIES/$(printf %03d $n).WAV"; done
```

The `loudnorm` filter brings every file to the same loudness. Without it, some stations or DJ clips come out much louder than others. Use the same command for DJ clips, writing into `RADIO/<STATION>/DJ/`.

Budget about 2 MB per minute of audio. My 19 stations come to 2,673 files and 3.5 GB.

**Copying to the card**

USB is far too slow for music (a few KB/s, so hours per GB). Use a card reader. Getting the card out means opening the case.

1. Power the Pip-Boy fully off first: `python3 tools/pipdev.py run 'Pip.off()'`. **Don't hot-swap the card.** The Pip-Boy caches the filesystem and will write to the wrong card.
2. Copy your `RADIO` folder to the root of the card.
3. On a Mac, strip the hidden junk files Finder leaves behind. Pick your card's volume name:

```bash
V="/Volumes/NO NAME"
find "$V" -name '._*' -delete; rm -rf "$V/.fseventsd" "$V/.Spotlight-V100"; touch "$V/.metadata_never_index"
```

4. If the copy fails with "Read-only file system", the lock slider on your SD adapter is down. Slide it up and reinsert.

## 2. Install the patched radio page

Run these from the repo root, with the Pip-Boy plugged in and on.

1. Save the stock radio page as readable source. The device prints it for you:

```bash
python3 tools/pipdev.py run 'eval(require("fs").readFileSync("JS/RADIO.JS")).toString()' > RADIO.src.js
```

2. Patch it:

```bash
python3 radio/patch_radio.py RADIO.src.js RADIO.JS
```

3. Copy it onto the Pip-Boy:

```bash
python3 tools/pipdev.py push RADIO.JS JS/RADIO.JS --force
```

4. Restart the Pip-Boy's software so it loads fresh: put it to sleep and wake it, or run `python3 tools/pipdev.py run 'load()'`. The station player is created once per boot, so if an older version is already running, just switching tabs keeps the old one.

The patch looks for exact spots in the stock page. If Wand changes the page in a firmware update, it stops with "edit point found 0 times" rather than writing a broken page. It does the same if you feed it a page that's already patched.

**To undo**, put the stock page back from your backup:

```bash
python3 tools/restore.py ./pipboy-backup restore JS/RADIO.JS
```

## What I tested

- Wand OS `1.2.0`, Espruino `2v29.421`.
- 19 stations, 2,673 files, 3.5 GB, on an onn 32 GB A1 card.
- I dumped the stock page and patched it with the steps above. The output was byte-for-byte the page I'm running.
- With Diamond City playing (41 songs, 994 DJ clips): STAT, INV (equipping and using items), DATA, the map, a holotape game and back to Radio. The music carried through all of them, with no memory errors or reboots.

## Known issues

- **Memory is tight.** The Radio tab leaves about 2,400 of the Pip-Boy's 6,300 memory blocks free with my 19 stations. Other tabs leave more, since the player itself is small. Twice it rebooted (watchdog reset) when I reloaded the page from the console with `Pip.changeMenu()`. Switching tabs normally hasn't done it. A much longer station list will make this worse.
- An early version kept every filename in memory, and a 994-clip DJ folder ran it out ("low memory"). Numbered files fixed that. If you see that error, check that your big folders are numbered.
- **Don't push big files over USB.** Anything over about 200 KB made my Pip-Boy restart partway through the copy, leaving a truncated file. Use a card reader for audio.
- The first time you pick a station after a boot, there's a 1–2 second pause while it counts the files.
- **It changes how a few Pip-Boy functions behave** while it's loaded: the sound player (to skip the tab static and mix item sounds), the holotape loader and the page loader (to pause and resume). Nothing is changed on disk except the radio page, and a restart without the radio page puts them back.
- **Only 7 rows fit on screen.** Scroll with the wheel. The stock page drew its frame for every row, so it ran off the bottom; the patch caps it at 7.
- I don't know how far the station count can go before memory runs out.

## Why there's no music here

The songs, DJ lines and game soundtracks are copyrighted, and so is Wand's radio page. That's why this repo ships a script that patches your own copy, not the patched file.
