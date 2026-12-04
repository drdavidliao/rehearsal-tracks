# Practice videos for a dance number

For a group that has to learn steps to a recording. Three kinds of video, all from one folder of plain text:

- **Your own feet** (`feet.py`): each dancer's shoes as they see them looking down, for a phone held flat like a tray. The
  picture is fixed to the body: turn, and the floor turns under you. Steps slide down a lane to a NOW line; turns are announced with
  a count.
- **Everyone from above** (`floor.py`): all the dancers on one floor that does not move, with the next landings as outlines that
  fill up to the beat. Life size if a projector throws it on the floor.
- **The rehearsal film** (`footage/`): phone footage held still, framed, mirrored and laid on the song's clock, as stick figures
  or as it is, with a person covered who should not be in it.

`example/` is an invented dance for three made-up dancers, with a click track and a phone film that code draws. Nothing in it is
anybody's choreography. To see everything, from the repository's folder:

    sh dance/example/run.sh            # about 5 min: the click track, the videos, every check
    sh dance/example/run.sh film       # also the invented film and the tools for footage, about 5 min more

or one piece at a time:

    python3 dance/example/make_click.py
    python3 dance/feet.py dance/example A
    python3 dance/check_feet.py dance/example A
    python3 dance/floor.py dance/example
    python3 dance/check_floor.py dance/example

Needs Python 3.11, `numpy`, `scipy`, `opencv-python`, `pillow`, `ffmpeg` with libx264, fontconfig and one of Carlito, Lato, Liberation
Sans, Arial or DejaVu Sans; `rubberband` for slowed videos, `rsvg-convert` for `hold_phone.py`, and for a real film a joint detector
(`footage/pose.py` uses `ultralytics` and one of its pose models; neither is included, and `ultralytics` is AGPL).

Keep your own dance's folder outside this repository: it names people, and a film shows them.

## The input

A folder with `dance.toml` and a step table per dancer. `example/` has every kind of line in use.

    title = "Example dance"
    sound = "click.wav"              # anything ffmpeg reads
    lead_in = 3.0                    # s before bar 1, for the title card
    [beats]
    map = "player map.json"          # {"bars": [{"num": 1, "beat_t": [...], "end_t": ...}]}, as player/make_map.py writes;
                                     # or, for a steady tempo:  bpm, beats_per_bar, bars, first (s of bar 1 beat 1)
    [room]
    width_ft = 18                    # width of the picture from above; left out, it is fitted.  middle = [x, y] likewise
    [[dancers]]                      # in the order of the line
    name = "A"
    steps = "A.txt"
    colour = "#f0c24a"

**Room**: feet, from above, audience at the top. x = to the right of somebody facing the audience, y = towards the audience. Angles in
degrees, clockwise: 0 faces the audience, 90 faces +x, 180 has the back to it. **Moments** are BAR:BEAT, `3:2.5` is the second half of
beat 2.

One line per thing, in any order; `#` starts a comment:

| Line | |
|---|---|
| `start X Y [FACING]` | where the dancer stands before the first step |
| `step 3:1 R X Y [TOES] ["word"] [@source]` | a step with weight. TOES = degrees out of the body's direction, + to the right |
| `tap`, `kick` | the same without weight; `kick` leaves the foot in the air |
| `hop`, `swivel` | both feet at once: one line for each foot |
| `slide` | a foot ends up somewhere with nothing to dance |
| `turn FROM TO DEGREES ["WORD"] [path]` | the BODY turns, + to the right. With a word it is announced; without, it just happens. `path` = a walk round somebody: the path is drawn and no arc |
| `do FROM TO "text"` | the headline. One that starts in CAPITALS is yellow |
| `cue 1:4 CLAP`, `count 12:1 "hop"` | a word in the lane; a count of 4 before a moment. Announced turns have theirs |
| `heel R FROM TO` | weight on the ball of that foot |
| `wait FROM TO "WAIT" "who dances" "then"` | an hourglass and the beats left, over the parked feet |
| `free FROM TO "DO WHAT YOU LIKE" "who" "then"` | the same, for a solo without set steps |
| `ask FROM TO "ASK C" "the question"` | nobody knows these bars yet: the question and a count, no invented steps |
| `partner 1:1 B` | from here on B is always pointed out |
| `near FROM TO B` | these two stand foot against foot on purpose |
| `card "text" [!]` | on the title card; `!` in red, for "not this one" |
| `copy [WHO] 1-4 to 5 [mirror] [rotate DEG] [move X Y]` | bars danced before or by somebody else: mirrored left to right, then turned about the room's middle, then moved |

`@seen`, `@sheet`, `@guess` at the end of a step say where it comes from. A guess gets a "?" in every video, and `check_steps.py` lists
them all.

`expect.txt`: the feet of every bar, `A 1 RLRl LRLr ...`, capital with weight, small without. Type it from the film or the notes, not
from the table; it is what the tables are checked against.

## The order of work

1. Beats first: a map of the recording (`player/`), checked by ear, or a tempo.
2. Read the steps: from a film of somebody who knows them (`footage/sheet.py` prints every picture's bar and beat), from notes, from asking.
   Write where each came from.
3. `check_steps.py`, and `table.py` to read the table back. Then stills (`--still 5:2 5:3 out.png`) of every turn and crossing, then the video.
4. `apart.py`, `floor.py`. Look at it once from start to end.
5. `check_feet.py`, `check_floor.py` on the finished files.
6. Put what is still open to whoever knows, as a clip with the options stacked (`options.py`).
7. After a change: the table, `apart.py`, `check_steps.py`, the videos (only the changed seconds are drawn), the checks, and
   `compare.py OLD NEW` to see that nothing else moved.

For a film: `film.toml` beside `dance.toml` (see the example's), then `footage/sync.py`, `pose.py`, `stabilise.py`, `people.py tracks`,
name the tracks in `film.toml`, `people.py name`, `strip.py`, `check_strip.py`, and look at every review sheet.

## The scripts

| | |
|---|---|
| `table.py` | reads the input; where every foot and body is at any time. Everything else uses it |
| `feet.py DANCE WHO` | one dancer's own feet. `--bars 5-8`, `--speed 0.75`, `--still` |
| `floor.py DANCE` | everyone from above. The same options, and `--no-apart` |
| `draw.py`, `render.py` | colours, fonts, the shoe; the chunk cache and the sound |
| `check_steps.py` | the tables: weight alternates, feet as in `expect.txt`, no crossed or stacked feet, step lengths, copies that start facing the wrong way, collisions |
| `check_feet.py`, `check_floor.py` | read the finished video back and compare its pixels, and its sound, with the tables |
| `toes.py`, `apart.py` | does anybody step on anybody; moves landings by the least that stops it |
| `options.py` | two or three versions of a passage stacked, "1st option", "2nd option" |
| `late_audio.py` | puts another video's sound later without touching the picture |
| `small_copy.py`, `compare.py` | a copy under a size limit; which frames of two versions differ |
| `hold_phone.py` | the picture that says how to hold the phone |
| `footage/sync.py` | where the song is in a film, and at what speed it was played |
| `footage/pose.py`, `stabilise.py`, `people.py` | joints; the room held still on its wall; one name per continuous track |
| `footage/strip.py`, `cover.py`, `check_strip.py` | stick figures or footage on the song's clock; the patch; reading it back |
| `footage/sheet.py` | contact sheets by bar and beat, whole frames, one dancer, or only their shoes; `--other` for a film without the song |
| `footage/against_table.py` | facing and place on the film against the tables, to find mistakes and slips |
| `example/make_click.py`, `make_film.py`, `check_film.py` | the example's sound and film, and the film tools against what is really in it |

## What was learned

**The picture.**
- A landing is shown before it happens and is complete exactly on the beat. Something that only lights up on the beat is too late to dance to.
- The picture leads the sound by a 32nd note: 50 ms at 150 bpm, longer when slowed, because it is a part of a beat. More than that
  was judged too much. It is done to the sound alone, at the end, so that no frame has to be drawn again for it.
- A phone or laptop that stands somewhere is lost at the first turn. A view fixed to the body turns with the dancer. A light that stays on the
  audience's side shows how far round one is.
- Say which way a turn goes by the way the BODY goes, with a count before it.
- Whose video it is belongs in the file name, on the first frame (the thumbnail) and on every frame, in case somebody opens the wrong one.
- Left and right have the same two colours everywhere. Weight and no weight look different everywhere.
- Long waits get a clock and what comes after it.

**The steps.**
- One person who knows the dance is the reference. Others are compared with them and their slips are not followed, but written down as
  slips. What was decided later, or aloud, beats an older sheet.
- Partners mirror each other's feet. They do not always mirror each other's turns: in a change of partners everybody's direction has to be seen.
- Weight alternates. When it does not, the table is wrong or a tap was taken for a step; that rule settles many hidden feet.
- A guess is marked as one, on screen too. Where nothing is known, the video asks and does not invent.
- Step sizes read off a film are rough, and the video says so.

**Nobody on anybody's feet.**
- Bodies spaced well apart still put shoes on shoes: people step across each other. Check shoe against shoe, every thirtieth of a second, and a
  foot between another's feet.
- Fix it by moving landings as little as possible, all at once (`apart.py`). Moving them by hand one at a time pushes the next one.
  A planted foot never slides, and a dancer's own video keeps its own places.

**Rendering.**
- Never draw again what has not changed: 5 s chunks with a fingerprint of their own frames, numbered the same in every video, so the whole
  song and a four-bar clip share them.
- Change one thing, then prove the rest is the same (`compare.py`).

**Checking.**
- Check the finished file, from its pixels, against the table. A check that asks the drawing code where it drew something agrees with its
  mistakes. Every highlight, count and card is compared with what the beats and the table say at that moment; "some card is showing" is no check.
- What the tables are checked against is typed separately.
- Checks do not see everything. Look at the stills of every turn, and once at the whole video.

**Film.**
- Frames by the container's times, decoded in order. Phones vary their frame rate, and seeking lands on other frames.
- One constant speed and offset fits a recording played in a room; prove it piece by piece, with notes as well as attacks, because a groove
  looks the same a beat later. A live band needs a map (`SKILL.md` 10.3b).
- Steady the picture on the far wall and one upright thing, smooth the scale hard, and measure that upright in the result.
- Names per frame swap when people cross. Name whole tracks, end a track wherever somebody else overlaps, and look at every track's pictures.
- **Covering somebody**: the whole person, in every frame they are in, with a flat patch. Partial patches and rules about posture failed. Review whole frames,
  once a second, and not crops chosen by the labels that may have lost them. When in doubt the patch wins over a dancer's arm.
- Stick figures show nobody's face and need no cover. They show arms and big moves, and feet not well enough: hence the other two videos.

Not here: the sound and captions of somebody's spoken calls in the room, cut-outs on white, and drawings of particular poses. They
were made for one number and did not generalise.
