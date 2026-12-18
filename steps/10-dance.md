Part of the method in `SKILL.md`: its rules for every job apply here too, and its index says which file holds each section number.
Every MP4 is written with `mp4out.py`: the first paragraph of `10-score-video.md`. New sound on a finished video: "An audio-only fix never re-renders the picture", in `10-rehearsal-footage.md` (10.3b).

### 10.3 A choreography video synced to the tracks

`python3 dance_sync.py DANCE.mp4 "TITLE - Balanced.mp4" "TITLE - Balanced.mp3"
--accomp ACCOMP --bar1 B1 --beat BEAT --stack OUT1 --overlay OUT2`.

`--bar1` and `--beat` come from `python3 -m voiceshift.bargrid` (9.5).

The dance video was a choreography demo filmed to a different recording, at 120.9 bpm
against the tracks' 120.

**Mapping time.**
- **Pitch alignment didn't work.** Chroma DTW against our recording jumped by seconds.
- **A straight map.** Dance time = c + r·(ours − bar 1), with r searched around the
  ratio of the two beat periods. A range set by guess missed the right ratio and fitted
  the edge of the search.
- **Corrected by the dance recording's beats.** Each beat is paired with our nearest
  grid beat, the residual is smoothed over ±8 beats, and the map runs piecewise-linear
  through knots every 8 s. That took the opening from 110 ms off to within ±11 ms of
  our grid everywhere, at speeds of 0.986–1.004.

**Rendering.**
- **One `setpts` expression, no cuts.** Cutting into segments, retiming and joining
  drifted to 130 ms by the end, because each cut rounds to a frame.
- **Checked on the output file.** Dance frames are found in the output where the map
  puts them, to within one frame of seek rounding.

**Layouts.**
- **`--stack`:** dance above the score video, 1920×2160.
- **`--overlay`:** the score over the dance at 16:9, with the score's white and
  near-white (for compression noise) at `--white-opacity`, 0.75 there, and
  its ink opaque. The score stays fully legible. Dancers in a white studio show as faint
  figures, so offer a lower opacity if the user wants them stronger.
- **New mixes:** the picture does not depend on the audio. Re-mux with `-c:v copy`.
- **Checks:** `dance_sync.py` checks the overlay on the lower part of the frame, below the systems.
  It read one frame later than the stacked render, at all four points.

### 10.3d Practice videos drawn from step tables (`dance/`)

For a number the group has to dance: each dancer's own feet from above on a phone, everyone from above on a still floor, and the
rehearsal film as stick figures, all from a folder with a beat map and one text table of steps per dancer. `dance/README.md` has the
format, the order of work and the lessons; `sh dance/example/run.sh` makes an invented example with every check. The dance's own
folder (tables, film, names) stays outside this repository.

The main rules:
- **A landing is announced ahead and complete on the beat, and the sound is then a 32nd note late**, scaled by the speed, so the picture
  leads. Change the audio only; copy the picture.
- **Check shoe against shoe** (`toes.py`), not body against body, before anybody sees several dancers in one picture.
- **Mark guesses on screen**, and where nobody knows, ask in the video; don't invent steps. One dancer who knows the piece is the
  reference, and slips of the others are written down, not followed.
- **Check the file against the table**: pixels at each step's moment, each count and card from the beats, and the feet of every bar against a
  list typed separately.
- **Never redraw unchanged frames**: the chunk cache, then `compare.py OLD NEW`.
