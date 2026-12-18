Part of the method in `SKILL.md`: its rules for every job apply here too, and its index says which file holds each section number.

## Step 9 — Stems and rehearsal tracks

A set of **rehearsal tracks** is four kinds of mp3, and "make rehearsal
tracks" means all four (so do requests for "part-predominant tracks",
"part-left tracks" or "practice tracks"): per part, one predominant-left track
(the part loud and only in the left channel; the other voices faint and the
piano at its equal-loudness level, both left as exported, not steered; summed to
mono it is the predominant balance, 9.4); and three Balanced
tracks with every part at the same level: plain (no panning), panned (the
voices spread across the stereo field) and 3D (the voices placed around the
listener, for headphones). Sibelius does not make these.
Export one audio stem per staff, check every stem, and mix with
`rehearsal_mix.py`, which makes the whole set in one run (9.4).
Everything in this step was worked out on the solo-and-TTBB piece
(TTBB + Solo + piano) with Cantai voices; treat the Cantai findings as
observations from that session, not documented behaviour.

### 9.0 Separate a recording into stems: the usual settings

"The usual settings" for splitting an mp3 (a part-predominant track, an All Parts mix) into voices and accompaniment
are Ultimate Vocal Remover's model MDX23C-InstVoc HQ, run from the command line through `audio-separator`, without
opening the UVR app. It is installed in `~/Models/uvr` (a venv with `audio-separator` 0.48.0, and the model in
`~/Models/uvr/models`):

```
~/Models/uvr/venv/bin/audio-separator "IN.mp3" -m MDX23C-8KFFT-InstVoc_HQ.ckpt --model_file_dir ~/Models/uvr/models \
  --output_dir "SONG FOLDER" --output_format WAV --single_stem Vocals --mdxc_segment_size 256 \
  --mdxc_override_model_segment_size --mdxc_overlap 8 --normalization 1.0 --log_level info
```

`--single_stem Vocals` for the voices, `--single_stem Instrumental` for the accompaniment. Where one mp3 gives both (the S1 track gives the voices and the accompaniment), leave `--single_stem` out: one
run writes both WAVs, where two runs separate the same file twice. It writes
`IN_(Vocals)_MDX23C-8KFFT-InstVoc_HQ.wav` (or `_(Instrumental)_`) at the input's rate, 16-bit, and runs on the GPU:
a 3 min 44 s mp3 took 2 min 14 s. These match the UVR app's own saved settings (its `data.pkl`, last saved
2026-11-06): MDX-Net, MDX23C-InstVoc HQ, segment size 256, overlap 8, GPU on, normalization off. The app writes
24-bit WAV, with no model name in the file names when that option is off.

**A new instrumental for a song that has a player map.** The map's times come from the old instrumental, so the new
one is put on the old one's timeline rather than the map being remade. Done for a publisher's replacement All Parts
mp3 (2026-11-12):

- **Don't trust a whole-track cross-correlation.** The two are different renders: on the waveform the peak is weak
  (correlation about 0.2), and on the onset envelope it lands a beat or more off (one window gave 7.4 s). Take a rough
  shift from where the sound starts, then pair the strongest attacks (librosa onsets, the strongest 40%) with the
  nearest within 150 ms of it, and look at the median per section. That one held at 0.612 s ahead, to about 10 ms,
  from bar 1 to the final rit; the rit itself showed as both tracks swelling to the last chord together.
- **Match the loudness, in LUFS.** The voices' stems are balanced against the old instrumental, so the new one gets
  the old one's integrated loudness (`ffmpeg -i F.wav -af ebur128=peak=true -f null -`, the summary's `I:`), not its
  RMS. Two renders differ in tone: there the new one had far more above 6 kHz, and an RMS match (-10.8 dB) left it
  -24.6 LUFS against the old one's -23.0, which left the instrumental audibly too quiet. -9.21 dB matched.
- **Same length.** Pad the front by the shift in samples and pad or cut the end to the old file's sample count:

```
ffmpeg -i NEW.wav -af "adelay=26989S:all=1,volume=-9.21dB,apad=whole_len=OLD_SAMPLES,atrim=end_sample=OLD_SAMPLES" \
  -c:a pcm_s24le "NEW aligned.wav"
```

Then pair attacks again against the old file (the median was 3 ms) and measure its LUFS again before changing the map's `stems.I`, and keep a
copy of the old map in `_build/`. A new backing can differ in places (there, beat-by-beat hits in two bars where the
old one and the score's piano are silent): say where in the handback.

### 9.1 Export one stem per staff

**Wait until Cantai has rendered everything, then export.** Cantai renders in
the background, from bar 1 onward, after the file is opened or its cache is
cleared (its guide: "Cantai automatically re-renders just the affected
segments", https://cantai.app/sibelius), and File > Export > Audio writes only
what is rendered at that moment. The rest of the stem is digital silence, with
no warning. Playing a passage renders it on the spot, which is why live
playback can sing a phrase the export lost. Tell the user to watch for it this
way: in the Mixer (Play > Mixer, or M) the gear on a Cantai voice's strip
opens that voice's Cantai panel, and the singer's picture on its first page
has a spinning halo while the voice is rendering, with a pulsing dot beside the word
"Rendering..." near its top left corner; all three go when it is done. When one halo stops, open
every other Cantai voice's panel and check that its halo has stopped too. The
three dots at the panel's top right open a second page with the cache size,
which does not update live (leave the page and come back); a size that has
stopped growing is a second confirmation.

Measured on a TTBB with piano split into six Cantai voices, 3:39 long, all
exported with File > Export > Audio. The first set of stems, exported within
two minutes of saving the file, was missing whole runs of phrases in every
voice (Tenor 1 lost 89 s of 167 s sung), and the gaps shrank in export order,
since rendering went on between exports. Each gap started and ended on a
phrase's first syllable. After a cache clear: a Tenor 1 exported about 10 s later
sang only bars 1–3; a full-score export right after the clear held voices for
its first half-minute and was the piano stem alone, sample for sample, from
then on, and a Tenor 1 exported 25 s after that stopped at bar 22; so
exporting everything first does not fill the cache. Left alone after a clear,
with nothing played or exported, the cache grew at about 0.5 MB/s, stopped at
136.5 MB about 4.9 minutes later, and the Tenor 1 halo went out within the
same half-minute; the Tenor 1 exported then was complete, and so were all six
voices exported next. Cantai does not render the same performance twice: two
complete renders of bars 1–3 were different waveforms, so a stem cannot be
checked against a known-good copy, only against the score (9.2).

An earlier version of this file said every manual export tested came out
clean, and 9.2's "voice that stops for good" was put down to Cantai. Some of
those stops may have been exports taken before rendering finished; the
cure is the wait above, and the score check after it.

**Solo each staff and use File > Export > Audio.** Slow. Bob Zawalich's *Export Each Staff As Audio*
plug-in is faster but not trustworthy with Cantai (9.3); if you use it, check
every stem it writes. It writes WAV or AIFF only, not mp3.

The Sibelius staff faders do not change a Cantai voice's volume — they send
MIDI CC7, which Cantai appears to ignore. Balance with the per-instance Cantai
strips in the Mixer, or, better, leave the stems flat and balance in the mix.

### 9.2 Check every stem before mixing

**Run `stem_audit.py` on the whole set first**, every stem including the accompaniment,
against the MusicXML the stems were rendered from:

```
python3 stem_audit.py score.musicxml "Tenor 1=Tenor 1.wav" "Tenor 2=Tenor 2.wav" \
  "Baritone=Baritone.wav" "Bass=Bass.wav" "Piano=Piano.wav" --out "stem audit.txt"
```

It plays the score as Sibelius does (repeats and endings unrolled), lines it up with the
sum of the stems by chroma, and reports four things: the files (length, peak, clipping,
level, first sound, identical copies); every stretch of written notes that is silent in
its stem, by bar (the cache failure of 9.1); per four bars, whose written line each stem
sings (the plug-in leak of 9.3); and pairs of stems carrying the same audio where their
parts are written differently. Reading it:

- A MISSING stretch is silence across the whole stretch: a dropout. Short or partly
  sounding flags are the alignment and are only counted. A stretch silent in every voice
  stem at once is a pause or hold the alignment placed wrongly (on the Finale TTBB with
  piano, the break after a fermata at bar 135); it says so, and a listen settles it.
- "Sings another part's line" names the part it matches; "and on no other part's either"
  is audio from a staff not in the set, or a wrong render. Parts written identically in a
  stretch cannot be told apart there, and chordal parts are not checked.
- The same audio where two parts are written the same is expected (one Cantai voice on
  the same notes renders identically).

Tested on the Finale TTBB with piano: the clean set passes; the plug-in's set is flagged in
exactly the four stems whose openings were another staff's (three by name, the first as
nobody's line) and in the one identical pair; a Tenor 1 exported 10 s after a cache clear
comes back MISSING from bar 3 to the end in six stretches. About 40 s for a 3:39 piece.
Before calling a stem bad, look again at the evidence against every part's line: on that
piece a clean re-export was first condemned for matching a leaked stem, and listening
overruled it.

**Ask for the MusicXML first, once, if it is not already there.** Look in the
stems' folder and among the attachments for the MusicXML the stems were
rendered from. If there is none, before any checking, say that it is optional
but strongly advised, and why in one sentence: without it, a voice Cantai
stopped rendering (or never started) is indistinguishable from a voice that is
resting, so those silences can only be reported as questions; with it,
`stem_vs_score.py` reports them by bar as errors. Ask once. If the user
declines, cannot supply it, or is not there to answer, go ahead with the
audio-only checks below and say in the handback that the score check was not
run — NOT RUN, not silently skipped.

The case that settled this: the two-soloist TTBB, whose folder had stems
and no MusicXML. Cantai stopped rendering Solo 1 at 1:04.55 of a 4:48 piece;
Solo 2 sang on to 1:13.85, then both went to digital silence for good, as the
score says the solos do. From the audio, Solo 1's early stop and Solo 2's
correct one are the same shape: a last phrase, a reverb tail, zeros. The level
report even showed it — Solo 1 sounding 19.3 s against Solo 2's 32.6 s — and
nothing flagged it. The tracks, a 3D track among them, went out with Solo 1's
last phrase missing, and were remade after the gap was heard and the staff
re-exported.

Three failures have all been seen, and none is audible until someone rehearses
from the wrong track:

```
# peak per stem: -91.0 dB (ffmpeg's floor) means all zeros
ffmpeg -hide_banner -i "Tenor 1.aiff" -af volumedetect -f null - 2>&1 | grep max_volume

# a peak that can be ABOVE full scale (a mix before encoding): volumedetect stops
# at 0.0 dB, so read astats on double-precision samples instead
ffmpeg -hide_banner -i mix.wav -af aformat=sample_fmts=dbl,astats=measure_overall=Peak_level:measure_perchannel=none \
  -f null - 2>&1 | grep "Peak level"

# sample-for-sample copies: identical checksums are the same audio.
# Compare the opening too (-t 40): the plug-in leak copies only the first 25-38 s.
ffmpeg -loglevel error -i "Tenor 1.aiff" -f s16le - | md5sum
ffmpeg -loglevel error -i "Tenor 1.aiff" -t 40 -f s16le - | md5sum

# first entrance: when the leading silence ends; compare across the section
ffmpeg -hide_banner -i "Tenor 1.aiff" -af silencedetect=n=-50dB:d=0.3 -f null - 2>&1 \
  | grep -m1 silence_end
```

A silent stem, a stem matching another stem, or a voice entering seconds after
the rest of its section is a bad export. Re-export that staff by hand. Staggered
entrances that agree *within* a section point to the score, not the bug (check
the score when you have it): in the 2008 Sibelius TTBB both tenors came in at
10.9 s and Baritone and Bass at 3.5 s, each pair within milliseconds, where the
late-ensemble bug shifts one staff by a different 4–12 s every export.

**A voice that stops for good.** First suspect an export taken before Cantai
had finished rendering (9.1): then the gaps start and end on phrase starts and
shrink from one export to the next. Cantai can also stop rendering a staff partway
through and never resume: the last note fades out normally and the rest of the
stem is digital silence. On the two-soloist TTBB Tenor 1, Tenor 2 and
Baritone stopped at 2:48, 3:38 and 4:12 in one export while Bass sang to the
end; on an export of the solo-and-TTBB piece every voice stopped at a different point. List
each stem's sounding spans and last sound, and compare with the section partner
and with any earlier export of the same piece:

```
ffmpeg -hide_banner -i "Tenor 1.wav" -af silencedetect=n=-50dB:d=2 -f null - 2>&1 \
  | grep -oE "silence_(start|end): [0-9.]+"
```

From audio alone this is a question, not a verdict: whether Tenor 2 really rests
from 3:38 is a fact about the score, and "the other parts keep singing" does
not settle it. Report the times and ask. **When the user supplies the MusicXML
the stems were rendered from, check against it instead** with
`stem_vs_score.py`, which reads each part's notes and rests, converts beats to
seconds with the tempo marks, fits the score to the audio, and reports by bar
number every written phrase the stem leaves silent (SILENT) and every written
rest the stem fills (EXTRA, a leak):

```
python3 stem_vs_score.py score.musicxml "Tenor 1=Tenor 1.wav" "Tenor 2=Tenor 2.wav" \
  "Baritone=Baritone.wav" "Bass=Bass.wav"
```

The part names are the MusicXML `<part-name>`s. Tested on the scanned SATB octavo's stems:
clean stems all match; a Tenor 2 copy silenced from 1:40 came back as
`SILENT 1:42.2-2:54.6 (bars 38-66)`; six seconds of Baritone mixed into a
Tenor 1 rest came back as `EXTRA 1:16.3-1:19.2 (bars 28-29)`. It cannot tell two
staves with the same rhythm apart (the Baritone stem filed as Bass passed), and
it does not expand repeats.

**The line-up is anchored at the first entrances.** It used to be fitted to
every phrase onset, and on the unaccompanied TTBB, which is built from repeated "doo doot"
figures, that fit locked on 1.5 bars (2.7 s) late: every stem "matched", and
the one flag it raised, an EXTRA at the Tenor's entrance, was false. It now
takes the offset from where each part first sounds against where the score
brings it in, refines only the tempo, and prints each part's first entrance.
A part that misses the line-up by more than `--tol` is reported LATE — the
ensemble-voice bug of 9.3, which the old fit absorbed into its offset. Tested on
the unaccompanied TTBB's stems: clean stems match with the line-up at −0.05 s; Tenor pushed
5 s late came back `LATE by 5.0 s` (the old fit blamed bars 12–15); Lead
silenced from 1:20 came back `SILENT 1:24.6-1:55.5 (bars 48-65)`, the phrase
already under way at 1:20 still sounding enough to pass; four seconds of Bass
copied into the Tenor's rest in bars 57–58 came back `EXTRA` — only after
`--gap` went from 2.0 to 1.0 s, because a 4.4 s rest less 1.5 s of slack at
each end was too short to judge.

**Which stem is which part, when rhythm cannot tell.** Stems named for the
chorus's sections (Tenor 1, Tenor 2) need not match the score's part names
(Tenor, Lead), and two parts in the same rhythm pass `stem_vs_score.py` either
way round. Settle it with the first entrances (the script prints them) and the
median sung pitch of each stem; on the unaccompanied TTBB, Tenor 1 sat near G4 and Tenor 2 near
C4, so Tenor 1 was the Tenor and Tenor 2 the Lead.

**Stems rendered at different levels.** On the unaccompanied TTBB the Bass stem sang about
9 dB hotter than the other three (median level while sounding), which would
have made the Balanced track mostly Bass. Measure each stem's level while
sounding, not its mean (a part that rests less has a higher mean), and where
one stem is off by several dB, trim that stem before the mix gains and say so
in the handback. That is balancing in the mix (9.1), not evening out the
tracks' loudness (9.4).

### 9.3 What went wrong in Cantai exports

- **The plug-in leaks the previous staff's audio.** The stem exported right
  after Solo (Tenor 1) held the Solo's audio, sample for sample, for its first
  25–38 s, where the score has rests. It reproduced in five exports, with
  ensemble and single voices, with the same and different singers on the two
  staves, and with a separate Cantai instance per staff. Live playback and
  Sibelius's own File > Export > Audio of that staff were both clean.
  Workaround: export the failing staff by hand. Untested: reorder the staves,
  or put an empty staff after Solo, to see whether the leak follows export
  order; if it does, it is worth reporting to the plug-in's author.

  **It is not a rendering-timing artefact.** On the Finale TTBB with piano (six
  Otteto ensemble voices), with every voice's halo stopped before exporting, the
  plug-in gave every stem after the first the previous staff's opening, about
  21 s (bars 1–7, up to the first rest), over sung notes this time and not only
  rests: Tenor 2a sang Tenor 1's line, the Baritone the tenors', Bass a the
  Baritone's, and the first stem, Tenor 1, a basses' line from somewhere. The rest
  of each stem was right. By-hand exports of the same staves were clean. Two
  stems looked clean only because their part is written identically to the one
  before in those bars (Tenor 2a and 2b, Bass a and b).

  **How to catch it:** compare every stem's opening with every part's written line,
  not only its own, and with every other stem sample by sample (2 s windows
  correlating above 0.99 where the two parts' written lines differ). Checking a
  stem only against its own part fails both ways: a leaked line has plausible
  pitches and the right rhythm, and a clean stem can be condemned for matching a
  leaked one. That happened here, and listening overruled it.
- **Ensemble voices enter late.** With "Choir Male" (voices = 6), Tenor 1 came
  in 4–12 s after the rest of the section, by a different amount each export,
  and the individual singers were audible rather than blended. Single solo
  voices entered on time. Prefer single voices for learning tracks.
- **An export before rendering finishes is silent wherever Cantai has not
  rendered yet** (9.1): whole runs of phrases missing, in every voice, with
  sung passages in between. Wait for every voice's halo to stop.
- **The first export after a settings change can be silent.** Three stems were
  all zeros on the first run and fine on the second.

- **Cantai cannot speak.** Spoken lines printed as x-noteheads are sung on the
  notehead's pitch, badly. Speech synthesis was no rescue: eSpeak with the MBROLA
  voices is robotic, and a Piper neural voice placed word by word on the beat
  (each word synthesised alone, squeezed to fit its notes with a phase vocoder,
  a noise-based room tail added) was judged worse still. Kokoro (2026-12-17) was
  timed exactly, with no aligner and no stretching: the full PyTorch Kokoro with its
  own predicted sound lengths replaced so each syllable's vowel starts on its note
  (within one 25 ms frame), a phrase per call between rests, long notes held on the
  vowel. Neither voice was convincing, yet the American voice (am_michael) was
  wanted in the interim tracks over Cantai singing the x-notes; the British one sounded
  like a public announcement. Its natural register sat an octave under the written
  pitches (audiobook narration); Kokoro's pitch curve can be replaced too, pulling each
  syllable to its x-note's written pitch with 15% of the speech inflection kept (K 0.85),
  which gave the declaimed Sprechgesang the song wants. The speech replaces Cantai only
  under the x-notes (muted with short fades; every other sample of the stem unchanged),
  at the stem's sung loudness. Left as is: phrase-final syllables fall 15-30 dB below
  the rest. A pitch tracker misreads this voice an octave low (a faint undertone): read
  the spectrum. Whisper word times are too loose to time speech by. **Chosen over Kokoro the
  same day: DECtalk's Perfect Paul, spoken.** DECtalk takes phonemes with exact lengths
  (`[:phoneme arpabet speak on][t<70> 'ay<300> m<180> ...]`). Give it lengths only: a pitch
  on each vowel as well comes out sung. With none, it makes its own intonation, moving within
  the vowel, which is what keeps it speech; `[:dv ap 230 pr 200]` lifts it to the written
  register and widens the swings (pr 300 was too much). Cap vowels at 300 ms and leave the
  rest of a long note to a following n/m/l/ng, then silence. Call it once per clause (a comma
  inside a call adds a pause), and correct the lengths from the phoneme start times its
  library reports, which are not quite the coded ones. The tools live in the song's
  `_build/speech/` (paul_speech.py, dtphon.c, splice.py, onset_check.py; timed_speech.py for
  Kokoro). Before any of this, what worked was taking
  those bars from a real recording of the song and splicing it into the Cantai
  mix at the barlines (40 ms crossfades on the downbeats, the recording brought
  to the mix's level), then timing any video from the spliced audio: each
  section keeps its own timing, and everything after the splice moves by the
  difference in length. A singer's phone recording of the spoken lines, cut to
  the beat, is the other route worth trying before any synthesis.

### 9.3b Correct a wrong pitch in a finished stem, in audio

When a score error is a wrong pitch and nothing else (same rhythm, same words),
shift that note in the stem instead of re-exporting the staff. A re-export is a
new Cantai render (9.1), so every hand repair made to the old stem has to be
found and redone, and the new stem needs its level matched to the old one. A
shift touches half a second of audio and leaves the rest of the stem
sample-for-sample as it was. Done once, on one note a half step off in two
tenor stems (the flat on the first of two sixteenths had not been carried to
the second, which was tied over the barline); it was checked by ear and approved
for learning tracks.

1. **Find the note in the audio.** Track the pitch around the bar
   (`pyworld.dio`, 5 ms frames) and find the wrong semitone. `dio` jumps an
   octave on some frames of a tenor; `pyworld.harvest` with
   `f0_floor=200, f0_ceil=450` is steadier for the final check. Take the whole
   voiced note, not the written length: one stem held the note 80 ms past a dip
   at the nasal ending its word, and a scoop into the note from the previous
   pitch is part of the note too.
2. **Shift a window a second or two wider than the note** with ffmpeg's
   rubberband filter, formants kept:
   `rubberband=pitch=0.9438743126816935:formant=preserved:pitchq=quality:window=standard`
   (2^(-1/12), one half step down; 2^(1/12) = 1.0594630943592953 up). The filter
   compensates its own latency: sine bursts came out 1.9 ms late, and the output
   was 463 samples short at the end only, so the shifted window lines up with the
   original to within a millisecond (the phase of the output moves by about 20
   samples with where the window starts; the crossfades hide it). Measure the
   latency again on another ffmpeg build.
3. **Splice it in** with linear crossfades of 20–25 ms at each end, placed where
   the pitch changes (the end of the previous note, the start of the next), and
   the shifted audio scaled to the original's RMS over the note (the shift lost
   0.6–1.7 dB). Write the result as a new file beside the old one, same
   sample format.
4. **Check:** `harvest` reads the target semitone through the note; `stem_audit.py`
   gives the same results as before; remake the mixes (9.4) with the same
   options, and decode each new mp3 against the one it replaces: outside the
   note they differ only by encoder noise (-41 to -44 dB between two ffmpeg
   builds), and inside it they differ. The 3D track is the one whose options
   can't be read from the file: fit it the same way against a run with and
   without the trims the notes mention, and use the one that matches. Then
   remake the videos (Step 10) from the corrected score.
5. **Record it** in the song folder: the note, the window in seconds, the gain,
   and which stems the mixes now use. Keep the shift script with the song or in
   this repository; a script left in a cloud workspace is gone with it, and the
   next person has to reconstruct what was done from the notes.

A shift of more than a whole step, or of a note whose vowel or consonant is
also wrong, is a re-export.

```python
import numpy as np, soundfile as sf, subprocess
def shift_note(src, dst, t0, t1, semitones, fade=0.02, pad=1.5):
    """Shift src between t0 and t1 seconds by `semitones`, formants kept; write dst."""
    x, sr = sf.read(src); info = sf.info(src)
    w0 = max(0.0, t0 - pad)
    r = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{w0}', '-t', f'{t1 - w0 + pad}', '-i', src,
                        '-af', f'rubberband=pitch={2 ** (semitones / 12)}:formant=preserved:'
                               'pitchq=quality:window=standard',
                        '-f', 'f32le', '-ac', str(x.shape[1]), '-ar', str(sr), '-'],
                       capture_output=True, check=True)
    sh = np.frombuffer(r.stdout, np.float32).reshape(-1, x.shape[1]).astype(float)
    base = int(round(w0 * sr)); sh = np.vstack([sh, np.zeros((sr, x.shape[1]))])
    i0, i1 = int(round(t0 * sr)), int(round((t0 + fade) * sr))
    j0, j1 = int(round((t1 - fade) * sr)), int(round(t1 * sr))
    g = np.sqrt((x[i1:j0] ** 2).mean() / (sh[i1 - base:j0 - base] ** 2).mean())
    w = np.zeros(len(x)); w[i0:i1] = np.linspace(0, 1, i1 - i0); w[i1:j0] = 1
    w[j0:j1] = np.linspace(1, 0, j1 - j0)
    k = np.arange(i0, j1); y = x.copy()
    y[k] = x[k] * (1 - w[k, None]) + g * sh[k - base] * w[k, None]
    sf.write(dst, y, sr, subtype=info.subtype)
    return 20 * np.log10(g)
```

### 9.4 Mix

```
python3 rehearsal_mix.py "TITLE" out/ "Bass=Bass.wav" "Baritone=Baritone.wav" \
  "Tenor 2=Tenor 2.wav" "Tenor 1=Tenor 1.wav" [--accomp "Piano=Piano.wav"] [--trim "Bass=-9"]
```

List the voices **lowest first**: the order sets the panned and 3D layouts. It
prints every stem's level while sounding and suggests a `--trim` for a stem
several dB off the others; apply it and rerun. It writes one mp3 per part + 3 and
prints each one's peak and the gain applied. For the unaccompanied TTBB (four voices, no
accompaniment) that is seven tracks (it was eleven while each part had a predominant
and a part-left track). What it does, and why:

**The piano's level is set first, and every track uses it.** It comes out as loud,
against the choir, as it would if every stem, voices and piano alike, had been
normalized to the same integrated loudness (EBU R128) before mixing. Normalized, the
voices summed land some LU above any one stem; the script puts the piano that far
below the voices as they are (after any `--trim`), and leaves the voices alone. That
is the rule since a TTBB with piano whose piano stem came out 17 LU under the
low voices and 10 under the tenors: the tracks were too quiet in the piano, the rule
gave +14.89 dB, and it was approved by ear. Matching the piano to the average
single voice instead would have given +13.25 dB; the choir as a whole is what the
piano is heard against. The script prints each stem's loudness and the gain. A
`--trim` on the accompaniment replaces the rule, and `--accomp-as-exported` turns it
off; use either only when the user asks. Each accompaniment stem, if there are
several, is set the same way on its own.

**The predominant balance.** For each featured part: the featured voice +3 dB, every other
voice −21 dB, the piano at its level. These are the defaults;
use others only when the user asks. The other voices were at −18 dB until
the 2008 Sibelius TTBB, where they were moved to −21 dB. That lowers the other
singers only: the featured part stays exactly as far above the piano as before,
so if a part is lost under the piano, the fix is the piano level or the
featured level, not the other voices.

**Check the featured part against the piano bar by bar, and ride it up where it is lost.** One integrated
loudness per stem hides this: a tenor with a big ending is turned down for the whole song. On a ballad TTBB,
Tenor 1 stood 9 dB under the piano in the left ear at a bar marked *p*, 14 under at its worst, and under it in half the
song, while the other parts' medians were +6 to +7; it could hardly be heard. In the predominant-left
tracks only, raise the part smoothly (K-weighted, about 1.7 s around each moment, only where it sings) wherever it is less
than 6 dB over the piano; never lower it, and leave the Balanced tracks alone. Check from the finished mp3 that no bar is under
+4 dB: subtract the piano and the other voices from the left ear to get the part. Left minus right will not do, since a wide
piano's own difference read as singing at +1 dB. `rehearsal_mix.py` does not do this yet.

**Make one predominant-left track per part, never a separate predominant track and
part-left track.** Only the featured voice is steered: it is folded to mono and goes
to the left channel only, at twice its predominant gain (+6.02 dB, so +9.02 dB in
the left), and the mono sum (L+R)/2 gives it back at exactly +3 dB. Every other voice
(−21 dB) and the piano (or whatever the accompaniment stem holds, at its level) are
not steered or folded: each stem goes in as exported, stereo if it is stereo, in
both channels, and so sums to mono at its predominant gain too. Phones and Bluetooth
speakers held in the hand play mono, and they get the predominant track's balance.
With earbuds or a balance knob a singer hears their own part over the piano (left),
or the piano and everyone else without it (right), and can wean themselves off their
guide part. The other voices and the piano stay
centred; a first version put the other voices hard right.

This layout is taken from a set of human-sung tracks
made this way. Until then each part had a predominant track and a part-left track
(featured voice hard left and the others hard right, all at 0 dB), and that made twice
as many files for singers to sift through on the chorus's posting site. Make the old kinds
only when the user asks for them.

```
# featured voice -> left only at twice its predominant gain; everything else as exported
[1:a]pan=stereo|c0=1.4125*c0+1.4125*c1|c1=0*c0[a1]           # featured: 2 x +3 dB, mono-folded
[0:a]volume=-21dB[a0]                                        # each other voice, unpanned
[4:a]volume=0dB[a4]                                          # piano at its level
[a0][a1][a2][a3][a4]amix=inputs=5:normalize=0
```

(Folding to mono averages the channels, (c0+c1)/2; the doubling makes the
coefficient the predominant gain itself: 10^(3/20) = 1.4125.) Check the result: the
mono sum (L+R)/2 should equal the predominant mix of the same stems, and the left
channel minus the right should correlate with the featured stem (the other voices and
the piano cancel, apart from any stereo width of their own). On synthetic stems, through the mp3,
the mono sum had the featured voice 24.0 dB over the others, as in the predominant
mix, the right channel held no trace of it, and L−R correlated 0.996 with the featured
stem for every part (the synthetic stems were deliberately wider on the left). The featured voice alone in one channel at
+9 dB is often the loudest sample in the set, so expect the shared peak trim below to
come from these tracks more often than from the Balanced track.

**Always make a Balanced track as well:** every voice at 0 dB as exported and the
piano at its level, nothing featured. It is part of every set, not an extra.

**Always make a panned Balanced track and a 3D Balanced track as well.** Cantai
single voices come out nearly centred with a little reverb, so the plain
Balanced track puts four singers in one spot. The layouts below are the ones
settled on, by ear, on the unaccompanied TTBB. Both are standard; change them only
when the user asks.

- **Panned** (`Title - Balanced panned.mp3`): the voices evenly from 45% left
  (lowest) to 45% right (highest) — four voices at 45% left, 15% left, 15%
  right, 45% right. Constant-power pan, scaled so a centred voice keeps its
  level: at 45% the voice is 6.7 dB louder in the near channel, at 15% 2.1 dB.
  Accompaniment centred.
- **3D** (`Title - Balanced 3D, use headphones.mp3`): each voice folded to mono
  and convolved with the head-related impulse response for its direction, at
  ear height, listener facing north. The lowest voice is rear-left (135°) and
  the highest rear-right (225°); the others are spread evenly across the front
  between 10° left and 10° right — four voices: Bass rear-left, Baritone 10°
  left, Tenor 2 10° right, Tenor 1 rear-right. Accompaniment straight ahead.
  The set is the MIT KEMAR dummy head, measured with "a Realistic Optimus Pro 7
  loudspeaker mounted 1.4 meters from the KEMAR"
  (https://sound.media.mit.edu/resources/KEMAR.html), every 5° at ear height,
  and shipped inside the `slab` package (`pip install slab`; the script stubs
  out slab's audio-playback import, which needs PortAudio). The set is exactly
  left/right symmetric, so a right-hand direction is the left-hand filter with
  the ears swapped. It is loudness-matched to the panned track and then turned
  down on its own if it would clip.

  Headphones only; on speakers it is coloured and the positions collapse. A
  generic dummy head gives clear left/right but unreliable front/back, so a
  rear voice may be heard beside or even ahead of the listener. The HRTF barely
  changes past about a metre and this set has no distance setting: distance
  would come from level, direct-to-reverberant ratio and treble, and a stem's
  baked-in reverb means a voice can be pushed back but not brought closer.

Name them without parentheses: a parenthesised word is how the chorus's posting site
knows a section, and there is no section called "3D".

**Soloists and accompaniment in the 3D layout.** The layout is for the choral
parts; a solo would otherwise land by pitch order at rear-right. Place it with
`--place`: the solo-and-TTBB piece has `--place "Solo=0"` (straight ahead, with the
piano); the two-soloist TTBB has `--place "Solo 2=5L" --place "Solo 1=5R"`
(the lower soloist 5° left, the higher 5° right; the piano-and-claps stem
ahead). These have not been checked by ear; move them if asked.
Accompaniment defaults to straight ahead.

**A 3D track on its own** — for a set made before 3D was standard — is
`--only 3d`. Every mix is still measured, so the 3D track gets the same gain it
would have had in a full run; only the 3D mp3 is written. Use the same `--trim`
values the level report suggests. Made this way for five older sets, with
trims for choral stems 4 dB or more from the others: a Baritone −4.5 dB; in
one set Baritone and Bass −4 dB and both Tenors +4 dB (the Tenors sat 8 dB
under the low voices); a Bass −7.5 dB, and −6.5 dB in the same piece's
ensemble-voice set. The script builds one mix at a time, so seven 4.8-minute stems fit in about
2 GB of memory.

`normalize=0` matters. By default amix scales every input down to share the
headroom and re-scales when a stem ends early, so a track's level would depend
on how many stems went into it and would jump where one ran out. Measure every
mix's peak before encoding (`astats`, as above; `volumedetect` cannot read past
0.0), predominant-left tracks included. Only if one goes over 0 dBFS, trim all of them
by the same amount, so the tracks keep their loudness relative to one another.
The Balanced track is usually the one that goes over, because nothing in it is
turned down: on the 2008 Sibelius TTBB it reached +2.06 dBFS (686 clipped samples),
so all five tracks were trimmed 3 dB and the Balanced track landed at −1.2 dBFS
after encoding.
Do not otherwise even out the tracks' loudness.

**Filenames for the chorus's posting site:** put the section in parentheses —
`TITLE - (Tenor 2) predominant-left.mp3`. A Solo track gets no parentheses;
The posting site has no Solo section to file it under. Nor do the Balanced
tracks, which belong to no section: `TITLE - Balanced.mp3`,
`TITLE - Balanced panned.mp3`, `TITLE - Balanced 3D, use
headphones.mp3`. A soloist's track is `TITLE - Solo predominant-left.mp3`.

**Only a real section goes in the parentheses.** The posting site shows a track
whose parenthesised name is not one of the chorus's sections to *everyone*: on
a TTBB with piano whose score split Tenor 2 and Bass into a and b parts,
`(Tenor 2a)` and `(Bass b)` went to the whole chorus, and the files had to be
renamed on the posting site by hand. A division of a section keeps the section in
the parentheses and puts the suffix after them: `TITLE - (Tenor 2) a
predominant-left.mp3`, `TITLE - (Bass) b predominant-left.mp3`. `rehearsal_mix.py` does
that by default for a part name ending in a lone lower-case letter or in `upper`/`middle`/`lower`
(`(Baritone) lower`, the divisi parts of Step 6), takes
`--section "Voice=Section|suffix"` for anything else (`"Bari=Baritone|"`,
`"Bass a=Bass 1|"`), and prints the mapping; `score_video.py` reads both forms.

Choruses name their sections differently, so **propose the names and let the
user click to change them before mixing.** Use a question card (AskUserQuestion),
one question per voice, up to four per card: the proposed file name
(`(Tenor 2) a`) as the first option, one plausible alternative (`(Bass 1)` for
a Bass a, say) as the second, and the card's own free-text answer for the
chorus's real name. Ask about every voice whose name is not obviously a
standard section; plain `Tenor 1`, `Baritone` can be listed in the message
as staying as they are. Pass the answers as `--section`.

**Check what landed, not what was sent.** On the unaccompanied TTBB a file written to the
user's computer, reported as written, turned out to hold the previous version
of the same filename: the 3D track the user was told had its front voices at
10° still had them at 22.5°. File sizes and checksums do not settle it (the
mp3s written to the user's computer in that delivery each arrived about 5.8 KB larger
than they left, with the audio intact). After delivering, measure the
audio in the file on the user's computer — for a panned or 3D track, each
voice's left/right balance — and resend from a new source path if it is the old
one.

### 9.7 Credits a sound library's licence requires (`credits.md`)

`credits.md` holds the exact credit lines, each under a short name ("the Salamander credit"). Copy the line from there;
never retype or reword it. A library author's name printed because the licence requires it is the one exception to the
no-names rule in `SKILL.md`.

- **Ask which piano played** when a set's piano came from Sibelius or another sampler and nothing on record says. Add
  the credit only when that library is in the audio: a publisher's recording, Pianoteq or Sibelius's own sounds don't
  get it.
- **MP4:** a footer in small plain text, legible at phone size, clear of the music and words, on the title or end card
  for a few seconds or throughout. `score_video.py ... --credit salamander` does it: the line from `credits.md` at the
  foot of every frame, score and lyric videos, in a strip kept free for it. Look at a rendered frame to check it.
- **MP3/M4A:** the comment tag: `python3 credit.py salamander --tag FILES` writes it and reads it back, `--check` only reads.
- **Wherever it is posted:** the same line in the description.

How to install that piano and set it up in Sibelius: `piano-sound.md`.
