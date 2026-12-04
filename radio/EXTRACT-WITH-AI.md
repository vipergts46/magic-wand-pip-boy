# Pulling the stations out of your own games, with an AI assistant

The radio patch doesn't ship any music, and it never will. But if you own the games, the radio stations are already sitting on your hard drive, locked inside Bethesda's archive files.

I got mine out with Claude as a pair programmer. It wrote the archive readers and the conversion scripts while I picked stations, listened and caught what was wrong. I'm not shipping those scripts either. Instead, here's the prompt I'd give an AI assistant to do it again from scratch. It carries everything we had to figure out the hard way, so your assistant doesn't have to.

**Only do this with games you own, and don't share the results.** The songs and DJ lines are copyrighted. This is for putting your own copy on your own Pip-Boy.

## What you need

- At least one of Fallout 3, New Vegas, Fallout 4 or Fallout 76 installed. Steam is fine.
- An AI coding assistant that can run commands on your machine (I used Claude Code).
- Python 3 and [ffmpeg](https://ffmpeg.org/).
- Disk space: the sound and voice archives run to about 22 GB across all four games. The finished stations come to about 3.5 GB.

If the games are on a different PC, share the game folder on your home network and copy the archives across. That's what I did.

## The prompt

Paste this into your assistant. Fill in the paths and the games you have.

````text
I want to build radio stations for my Wand Company Pip-Boy 3000 from Fallout games I own.
Extract the radio music and DJ lines from my game installs, convert them, and lay them
out as station folders I can copy to the Pip-Boy's SD card.

My installs:
- Fallout 3:   <path to the game's Data folder, or "don't have it">
- New Vegas:   <path or "don't have it">
- Fallout 4:   <path or "don't have it">
- Fallout 76:  <path or "don't have it">
Output folder: <path>

Write your own small Python scripts for this. Keep downloaded or extracted game files in
their own folder, separate from the scripts. Ask me before deleting anything.

OUTPUT FORMAT (the Pip-Boy is strict)
- WAV, mono, 16 kHz, 16-bit PCM: ffmpeg -ac 1 -ar 16000 -c:a pcm_s16le -map_metadata -1
- Do NOT use ADPCM or any other sample rate. The Pip-Boy plays them, but its sound
  effects come out squelched when mixed over anything but 16-bit 16 kHz.
- One folder per station under RADIO/, named with a game prefix: FO3_GNR, FONV_RADIONV,
  FO4_DIAMOND, FO76_APPALACHIA, and so on. DJ clips go in a DJ/ subfolder.
- Number files 001.WAV, 002.WAV, ... in every folder. The player keeps only the numbers in
  memory, which is what lets a 1,000-clip DJ folder fit.
- Write a TRACKS.TXT in each folder mapping each number to its source file name.

ARCHIVE FORMATS (write readers for these; zlib-compressed entries are common)
- Fallout 3 and New Vegas: .bsa, version 104. Header, folder records, file records, then
  names. A per-file size bit flips the archive's default compression. The sound archives
  are named like "Fallout - Sound.bsa" and "Fallout - Voices*.bsa".
- Fallout 4 and 76: .ba2, type GNRL. Header, then 36-byte file records, then a name table.
  Sound and voice archives are named like "Fallout4 - Voices.ba2", "SeventySix - Sounds01.ba2",
  "SeventySix - Voices.ba2", and DLC/update archives. List them all and search by path.
- Music in FO4/76 is .xwm (xWMA). ffmpeg decodes it.
- Voice lines in FO4/76 are .fuz: "FUZE" magic, a version, then the lip-sync size as a
  little-endian u32 at byte 8. The xWMA audio starts at byte 12 + that size. Strip the
  front, then decode with ffmpeg.

WHERE THE STATIONS ARE (paths inside the archives; match case-insensitively)
Fallout 3:
- GNR songs: sound/songs/radio/licensed/*_mono.wav
  DJ (Three Dog): sound/voice/fallout3.esm/maleuniquethreedog/*.ogg, skipping lines with
  "playere", "playerk" or "goodbye" in the name (those are said to the player in conversation).
- Enclave Radio: sound/songs/radio/enclave/*_mono.wav
  DJ (President Eden): sound/voice/fallout3.esm/maleuniquepresident/*.ogg, skipping
  "mq09radiopaeden", "radioenclavepa_" and "goodbye".
- Agatha's station: sound/songs/radio/violin/*.mp3
- Vault 101: sound/songs/radio/vault101/*_mono.wav
New Vegas:
- The radio songs are loose MP3s in the install (look for a "radionv" folder), not in an archive.
- Which station plays which song is in FalloutNV.esm: follow each song through the radio
  quest dialogue that plays it. Black Mountain and Mojave Music Radio share the country list.
- DJ lines: sound/voice/falloutnv.esm/maleuniquemrnewvegas/radionew*.ogg (Radio New Vegas)
  and sound/voice/falloutnv.esm/creatureuniquetabitha/radioblack*.ogg (Black Mountain).
  New Vegas voice file names include the topic, so this is easy.
Fallout 4:
- Diamond City Radio: sound/fx/mus/radio/diamondcity/*.xwm plus sound/fx/mus/magnolia/*_radio.xwm
- Classical Radio: sound/fx/mus/radio/institute/*.xwm
- Radio Freedom: sound/fx/mus/radio/minutemen/*.xwm
- Nuka-World Radio: sound/fx/dlc04/mus/radio/redeye/*.xwm plus sound/fx/dlc04/mus/jingle/*.xwm
  DJ: sound/voice/dlcnukaworld.esm/dlc04_announcer_raiderradio_npcm/*.fuz
- DJ lines for Diamond City (Travis, folder npcmtravismiles) and Radio Freedom (folder
  npcmminutemenradiovoice) are named by bare form IDs, so the file name says nothing.
  Parse Fallout4.esm to map them: records have 24-byte headers, and a 0x40000 flag means
  zlib-compressed data (a u32 uncompressed size, then the zlib stream). INFO records sit in
  GRUP type 7 groups whose label is the parent DIAL (topic). Each DIAL's QNAM field names
  its quest. Keep the lines whose quest is RadioDiamondCity or MinutemenCentralQuest.
Fallout 76 (sound/fx/mus/radio/76/...):
- Appalachia Radio: general/*.xwm
  DJ (Julie): sound/voice/seventysix.esm/w05_announcerf_radioappalachia/*.fuz
- Classical: classical/*.xwm
- Pirate Radio: pirate/music/*.xwm, with the station's fake ads (pirate/advertisement/*.xwm)
  as its DJ clips.
- Vault 76: vault76muzak/*.xwm
Look around for anything else that's clearly a station; my list isn't exhaustive.

LOUDNESS (do this, or the DJ clips will blow your ears out)
- Bring everything to -18 LUFS integrated (EBU R128; ffmpeg's ebur128 filter measures it).
- Songs: measure and set the gain per file.
- DJ folders: do NOT measure clips one at a time. Short clips measure wildly wrong, and I
  got +52 dB of gain on some. Concatenate the whole folder, measure that once, and apply
  that one gain to every clip.
- If the gain would push peaks past -1 dBFS, add a limiter (alimiter, limit 0.89).
- Write a marker file in each folder once it's leveled, and skip marked folders, so a rerun
  never boosts twice.
- Delete clips that are empty or near-silent (a few KB or less). They exist.

WHEN YOU'RE DONE
- Print each station with its song and DJ clip counts, and the total size.
- Tell me which stations you found beyond the ones listed above.
````

## Then

- Copy the `RADIO` folder to the root of the SD card with a card reader. See [Copying to the card](README.md#1-set-up-the-sd-card) in the radio README. Don't use USB: it's far too slow, and big files make the Pip-Boy restart mid-copy.
- Add a `names` entry and a `freqs` entry in [patch_radio.py](patch_radio.py) for any station that isn't already there, then install the patch as the README describes.

## What I got

19 stations, 2,673 files, 3.5 GB. Two of them, Oldies and a Fallout soundtrack station, aren't from the games at all. They're from music I already had, converted with the ffmpeg command in the README.
