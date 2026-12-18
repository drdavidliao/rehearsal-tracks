Part of the method in `SKILL.md`: its rules for every job apply here too, and its index says which file holds each section number.

### 9.5 Tracks from a recording, revoiced in audio (`voiceshift/`)

When the only good audio is a publisher's practice set for other voices, revoice the
recording itself. The case this section is written from was an SSA set with piano (a
holiday swing number) turned into TTB. The piece had long spoken passages in x-noteheads,
which Cantai cannot speak, so the recording was the only source. The tools are in
`voiceshift/`; build the shifter once with `sh voiceshift/build.sh`.

**The parts and the score.** Make the revoiced MusicXML first (Step 7). Here every sung
line went down an octave: Soprano 1 became Tenor 1, Soprano 2 Tenor 2, and the Alto became
both Baritone and Bass, except in two four-bar passages where the Baritone took Soprano 2's
line. Tenors were written in treble-8vb, Baritone and Bass in bass clef. `verify.py`
check 16 should pass ("same pitch classes at every onset").

**The stems are mixtures.** The user supplied Ultimate Vocal Remover separations of the
part-predominant tracks. Each one holds every voice, with one part on top. Know three
things about them:

- **Duplicate files.** Two of the four supplied files were byte-identical: the Baritone
  and Bass tracks were the same Alto track. Check checksums first, and process each
  distinct stem once.
- **No single "others" level.** In that set's Soprano 1 track the other voices sat about
  20 dB down. In its Soprano 2 and Alto tracks Soprano 1 sat only 5–10 dB down. So a
  stem cannot be un-mixed with one ratio.
- **The publisher's muted mixes don't help.** "Balanced Voices" minus "Soprano 1 Muted"
  did not null at any gain: the residual stayed 4.7 dB under Balanced. The muted mixes
  are mixed differently.

**Shift.** `python3 -m voiceshift.shift IN OUT --pitch -12 --formant -3 --calibrate`.

- **Formant target.** The −3 (a minor third) is a figure chosen by listening in
  Logic. It is where the spectral envelope ends up relative to the original, and it
  sits in the range of men's formants against women's. Never describe it as "formants
  up a minor third". Relative to a plain octave shift that is what happens, but it reads
  backwards.
- **Engine.** Signalsmith Stretch, formant base 150 Hz. Rubber Band was measured first
  on synthetic vowels (`python3 -m voiceshift.measure vowels`, which checks itself
  against vowels built with known factors):
  - Its R3 engine's formant scale reached only 0.6–0.82 of the target on an octave
    shift.
  - Some settings dropped back to moving the formants with the pitch.
  - Its command line has no formant scale at all.
  - Correcting its output with a per-frame envelope filter needed gains of 25–40 dB.
    Whitening the source first was worse.
- **Signalsmith on synthetic vowels.** C4 to F5 landed at 0.81–0.90 against 0.841.
- **Calibrate on the real stems.** A setting of −3.0 measured −2.71 st there, and −3.3
  measured −3.02. `--calibrate` measures and re-runs once.
- **Record the measurements.** Every run prints the measured pitch (−12.0 st), envelope
  and time offset (1.5 ms). Those numbers go in the handback, not the settings.

**Bars in the recording.** `python3 -m voiceshift.bargrid SCORE ACCOMP --part Piano`.
The recording ran at exactly 120 (the print says ca. 120–126).

- **Don't match the piano's notes.** It locked 0.65 s early. A steady part matches
  itself a beat away, and the score landscape had equal peaks every beat.
- **Use the rests.** The accompaniment's rests of 1.2 s or more against the gaps in its
  onsets are unambiguous: bar 1 came out at 1.03 s, and every rest checked within 6 ms.
- **Measure the swing too.** The offbeats sat at 0.61 of the beat.

**Parts by bars.** `python3 -m voiceshift.splice OUT --base low.wav --take "24-27=t2.wav" ...`.
Each splice goes 0.3 s before its barline, inside a rest every voice shares, with 50 ms
crossfades. The tool prints both stems' levels at each splice.

**Mix.** Mix with `rehearsal_mix.py` as in 9.4, then say plainly in the handback that
each stem holds the others too. A predominant-left track has the other voices
bleeding through, at whatever level the publisher left them.

**Balance by what is heard.** The tenors sounded soft. Measure before
changing anything:

- **The shift?** `measure compare` gives brightness (2–4 kHz against 0.3–1 kHz) before
  and after. It was within 1 dB on every stem, so the processing had not dulled them.
- **The doubled low line?** `linelevels` measures each line inside each stem at its own
  harmonics. In the Balanced sum the duplicated Alto-derived stem put the low line 4 dB
  *under* Tenor 1, so it was not drowning the tenors.
- **The cause was inherited timbre.** The soprano recordings were 3.5–4 dB darker than
  the alto's. Top lines duller than the low ones read as soft. `presence --like low.wav`
  added +3.75–4.25 dB at 3 kHz (Q 0.9, zero-phase). Zwicker loudness
  (`measure loudness`, ISO 532-1) then put the tenors level with the low parts (0.0 and
  +0.3 phon) with no level trim.
- **The piano.** An octave down puts the voices in the piano's register. `audibility`
  (masking-adjusted, critical bands) showed every part needed +1.25–1.5 dB to be as
  audible over the piano as its SSA original. Since that was the same for every part,
  the accompaniment went down 1.5 dB instead: `--trim "Accompaniment=+1.95"` against the
  rule's +3.45.
- **Keep the first set.** Move it to a `v1` subfolder before remixing, and copy the
  videos' picture streams unchanged (`-c:v copy`) with the new audio.

**Videos.** `score_video.py` with:

- **`--swing`** at the measured fraction. Without it, every offbeat light comes about
  55 ms before its note.
- **`--anchor 1=M:SS.ss`** from the bar grid.
- **The recording's tempo** as the MusicXML's playback tempo (`<sound tempo>`). Left at
  the printed 123, the fit drifted 2.3 s.

Then shift the anchor until the report says the lights lead by 25–30 ms.

**Estimating.** Asked for a duration estimate up front, Claude said 3½–5½ hours. The job
took about one, and nearly all of the overrun allowance was spent on one unknown, the
choice of formant engine. The repository's mixing and video tools ran in minutes.
Estimate the known steps from their real run times, and put the margin only on the
genuinely new part. Give finish times as clock times. For a batch of several jobs, offer
the finish-time dial in `needle/` in the side panel (README there): a status script that
uses `pace.finish_times` keeps the band to the pace actually measured, not a guessed one. For a run of unlike steps
(transcribe, separate, map) use `needle/milestones.py`, and mark a step done only once its checks pass (the README's two rules).

### 9.6 A human singer's finished practice set (`mixset/`)

Some sets come from a person who sings every part and mixes it: a Balanced mix, an
accompaniment track, and a Predominant and a Muted mix per part, with no stems. Five such
sets came in at once, for songs that already had Cantai tracks and videos. Nothing in them
can be remixed, so `rehearsal_mix.py` does not apply. The deliverable is the singer's own mixes, renamed for
the chorus's posting site (`TITLE - (Tenor 1) predominant.mp3`, `TITLE - Balanced.mp3`), copied byte
for byte wherever they are already right. They are the singer's balance, not
predominant-left tracks; say so in the handback. Keep the singer's name out of this repository
like a song title.

**Line the files up first.** `python3 -m mixset.lags ACCOMP.mp3 ...` measures each file's lead at
the start and near the end. In every set the Predominant and Muted mixes ran exactly 1.000 s
(44101–44103 samples) behind the Balanced and Accompaniment files, the same at both ends: one
clock, with a second of lead-in. Every time below is on the Balanced file's timeline. A spliced
track keeps its base file's lead, and a video over a Predominant mix adds it.
**A player map timed on the Predominant stems is on their clock**, a second behind the Balanced
file, whatever the videos do with it (the Balanced score video subtracted it). On one song's
rehearsal-footage video, every script that read the player map's beat times as Balanced
seconds was a second late. At quarter = 126 a second is about two beats, so it looked like the
user's taps being two beats early. The claps stayed on 2 and 4 (moved two beats, they land on 4
and 2), and so did the onset checks. Before pairing a player map with any human-sung set's file, line the two
up by a landmark: a voice's entrance after a rest, against the map's note start. Convert the map
once, in one module that every script loads.

**The mixes do not subtract.** Balanced − Muted left the accompaniment only 15 dB down, and
even a 64-tap filter fitted between the accompaniment track and a mix left −8 to −13 dB. The
accompaniment sits at a different gain in each kind of mix (0.12 Predominant, 0.35 Muted, 0.15
Balanced). Two things do hold:
- **The Predominant mixes of one set share their accompaniment exactly.** Two of them null to
  digital silence wherever nobody sings. So a stretch of one Predominant mix can replace the
  same stretch of another: accompaniment and background voices continue unbroken, and only the
  featured voice changes.
- **The Muted accompaniment was 3× the Predominant one** (0.3513 / 0.1171; 2.99 fitted on
  another set). F = 3 × Predominant − Muted cancels it and keeps the featured voice, with a
  part that rests about 30 dB under the parts that sing. `python3 -m mixset.featured` prints F
  per hop for each part (`--wav` writes it for a pitch tracker; `--fit T0-T1` measures the factor
  over a stretch where nobody sings). Fitted over an ending where the choir still held its
  chord, the factor came out 0.18–0.37, which is wrong.

**Check every part's mix against the score, by bar.** Compute bar times from the tempo map,
read F per bar for each part, and compare with what the score gives that part. Pitch-track F
(pYIN) where two parts' mixes might hold different lines. Three kinds of fault turned up, and
none is audible until someone rehearses from the wrong track:
- **Unison pasted at background level.** On a TTBB with piano the Tenor 1 mix featured Tenor 1
  only where the tenors divide: F was 13–20 dB down in every bar the score writes the two
  tenors identically. It was audible by ear; the
  measurement matched what was heard bar for bar.
  - Fix: take the unison bars from the Tenor 2 mix, where the unison is the featured voice.
  - Joints go in rests both parts share, with 50 ms crossfades.
  - The two mixes differed in overall gain by 1.45 dB (fitted where neither tenor sings), and
    both were limited at −0.01 dBFS. Raising the Tenor 2 sections pushed 58 samples over, so
    bring the whole track to the quieter mix's level instead (`--post`).
- **Fewer parts than the chorus has.** On a revoiced TTB the set had Tenor 1, Tenor 2 and Bass.
  The Bass line was the Baritone's too, except two four-bar passages where the Baritone sings
  Tenor 2's line. Read the revoicing from the record of how the old tracks were made (the
  song's `_build` notes and revoicing script), not from memory.
  - Fix: the Baritone track is the Bass mix, with those bars from the Tenor 2 mix, spliced
    0.3 s before the barlines as in 9.5.
- **Instructions superseded after the singer recorded.** A unison number with spoken bars came as
  Tenor, Bass and "cues" mixes. Read by pitch and level:
  - **Both voice mixes:** both sang the unison line, at the same pitch, spoken bars included.
  - **Bar 22:** one mix shouted while the other held a note. The current score gives the shout
    to B2 alone and the held note to T1, T2 and B1.
  - **Bars 43–45:** both mixes sang the second line. Nobody sang the first line's rest.
  - **Built from them:** T2 and Baritone from one mix unchanged. T1 and Bass from the other, with
    T1's bar 22 from the first. For the rest in bars 43–45, the cues mix: its featured part is
    silent there, so it is everyone else at background level, exactly a part that rests.
  - **Not quite as written:** the singer ran one line's held note straight into the other's next
    word on the same pitch, so that hold ended one eighth early.
  - Put what was found and what was built in the handback, and ask the user to listen to those
    parts.

**Splice** with `python3 -m mixset.splice OUT.mp3 --base PRED.mp3 --ref BALANCED.mp3 --take
"T0-T1=OTHER.mp3[:GAIN]" [--post G]`. It allows for each file's lead and writes the base
file's timeline. Check each stretch afterwards: the new track should match its source mix there
to encoder noise (−33 to −41 dB) and the base mix elsewhere.
- **Encoder gain:** ffmpeg's libmp3lame wrote float input at 0.9700× (−0.26 dB) on the build
  used. The script measures every encode against its input and redoes it with the inverse gain.
- **Peaks:** the decoded mp3s already go above full scale (+4.4 and +5.4 dBFS in two sets). Keep
  those as they are; only a peak the splice raised above the source's needs fixing.

**Record it in the song folder** (`_notes/NOTES.md` in the set's folder): every joint in seconds,
every gain, which mix each part's track comes from, and the time map (10.4).
