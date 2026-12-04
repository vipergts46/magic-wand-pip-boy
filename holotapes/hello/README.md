# Hello Wasteland

![Hello Wasteland running on the device](../../docs/screenshot.png)

*Captured from the device's own screen buffer. The real screen is amber or green.*

Run these from this folder.

```bash
python3 ../../tools/pipdev.py push HOLO/HELLO/APP.JS HOLO/HELLO/APP.JS
python3 ../../tools/pipdev.py push APPINFO/HELLO.info APPINFO/HELLO.info
python3 ../../tools/pipdev.py launch HOLO/HELLO/APP.JS
```

It then appears on the device under **ITEMS > Misc** as "Hello Wasteland". It greets the character name set on your device and shows the clock, battery, MCU temperature, accelerometer tilt and free memory. The scroll wheel cycles the UI colour, pressing it beeps, and any mode button exits.

To remove it, delete the two files:

```bash
python3 ../../tools/pipdev.py rm HOLO/HELLO/APP.JS
python3 ../../tools/pipdev.py rm APPINFO/HELLO.info
```

[All apps](../README.md)
