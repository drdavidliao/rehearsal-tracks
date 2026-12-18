# A better piano in Sibelius, free

Sibelius's own piano sounds thin. This sets up the Salamander Grand Piano (a sampled Yamaha C5, 16 loudness levels a
note) in the free sforzando player. Done on a Mac with Sibelius 2026.6; menu names may differ in other versions.

## Get the two pieces

1. **The piano**, 1.26 GB:
   <https://freepats.zenvoid.org/Piano/SalamanderGrandPiano/SalamanderGrandPianoV3+20161209_48khz24bit.tar.xz>.
   If a download from a web page does nothing, the page's link is probably `http`, which browsers may block; this one is
   `https`. Double-click the file to unpack it and move the folder somewhere permanent: sforzando reads the recordings
   from there every time. Keep the `.sfz` files beside the `48khz24bit` folder.
2. **The player**, sforzando, from its maker: <https://www.plogue.com/downloads.html#sforzando>. Quit Sibelius, then
   install.

Use `SalamanderGrandPianoV3.sfz`. The `Retuned` one is the same recordings with the piano's stretched tuning mostly
removed: closer to a tuner above about C6, a few cents flat in the singing range.

## Set up Sibelius

1. Open Sibelius after installing: it looks for new plug-ins only as it starts.
2. Open **Play > Setup > Playback Devices**. Duplicate the configuration you use now and work in the copy.
3. Find **sforzando** in the available devices (the AU version on a Mac) and activate it. Set its sound set to
   **(None)**, so Sibelius doesn't send it other instruments.
4. Select it, click **Show**, and load `SalamanderGrandPianoV3.sfz` **in that window**. A piano loaded in the separate
   sforzando app does not count: Sibelius runs its own copy. Click a few keys to hear it.
5. **Save** the configuration, or the piano is gone next time.
6. In the **Mixer** (press M), set the piano staff to sforzando, channel 1.

## If something is wrong

- **Silent in the sforzando app:** its sample rate must match the audio interface's (both 44100 or both 48000).
- **Keys sound in the plug-in's window but playback doesn't:** the Mixer is sending the piano staff elsewhere.
- **Clicks and dropouts:** raise the buffer in Playback Devices > Audio Engine Options, to 512 or more. A small buffer
  only helps live playing.
- **Dry, like a music box:** Sibelius ignores "Ped. ad lib.". `pedal.py` writes the pedalling into a playback copy
  (SKILL.md, Step 6).

## Credit

The piano is free under CC BY 3.0: anything published with it carries the Salamander credit in [credits.md](credits.md).
