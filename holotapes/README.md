# Holotapes (apps)

| App | What it does |
|---|---|
| [hello](hello/) | "Hello Wasteland": greets your character and shows clock, battery, temperature, tilt and memory. The example to copy |
| [busprobe](busprobe/) | Toggles the internal I2C bus lines so you can find them with a multimeter |

Each app folder mirrors the SD card: copy its `HOLO/` and `APPINFO/` files to the same paths on the card, or push them with `tools/pipdev.py` as each app's README shows.

## How apps work

An app is two things on the SD card:

1. **A manifest**, `APPINFO/<NAME>.info`. JSON with `id`, `name`, `version`, `files`, `src` (the entry file) and `icon`. The Misc page lists every `.info` file it finds.
2. **An entry file**, usually `HOLO/<NAME>/APP.JS`. It must be a single function expression. The OS `eval`s it, calls it, and expects back an object with an `id` and a `remove()` function that cleans up when the user leaves.

Inside the app:

- **Drawing:** draw into the global `h`, a 480x320 Espruino `Graphics` buffer with 4 shades (colours 0 to 3). The OS copies it to the LCD on a timer and applies the palette and scanline effect.
- **Fonts:** `Monofonto14/16/18/23/28/36/96`, `Fixedsys16`, plus Espruino's built-ins.
- **Input:** `Pip.on("knob1", fn)` for the scroll wheel; `fn(0)` is a press, non-zero is a turn. Remove your listeners in `remove()`.
- **Sound:** `Pip.playSound("TAB")` for built-in blips, `Pip.audioStart("path.WAV")` for files.
- **Colour:** `setRGB(0xRRGGBB)` re-tints the whole UI. `C.GREEN`, `C.AMBER`, `C.WHITE` and `C.BLUE` are predefined.

[hello/HOLO/HELLO/APP.JS](hello/HOLO/HELLO/APP.JS) is commented and meant to be copied.

[Back to the main README](../README.md)
