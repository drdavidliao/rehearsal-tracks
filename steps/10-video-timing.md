Part of the method in `SKILL.md`: its rules for every job apply here too, and its index says which file holds each section number.

## Step 10, timing — when each light comes on

Drawing and rendering are in `10-score-video.md`, and so are unrolling repeats and `--passes`. Timing a score to a commercial
recording is at the end of its 10.2; a live room is in `10-rehearsal-footage.md`.

### Timings are saved

Each time timings are worked out, for a video or for a player map, they go into a JSON file if that audio has none yet.
Each time a timing is corrected, the file is rewritten. It names the audio it belongs to, so an old file can't pass for
the current one. Look for the file before fitting anything: a map of a song that already has videos takes its times
from there (`player/make_map.py --times FILE`, `make_map_scan.py --times FILE`).

- **`score_video.py` writes it on every run that has an mp3**, `--clip`, `--stills` and `--lyrics-only` included, with
  anchors and pins applied. With no mp3 there is no measured timing and no file.
- **Where:** `_build/times/times (<mp3 name>).json` under the output folder (`-o`, or the mp3's own folder), or
  `times/` under it when the output folder is already inside a `_build`. It isn't put beside the videos because there
  is one file per mp3, and in a set rendered straight into the folder the singers get that is one for every part. When
  videos are rendered in a working folder and then copied to the delivered one, the working folder's file is the record.
- **A trial gets an `-o` of its own.** A test with other pins in the same `-o` overwrites the file, and it then
  no longer says what the finished video does.
- **What is in it:** `audio` and `score` (file names) with `audio_sha256` and `score_sha256`; `timed_by` with its hash,
  the audio that was measured (a part's mix can be timed by its Balanced track, below); `made`; `by`; and `bars`, one
  entry per bar in the order sung, so every pass of a repeat has its own: `num` (printed number), `mi` (index in the
  score, from 0), `q` (quarters), `t` (the audio second at every twelfth of a quarter, both ends). With `--swing F` the
  times are the straight beat's and `swing` holds F: an offbeat eighth sounds F of the way through its quarter.
- **Before using a file, compare its hashes** with the audio and score in hand:
  `python3 _build/times_check.py FILE --audio MP3 --score MUSICXML`. A mismatch means the timing has to be checked
  against the new audio or made again. `--same OTHER.json` compares two files' times.
- **Any other tool or hand-made timing** (a fit to a recording, a map's `--warp`, taps) is saved in the same format by
  whoever works it out; only `score_video.py` does it by itself.

### Traced and through the gate before it is called finished

Singers count rests from these videos, and replacing an uploaded set is hand work for someone else. So, before a set is called
finished or anyone is asked to upload it:

- **Trace it.** Work out afresh, for this piece, who will meet the video and how: a bass counting eleven bars of rest on a phone,
  someone who starts in the middle, someone listening without looking, the accompanist. Follow each through the piece: what they
  see, hear and do next. Bars where nothing seems to happen get the same look as busy ones. Anything waved off ("only rests",
  "only a held note") is traced first.
- **Run `light_gate.py`** on the saved timing, before rendering and on the timing the finished set saved:
  `light_gate.py SCORE.musicxml "times (...).json" MIX.mp3 --acc ACCOMPANIMENT.mp3 --sung "Tenor 1,..." --self-test`.
  It measures every bar against the accompaniment, or the mix where that is silent: lights that go back, attacks that are
  elsewhere, whole bars that are off by more than 0.1 s. Checks on sung notes miss all of these where voices rest or hold.
- **Every bar it names is settled:** corrected, or passed with `--ok BAR=reason`, the reason being a measurement. Bars listed as
  unchecked are looked at by other means or said to be unchecked. Read the self-test line: it says how many planted faults it caught.
- **What it can't judge:** speech, swells with no attack, and a figure that repeats the same pitches a beat later.
- It covers one kind of fault. It is no substitute for the trace.

### How the timing is found

**Timing is anchored the way `stem_vs_score.py` does it** (its tempo map, the
offset from where the audio first sounds against the score's first note, only
the tempo refined on onsets) **and re-anchored after every fermata.** Sibelius
holds a fermata longer than written on playback, the MusicXML does not say by
how much, and everything after it runs that much late: on the two-soloist TTBB
0.28 s after bar 34 and 0.76 s after bar 123, audible at 4:03.
The script measures each hold by aligning the score's pitch content with the
audio's (chroma every 50 ms, dynamic time warping within ±3 s of the straight
line), then fits the tempo and every hold together by least squares on the
onsets that the lights now land near. Fitted one after the other, a hold left in
the tempo fit spreads over the whole piece: a synthetic 0.6 s hold over a
barline measured 0.49 s that way, and 0.605 s fitted together. On the
two-soloist TTBB the holds came out 265 and 473 ms, the same from every mp3 to
within a few ms. A fermata counts wherever it is printed: on a note, on a rest
(bar 34 there has it on the soloists' rests and the piano's notes) or over a
barline. A fermata's own note and syllable stay lit through the hold.
Two things the fit could not do alone, both on a ballad TTBB's last line (two
fermata eighths 0.4 s apart, a caesura, then three bars of one held chord): with
no room between them to measure, fermatas less than 1.5 s apart count as one
hold, after the last of them; and where a stretch has too few onsets to refine
and one chord leaves the pitch alignment free to slide (it gave -1.1 s), the
hold is taken from the first onset after the fermata's written end (+0.76 s,
as measured by hand). A negative hold is flagged in the report as a wrong fit.

**When the fit cannot find a hold, measure it and say so: `--anchor BAR=M:SS.ss`.** On a
TTBB with piano the fit put −4.6 s on one fermata, and the stretch after it ran seconds
out: the two fermatas either side of it were only three bars apart, and the bars after it
were a repeated one-bar piano figure the pitch alignment could lock on to a bar early.
The stems settle it: the first onset after a fermata, in a stem that rests through it,
is the next bar's downbeat (there, bar 49 at 1:53.07 and bar 52 at 2:01.15, from the
piano and the voices' entrances). `--anchor` sets the offset of the stretch that bar is
in, overruling the fit, and the report says it was set by hand. Check the anchored
timing against a second entrance in the same stretch (bar 54's voices, 4.6 s after
bar 52, landed within 20 ms).

**Playback can lose time with no fermata to show for it.** On the Finale TTBB with piano the
sync check put the lights 400–575 ms ahead of the audio around bars 117–133, a stretch with
no fermata, only a tempo change and meter changes. The voices' entrances after rests pinned
it: +1.60 s to bar 118, +1.90 s from bar 122, after a bar rest ending on a double barline,
then +2.06 s and +2.21 s by bar 131. The file says nothing that explains it. An anchor
away from a fermata now starts a stretch of its own at its bar, so a run of anchors
follows the drift piecewise (`--anchor 122=2:09.78 --anchor 125=2:12.65 --anchor
131=2:18.86`); the report lists each as anchored by hand, and every 15 s window came
within 50 ms. Measure these downbeats on the piano's onsets in a window of ±0.2 s
around what the voices say: an unconstrained onset match on a repeating accompaniment
slips by exactly one beat (0.30 s at quarter = 198) and looks just as confident.

**Caesuras and the opening: measure them from entrances, and distrust the opening's move.** On
the Finale TTBB with piano, Sibelius paused about 0.4 s at each of the caesuras ending bars 1 and
3, so the voices entered +0.00 s, +0.42 s and +0.82 s against the tempo in bars 1, 3 and 5. The
script lit bars 1-7 as one stretch and moved it +808 ms "to agree with the pitch alignment of the
opening", exactly one beat at quarter = 74: the lights were a beat late in bar 1, and the 15 s sync
windows could not see it. Treating caesuras as holds did not rescue the fit: it put +814 and -6 ms
on the two where the entrances say +420 and +400, and a -2.0 s hold on a later one. What worked:
the first attack after each rest, in the voice stems (a rise of 15 dB within 5 ms frames), then
`--anchor` at the downbeats between (`1=0:00.00 2=0:03.66 4=0:10.55`). Onset matching and chroma
both fail here in the same way as on a repeating piano figure: on a steady rhythm they fit a beat
away just as well.

**An anchor holds one offset until the next anchor; it is not a line between bars.** On a human-sung
TTBB set (17 Dec 2026) the lights ran 0.3-0.6 s ahead after held words, where the singers
took time before moving on. A fit that put one anchor per bar, assuming the lights between two
anchors move in proportion, left the bar's later beats 0.2 s late: every note in an anchored bar
moved by the downbeat's offset. What worked: read each note change off the parts' pitch contours,
put an anchor on every one that needs moving (`--anchor 91+1=3:43.38`, BEAT in quarters) at the
arrival less 70 ms, and an anchor on the next downbeat at its old time, to the millisecond
(`92=3:44.573`), so nothing after it moves; then compare every light start against the old
timing. An arrival detector that searches a window round the light catches the previous or a
scooped pitch near a held note; read the contour there.

**Time a word to its consonant, not to where the vowel reaches pitch (rule since 17 Dec 2026).** A singer places
a word where its consonant starts. Where a word starts with a stop ("p", "t", "k") or with a vowel right after a
word ending in one, the voice cuts off for the closure 0.1-0.2 s before the vowel's pitch arrives (plus any
break or glottal stop). Lights timed to the pitch arrival in a TTBB slowing looked late; lights 0.12-0.2 s early
looked closer. What was right: the first 10 ms where each part's Predominant level falls 5 dB under the 50 ms
before it (the closure), median over the parts, less 30 ms. A pitch-arrival check will then read those words
0.2-0.3 s EARLY; that is expected, so say so in the notes rather than move the lights.

**Every pass of a repeat is timed on its own: measure and pin each pass (rule since 17 Dec 2026).** Whatever
repeats (repeat signs with `times`, first and second endings, D.S./D.C. returns), never assume the singers take each
pass in the same time. In a slow chordal TTBB piece of 32 written bars, four passes of a four-bar repeat agreed
within 0.13 s except one beat of the last pass, where the soloist moved 0.85 s sooner and held it longer. Timing
shared by every pass (tempo marks, anchors on a bare bar number) lit that beat 0.85 s late. The score on screen stays
as printed (one repeat sign); the timing is per pass:
- `--pin "BAR+BEAT@PASS=M:SS.ss"` (repeatable) or `--pins FILE.json` (`[bar, beat, pass, seconds]` rows): a measured
  moment, BEAT quarters into the bar (`2/3` for a triplet), on the PASS-th time that written bar is played. Between
  two pins the lights move in proportion. Before the first pin and after the last, the fit runs, shifted to meet them.
  The fit's own report (the pitch-alignment and onset checks) is run on the pinned lights.
- A bar played more than once must name its pass, in `--pin` and in `--anchor` (`BAR@PASS=`). The script stops
  otherwise, since a bare bar number used to mean the first pass, silently.
- The run prints how many repeated bars are pinned in every pass. It warns when some passes of a bar are pinned and
  others are not, and when the score repeats and no pass is pinned at all.
- Measuring pins: each moment where a part changes pitch, as the median of the changing parts' pitch arrivals (a
  global pitch alignment of all the parts first, so no search window limits the error), less 30 ms. A same-pitch
  re-attack has no pitch change: it falls in proportion, or is pinned by hand from its energy dip and rise. A lone
  part's reading off the line through its neighbours is dropped, unless another part changes pitch there too (then
  the singer really moved). Done for human-sung sets by an `eventmap.py` → `pins.py` pair kept in the season's
  `_build/` folder; checked there by `pincheck.py` (lights on the pins) and `arrivalcheck.py`.
- **A sync check must count what it cannot match.** The old per-20 s check took only onsets within ±100 ms of a light
  and dropped the rest uncounted, so bars lit 2.2–3.7 s late passed. `arrivalcheck.py` counts a change it cannot find
  as a MISS and fails the song. Its self-test moves the lights by known amounts and must fail them.

**Where a hard consonant leads, the lights look late.** In a stretch of staccato shouts (a
one-word refrain on accented quarters at half = 138) the voices' attacks landed 42 ms before
their lights, while everywhere else the voices came 0-30 ms and the piano 15-25 ms after. That
stretch was audibly off, and it was the only one where the sound led the
picture: sound early is noticed sooner than sound late. An anchor 35 ms earlier over those bars
(and one after them to restore the offset) put the lights just before the attacks. Measure it
per section, as the median of each note's nearest audio onset within ±100 ms of its light (less
than half a beat), per stem, voices and piano apart.

**The last fermata: the lights stay on until the sound stops.** A piece that ends on a
fermata has a stretch after it with no onsets, holding only the final note's end, and it
keeps the offset of the stretch before it. It once kept the fit's value instead, which the
anchors had not moved, so the last bar's lights ended 6 s before they began and the final
chord never lit. Playback also holds the final fermata as long as it
likes (3 s past the written length there), so every note or syllable that ends with the
score stays lit until the audio drops below -50 dBFS. Check the last bar in a still before
rendering.

**The drift check is aligned around the lights, not the straight line.** The pitch
alignment looks ±3 s either side of what it is centred on. After three fermatas each
held about 1.15 s the lights were 3.5 s from the straight line, and the check, centred
there, locked on to the wrong bar of the piano figure and reported the lights 6.3 s
behind when they were right. Centred on the lights it reads within 50 ms throughout.

**A predominant mix is timed by its Balanced track.** The level-threshold
anchor misreads a predominant mix whose first entrance is by a voice 21 dB
down: on the barbershop-voiced TTBB the Tenor 1, Tenor 2 and Baritone mixes
anchored 0.06-0.1 s late, and their tempo, fitted from that anchor on onsets
that are mostly the featured voice's consonants, drifted from 50 ms behind to
50 ms ahead. Every mp3 of a set made by `rehearsal_mix.py` is sample-aligned, so
when `TITLE - Balanced.mp3` sits beside a `TITLE - (V) predominant-left.mp3` (or an
older set's `predominant.mp3` or `part-left.mp3`; a soloist's too, `TITLE - Solo predominant.mp3`, whose own fit
put a -1.1 s hold on a ballad's last fermata), is the same length and its level envelope lines up with it
(0 ms of lag within +-0.3 s), the script times the mix by the Balanced track and
says so in the report; the audio check on the mp4 is still against the mix's own
audio. Without a Balanced track, the pitch alignment of the opening overrules
the threshold anchor when they differ by 30 ms or more, and the tempo is refitted
from there.

**Target: the lights 25–30 ms ahead of the sound, section by section.** Seeing is slower
than hearing, so a light a little before its note looks right; 25–30 ms
of lead looked right on the Finale TTBB with piano. Sound before the light is what shows. The
15 s pitch-alignment windows below cannot see a beat's error in a short passage, or a 40 ms
lead of the sound over one stretch: measure per section too (the median of each note's
nearest onset within ±100 ms of its light, voices and accompaniment apart) and anchor any
section outside the target.

**Measure drift against pitch, not against the nearest onset.** The first
version matched every light to the nearest onset in the audio within 0.35 s and
reported the median per 15 s; it read the 0.76 s lag as −2 ms, because with a
piano in sixteenths there is always an onset near enough, and the same check on
the finished mp4s was fooled the same way. Matching the onset pattern over a few
seconds fails too: a steady groove matches itself a beat away. Pitch content
tells repeated bars apart. The report now gives each fermata's hold and the
lights against the pitch alignment per 15 s (within 85 ms everywhere on the
two-soloist TTBB, under two 50 ms steps), naming the bar of any stretch 100 ms
out; ignore the last few seconds, where only reverb is left. Each finished mp4
is checked for what the file itself can go wrong on: its audio against the mp3
(0.0 ms) and every frame's time against the time it was meant for (exact).
All of it goes on record (`10-score-video.md`, "Every check goes on record").

### 10.4 Old videos retimed onto new audio (`mixset/`)

When a song already has its follow-along videos and new audio arrives in a different
performance (a human singer's set, 9.6), the videos do not need redrawing. Every frame of a
`score_video.py` video belongs to a moment of the old audio. So move each frame's start through
a time map from the old audio to the new, and encode again over the new mp3:

```
python3 -m mixset.retime "OLD - (Tenor 1) predominant.mp4" knots.npy "NEW - (Tenor 1) predominant.mp3" OUT.mp4 --lag 1.0
```

- **Cost:** about 7 s a video, against minutes for a render; 82 videos (score, lyrics and lyrics
  iPad for 28 mp3s, plus three dance composites) in a few minutes.
- **What can be retimed:** anything timed to the old audio. The memorization videos (10.2) and
  the dance composites (10.3, `--tune film` for 30 fps of motion) went through the same map as
  the score videos; the dance stays with the music because it was already synced to the old
  audio.
- **Frames:** frames that land in one millisecond keep the later. Frames mapped before zero
  collapse into the first: the new audio started 1.2 s sooner on one set, and the old intro's
  first second went.
- **Same picture, other audio:** a song whose old videos have no per-part versions (the
  one-staff memorization video) gets its one picture over every part's mp3.

**The time map** (`python3 -m mixset.timemap`, old seconds → new Balanced seconds) comes from
the audio, not the score:
1. `dtw` for the coarse path.
2. `refine` to correct it by onset cross-correlation in 3 s windows every 0.5 s.
3. Run both twice: old accompaniment stem against the new accompaniment track (sharp where the
   piano plays), and old Balanced against new Balanced (needed where the piano rests).
4. `build` keeps windows correlating 0.5 or more and drops outliers more than 60 ms from their
   neighbours' median.

Where the two performances follow the same tempo map, that is the whole job. On one set the
offset held at −1.155 s within 10 ms for two and a half minutes; the singer's accompaniment was
another recording at the same tempo. The rest needs looking at, in a plot of new − old against
old, and hand pins for what the windows cannot see:
- **A tempo the old render ignored.** The old render played q=66 throughout; the singer played
  16 bars at about q=76 and came back. That is a straight segment between the two bars' times,
  which onsets confirmed to a 2 ms median. The drift shows as a steady slope in the plot.
- **A rit., a fermata or a breath taken differently.** At the end of a TTBB with piano the piano
  rests for three bars, the windows find nothing, and DTW on the voices wandered. Pin the
  featured part's notes one by one from its pitch track (F, 9.6) against the old stem's. Pin the
  piano's re-entry and each eighth of the rit. from onsets. The singer took a 2 s breath the
  render does not have; the map stretches the rest to cover it.
- **A spliced old track.** An old track built from a film soundtrack in its middle bars has
  bar times of its own. Pair them, bar by bar, with the new performance's bars.
- **The end.** Pin where the sound stops (−50 dBFS) in each, so the last chord stays lit as long
  as it sounds. Then pin file end to file end.

`timemap local OLD NEW O0 O1 N0 N1 --png` aligns one stretch with both ends pinned
and draws both chromagrams. A passage DTW found jumpy could be read off the picture as a constant
offset.

**Check, and compare with the old video.**
- `python3 -m mixset.check frames RESULT.json MP3`: every frame where planned (0.0 ms in every
  video) and the audio not shifted (0.0 ms).
- `python3 -m mixset.check sync VIDEO MP3`: the lights against the sound, per 20 s, as the median
  of the nearest onset within ±100 ms. Its numbers are this detector's, so read them against the
  old video on its own audio (+0 to +21 ms on these songs).
- **What it found:** maps built on the accompaniment left two sets' lights 13–18 ms later than
  the old videos, up to 35 ms in places. A singer's consonants come ahead of the piano, and
  sound before light is what shows (Step 10). Moving the map earlier per 15 s window by the
  difference brought them to +4 and −3 ms against the old +5 and +4.
- **Stills:** look at a few at the hand-pinned moments, old against new.
