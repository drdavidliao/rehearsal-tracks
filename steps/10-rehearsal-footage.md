Part of the method in `SKILL.md`: its rules for every job apply here too, and its index says which file holds each section number.
Every MP4 is written with `mp4out.py`: the first paragraph of `10-score-video.md`.

### 10.3b Rehearsal-room footage: timing a live room to the tracks, and the traps

A phone video of a rehearsal (live piano and choir, no click, the room's own drifting tempo) under the score, either
on the tracks' clock (the room only times the picture) or on the room's own clock (the room's audio is kept, and the
tracks' voices are warped onto it). Two of these were built. The scripts are in each song's
`_build/` folder: `dance_map.py` (a time map fitted per 6 s window with an offset and a tempo ratio, picked by DP),
`stabilize.py`, `render.py`, `declick.py`, `place_bubbles.py`, `check.py`.

**The trap that cost a render: a steady groove repeats every beat, so the time map can be whole beats off while every
check passes.** On a TTBB with two tenor solos into a pop groove, the map put the score and the warped voices up to
2.1 s early (four beats) in bars 34-46. It was visible at once against the vocals. Nothing automatic
had flagged it:
- **The map and its check used the same evidence.** Both were onset cross-correlations of the full room audio. In a
  groove with claps on 2 and 4 that correlation is just as high a clap later (0.73 in the worst window), so the check
  confirmed the error. A check must use evidence the builder did not.
- **The search was narrower than the error.** `sync_check` searched ±250 ms, half a beat at q=120, so it cannot see a
  whole-beat error by construction. Search at least ±2 beats, and report each window's margin over the best lag
  outside ±0.3 s; a small margin means "ambiguous", not "fine".
- **Onsets cannot tell beats apart in a groove. Notes can.** Compare the two vocal stems' chroma at each lag
  (`pitch_sync_check.py`): a melody differs from beat to beat, where claps and piano comping don't. Its lag is coarse
  on held notes (±0.3 s), so use it to catch beat-level errors, and onsets for the fine timing.
- **The room's own vocals, not its full mix.** Separate the phone audio (htdemucs_ft: vocals, drums, bass, other) and
  check the tracks' voices against the room's vocal stem. The user judges sync by the singing, and the vocal stem has no
  claps or comping to lock onto.

**Pairing repeated events: and a lesson that turned out wrong.** This section used to say that room clapped one
clap before the written entry (bar 34 beat 4). It didn't. The user's taps put the room's first clap on bar 35 beat 2,
as written: J for 35 at MOV 89.58 (89.40 less its reaction lag), bars about 2.0 s, first clap at 89.92. The clap pins
looked right only because two errors cancelled: `clap_pins.py` read the player map as Balanced seconds when it is on
the Predominant clock, a second (two beats) later (9.6), and it paired the first clap with bar 34 beat 4, two beats
earlier. Its "Bari/Bass pickup on the 9th clap" landmark sits at bar 39 beat 1.7 by the taps. What stands: to pair
repeated events (claps, a vamp's bars), count from an unambiguous landmark that is not part of the repetition, and
put every input on one clock first. A fix that only works by agreeing with something else that is also wrong can
pass every check, so a story about what the room did needs evidence of its own (the user's taps, their word).
The tracks' own claps (the human-sung set's Claps Predominant) fall on the written beats, so they give the tracks' side of each
pair exactly.

**Other traps met on the same job:**
- **Repetitive passages fool alignment.** A 4-bar piano vamp with the voices resting got squashed into 1 s by both the
  window fit and a whole-song CENS DTW, which agreed with each other. Agreement between two methods that see the same
  repetition is not evidence. Pin both ends of a vamp from landmarks outside it (a vocal re-entry by onset correlation
  with a tempo ratio), and run a straight line between the pins.
- **Two whole-song alignments disagreeing by a second or more marks a place to look.** It does not tell you which one
  is right. List every such place and settle each from landmarks, or ask the user.
- **Whisper's timestamps on singing are not landmarks.** It put the first sung word at 0.0 s when the footage opens
  on four bars of piano intro, and spread single words over 3-4 s.
- **A clap check that assumes 2 and 4 is valid only where the claps are the written ones.** Elsewhere the room's
  drum and choreographed claps (on other beats, by design) muddy it.
- **Where the evidence stays thin, say so with the times.** Name the bars and the MOV times in the handback, so the user
  can look there first; don't call it checked.

**The fix that worked: the user taps the whole song.** (Song A; the page, the scripts and a
hand-over note for song B are in that song's
`_build/` folder.) A follow-along page plays the room recording under the dark score, two systems
at a time, after a click calibration of the headphones' delay; the user presses J on every beat 1 (Space on 2-4 is
optional). One pass of Js alone, 142 bars in about six minutes, gave the map, and the video was approved. The checks
used evidence the taps didn't: the room's claps fell a median 28 ms before the beats 2 and 4 the Js imply, and the
note check's median was −70 ms. Its worst window (0.86 s out, at the entry after a silence) had the claps
agreeing with the taps, so it was the room's singers coming in late, and the map stayed. What it took:
- **Taps right after a silence or a fermata come a reaction late** (0.18 and 0.23 s at the first claps), even with a
  note on screen saying late is fine. Replace them with the first clear events after the silence: claps, a sung onset.
- **Where the user doubts their own taps, show a spectrogram video with every sung onset numbered** (`spectro_check.py`:
  the score's bars, the clap band and the taps as a strip, a cursor moving with the sound). They pause and name the word at a
  numbered onset; the number is a measured onset, so it pins that beat to about 10 ms. Eight named onsets settled the two
  stretches they doubted.
- **On the last system, show nothing in the other slot.** The page left the system before it there, below, and it
  read as another line still to tap, casting doubt on the last taps.
- **The map's human-sung-set times must be on the same clock as the human-sung file** (9.6: a player map timed on the Predominant
  stems is a second behind Balanced). That second made correct taps look two beats early.

**Song B, the same day: the taps were right, and two other things were wrong.** (Its `_build/` folder: `tap/`, `map_from_taps.py`, a map-scan script and a tap-tweak script.)
- **The tap page must not lean on the automatic map it replaces.** The page judged each J against that map's bar
  times and lengths. The map squeezed bars 8-12, so the user's J on bar 8 was thrown out as a test press and the
  count went a bar late. At 128-131 its bar lengths were off by up to 1.8x, so a correct J looked like a double
  press, was held invisibly, and Esc dropped it. The fix: after one full pass counted one J per bar, make that pass
  the page's fixed reference for every retake; show a held J on screen; settle it at Esc, never drop it silently.
- **A warp has two sides: check the tracks' map too.** The bar-by-bar warp put the room's beat 1s (the taps) against
  the human-sung set's player map, and only the taps were checked. That map put bar 121 (a piano run, no singing) 0.5 s late, and
  the warp played its bars at 1.31x then 0.41x. It was audible as a lurch. The map report
  had flagged a 2.26x tempo jump there, and Claude called it a hold without looking: check every such flag against
  the score. Scan the tracks' map for impossible bars before rendering (the map-scan script: beats out of order,
  per-beat length outside 0.6-1.6x its neighbours). That map was also garbled through the stringendo (161-175),
  including no notes at all for a repeat's second time.
- **Where the tracks' map is bad, the user taps the tracks too: at half speed for fast passages.** At stringendo tempo
  the user's 1x taps lagged 50-170 ms.
  The same page played the human-sung track slowed 2x by rubberband with the pitch kept; track time = tap / 2,
  plus the slowed file's measured offset (17 ms). The bars then shortened evenly.
- **Tweaks to taps: an attack's first frame, not its strongest.** The strongest frame of an attack comes 30-40 ms
  after it starts, so snapping there moves every tap late. Move a tap only where exactly one clear attack lies within
  ±70 ms. Leave subdued beat 1s (the arranger's quiet opening of a stringendo) as tapped. On a slow chordal ending,
  the parts' sung beat-1 onsets beat the taps: here they caught a J 0.3 s early and one 0.2 s late.

**Smaller things that worked:**
- **Phone frames by timestamp.** Phone MOVs are variable frame rate (one: 29.645 average, `r_frame_rate` 89/3), so
  pick frames by their pts, never by index divided by fps, and decode in order: `CAP_PROP_POS_FRAMES` seeks can land
  one frame off.
- **A periodic tick in phone audio** (every 333.5 ms there): template subtraction did nothing measurable, because the
  tick's high end jitters by a fraction of a millisecond and averages away. Ducking the >2 kHz band for 7 ms at each
  tick found on the fitted grid took it from 12.5 dB above its surroundings to about 2. Measure it grid-locked, before
  and after.
- **The tracks' voices on the room's clock:** rubberband R3 with `--timemap` (source sample, target sample) from the
  map, then the lag per window against the room's vocals folded back into the map once (`refine_knots.py`).
- **Overlays never cover the score:** fit each one's own alpha shape, dilated 10 px, against the union of ink over
  every score frame shown while it is up, from full size down until a place is ink-free.
- **Write long renders as fragmented MP4** (now `mp4out.py`, Step 10: it also needs `delay_moov`, or the video runs late
  against the audio, and `-flush_packets 1`) so the user can watch while it
  renders, then remux with `+faststart` (stream copy, seconds). A plain MP4 writes its index last, so the partial file
  doesn't play until the end.
- **An audio-only fix never re-renders the picture** (any finished video, Step 10 too): when the timing is unchanged
  (a smoothed click, a level fix in the mp3), drop the new audio into the mp4 with the video stream copied
  (`-map 0:v -map 1:a -c:v copy`, the video track's timescale kept, AAC 192k as the renderer writes), then prove that
  every video packet's pts/dts/duration and bytes (`-f framemd5`) equal the original's. Tested on a 264-frame VFR
  lyric video: identical. Re-render only what changes the picture.

### 10.3c Rehearsal footage: stabilising, framing, and the phone as the clock

**Outcome first: the score overlay was dropped.** After four renders the timing was judged poor by ear in some
places, the stringendo included, and only the stacked footage with the phone's own audio was kept. Every automatic check
had passed (onsets end to end median +2 ms, 90% within 39 ms; the notes check of 10.3b found no beat-level shift but
resolves only about 0.3 s). So: for a live room against a stretched studio track, the automatic checks are necessary
and not sufficient. Before any full render, give the user a 15-20 s excerpt of the hardest passage (a stringendo, a
fermata, a groove) to judge by ear, and build 10.3b's tap-the-beats pins where they hear it wrong. The stabilising
and framing below stood.

More from the same kind of job as 10.3b (a second song; scripts and every measurement in that song's
`_build/` folder, DESIGN.md). Timing traps are in 10.3b; this is what the picture and the clock needed.

- **The phone as the master clock** was the final choice. With the tracks as the clock, the dance was retimed
  to the studio track and sped 2-3x through fermatas the room held longer. On the phone's clock the dance plays at
  its own speed; the score video is shown at the track time the map gives, and the track is stretched to it. Footage
  that starts late: the track's opening, stretched by the room's own ratio once the footage runs, with the first
  frame held, so the tempo doesn't jump when the footage starts. Smooth the map 0.5 s before stretching audio.
- **Rubberband: check the result against its map.** Here R3 (`-3`) with `--timemap` fell 265 ms behind the map after
  a 2.9x stretch and stayed there; R2 (the default) held the map to a median within 7 ms per 20 s. (10.3b's job used
  R3 without trouble.) Check every stretch by chroma DTW against the unstretched audio (`audio_check.py`).
- **`ffmpeg -ss t` on a CFR output lands on the next frame** when t sits exactly on a frame time: seek half a frame
  early in checks.
- **Stabilise on the far wall, at constant scene scale.** A similarity per frame (SIFT + RANSAC) to one wide reference,
  through rolling keyframes, then the reference at full size (SIFT is scale-free: a half-size frame matches it; scale
  the fit's linear part by the half, not by its inverse), then optical flow anchored at both ends. Register on the wall
  behind the dancers only: chairs nearer the camera move with parallax once it moves, and pulled scale and tilt.
- **Tilt from a plumb landmark** the user named (a door jamb or another true vertical), median over 3 s: all
  verticals frame by frame misread when props cross them, and the side framing leans under the camera's pitch.
- **Scale smoothed hard but never across a zoom.** The fitted scale flickered 0.6% a frame (up to 6%), which was
  nauseating to watch. A 0.4 s Gaussian lagged a fast phone zoom (2x in half a second) by 15%, and a kernel narrowed
  near the zoom still made a 9% step; smooth the steady stretches and the zooms separately (0.03% a frame where steady).
- **Check stabilisation by tracking the landmark in the output**, not by correlating the wall: the wall's look
  changes with the viewpoint, aligned or not.
- **Framing and layout:** cropped to the room's width; very wide strips,
  unmirrored on top and **mirrored at the bottom** (what people practise with, and the score's bottom half is blank
  more often), labelled "Unmirrored" and "Mirrored" in corners no score frame inks. The score's white at 0.75 over
  the footage, but its **paper fully transparent below the lowest staff line** (the ink stays: ledger-line notes and
  stems hang there; clearing the whole alpha once took them away too) whenever no system starts in the bottom half
  (group staves by system: a tall system's piano staff can cross the middle), fading over 0.4 s and in before ink
  arrives.

**A third job (2026-12-01): a room dancing to the tracks slowed by a phone app, footage over a dance-moves chart, the
tracks as the clock.** Scripts and every measurement are in that song's `_build/` folder (its footage design doc).
- **Slowed playback of the tracks themselves is easy to sync by chroma, not by onsets.** First test the slowdown
  (pitch-class histogram against the track: pitch kept, or a −5 semitone tape slowdown at 75%). Then fit
  `track = r·MOV + c` by chroma three ways: the room's vocal stem against Balanced, its instrumental against the
  Accompaniment, and the full mix. They agreed within 40 ms, with no drift by thirds of the song. Onsets correlated
  0.06 and locked to random beats: the app's crude stretch smears attacks.
- **Speed the room's speech up with the video, and take the tracks' copy out of it.** Separate the room audio,
  rubberband the vocal stem by the map's ratio (check it against the map), then subtract the tracks' own separated
  voices (magnitudes smeared ±5 frames for reverb and sync slack). At 3× over-subtraction the instructor vanished
  with the singing in the loud stretches; 1.5× kept them. Judge by whisper on the speech track alone: on the full
  mix whisper hallucinates numbers and lyrics, and its results shift between runs.
- **Whisper's DTW word times can sit seconds off at the start of a clip.** One run on a clip starting at 90 s put
  the same calls 6 s earlier than a run on the whole file. A third run, on a clip starting elsewhere, settled it.
  Use only times two runs agree on.
- **Very wide strip, one person:** at 3.2:1 and full body height, the strip is wider than the whole line of
  dancers, so zooming can't isolate one dancer. Keep the scale, narrow a lit window round them, and dim the rest
  (soft edges). A follow-cam moves the window's content with a critically damped spring on the chest point.
- **Who is who:** tracker ids swap people. Assign per frame (Hungarian) on clothing colour plus distance moved on
  the stabilised floor, with zones (crew on the platform, nobody in the front chairs). Check by eye on contact
  sheets.
- **Covering a bystander: cover the whole person** with a flat, feathered patch in their clothing colour, never
  just a part of them (a patch there points at it). Cover them in every frame they are in, standing too: insignia or
  another unwanted visual feature can be visible in various positions and postures, and posture rules ("bent over",
  kneeling spans read by eye) left gaps. Find them by
  clothing colour, not by the person labeller, hold the patch in wall coordinates through detection gaps, cut
  people in front of them out of the patch, and review the output strip by eye once a second.
  A held patch goes wrong when the person moves during the gap: it slid wholly behind a dancer who was cut out of it,
  so nothing showed and the person did. Where their colour can't be read (bent over, back to the camera), take the
  labeller's boxes that link up frame by frame with the colour detections, cover a gap by the union of the boxes at
  both ends, and make the censor check test that evidence too, not only the colour detections.
- **Fill a footage gap from a repeat:** where a run stopped before a passage that repeats earlier steps, show the
  earlier footage there, mapped beat by beat (piecewise linear on the map's beat times), with its framing and censor,
  labelled as a repeat; the instructor's calls for it may be repeated too. Ask which written version is right.
- **Start at the backing's first sound**, not at track time 0: no dead time with people waiting.
- **The instructor's spoken calls as a queue** (asked for like Dance Dance Revolution): each call enters the lane
  when it is said and reaches a NOW line on its target bar, so a call made ahead is seen to be ahead. Where the
  live call and the written sheet differ, the live call is shown and marked "≠ sheet", with the sheet's version
  beside it while it is lit.
