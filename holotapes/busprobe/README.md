# Bus probe

Finds which board pads carry I2C bus 2. What it found is in [docs/HARDWARE.md](../../docs/HARDWARE.md#inside-the-case).

[This app](HOLO/PROBE/APP.JS) switches one bus line between 0 V and 3.3 V every 3 seconds so you can find it with a multimeter. Each wheel press moves to the next phase and beeps that many times, so it works with the screen face-down: 1 beep is clock, 2 beeps is data, 3 beeps is idle. It only ever drives the pins open-drain, and it hands the bus back to the tuner when you leave it or after 15 minutes.

Run these from this folder:

```bash
python3 ../../tools/pipdev.py push HOLO/PROBE/APP.JS HOLO/PROBE/APP.JS
python3 ../../tools/pipdev.py launch HOLO/PROBE/APP.JS
```

Use the microSD socket's metal shell as ground. Unplug the battery before lifting the board or soldering.

To remove it:

```bash
python3 ../../tools/pipdev.py rm HOLO/PROBE/APP.JS
```

[All apps](../README.md)
