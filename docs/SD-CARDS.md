# Replacing the SD card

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

**Then put your own data back.** Factory Reset returns your character, perk, skill and reputation picks and device settings to defaults, and removes any apps you added. From a backup, run this from the repo root:

```bash
python3 tools/restore.py ./pipboy-backup restore SETTINGS/PLAYER.JSON SETTINGS/DEVICE.JSON SETTINGS/GENERAL.JSON SETTINGS/REP.JSON \
  SETTINGS/F3_PERKS.JSON SETTINGS/F3_SKILLS.JSON SETTINGS/NV_PERKS.JSON SETTINGS/NV_SKILLS.JSON
```

Reboot straight afterwards (`E.reboot()`), before touching the controls; otherwise the running UI can save its in-memory defaults over the restored `PLAYER.JSON`. Expect `DEVICE.JSON` to differ after boot: the unit updates its clock-drift correction every time.

A stock card that has been upgraded over time also carries leftovers the current software no longer reads (for example `DATA/*/PERK.DAT` next to the `PERKS.DAT` it actually uses, and the `pipboy.bin` firmware update files). A Factory Reset card does not have them, so `restore.py verify` against an old backup will list them as missing. That is expected.

If you prepare a card on a Mac instead, copy with `cp -X` and delete any `._*` files. macOS litters them everywhere, and the ones in `APPINFO/` break the app list.

[Back to the main README](../README.md)
