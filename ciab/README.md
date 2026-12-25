# ciab: hear an arrangement while it is being written

Choir in a Box (https://github.com/busycursor/choir-in-a-box, installed at `~/Cowork/choir-in-a-box`) sings some bars of a MusicXML
file, and a page beside the chat plays them with a cursor on the score. For arranging, not for rehearsal tracks.

- `paul.py score.musicxml 44-47 [--note="..."]`: **the usual way.** DECtalk's Perfect Paul sings every part with words, robotic but exactly
  in time, over the piano (a divided part: its top line only). 5 bars 3-7 s, 19 bars 23 s (several at once). Vowels start within about 7 ms of their notes, by DECtalk's own report; the pitch of every note and
  the move to a second note on one word (within 16 ms, one of 20 at 41) are measured in the sound. A first note under a fermata is held `--hold` seconds (7), growing if a hairpin is under it; the cursor follows. Wrong pronunciation: add the word to `SAY`. Uses `dtphon.c`.
- `sing.py score.musicxml 44-47 [--sketch] [--note="what changed"]`: sings those bars (`--sketch`: on "ah", quicker). `CAST` in it says
  who sings a part, by the part's name.
- `shift.py score.musicxml 44-47 [--note=...]`: the quick way when only pitches changed, none by more than a major third: moves the
  notes already sung (WORLD) and replays the piano. It refuses other words or rhythms, and names the notes that moved too far.
- `serve.py HEARD_FOLDER --port 8806` and `player.html`: the player. A new take loads by itself, or on a button if one is playing.
  Click a beat to start there; drag over bars to repeat them (they are written to `pointing.json`).
  Keys: `25` Enter plays from bar 25, `25-32` Enter repeats those bars, left and right step a bar, space plays and pauses, Esc stops repeating.
  Record talking (`rec.js`, on the player and the board) saves the Mac's microphone to `demos/` beside HEARD_FOLDER, up to 45 minutes, with a
  .json of the cards and bars clicked meanwhile. The server records, through `mic.swift` (built on first use into `~/Library/Caches/ciab-mic`),
  because Claude's browser pane denies pages the microphone; the Mac asks once. `CIAB_MIC=fake` records a test tone instead.
- Sing along (`along.js`, `along.py`; key S, Again A, stop S or Space): plays a take and records you at once, with two bars of lead-in (clicks,
  and the first note, where the take has none), then Play my try plays both, in line. Hear: everything, one part with piano, or piano only
  (Paul's takes keep their parts as `stem N.flac`). Tries go to `demos/` as `... try.flac` and `.json`. `mic.swift` plays and records in one
  audio engine, and shifts the try by the latencies the Mac reports. `hear_try.py HEARD_FOLDER` reads a try's notes by bar and beat.
  Rebuilding `mic.swift` can make the Mac ask for the microphone again.
- Parts you hear, on the player: click a part to turn it off or on, double-click for only that one (takes with stems; the server mixes them, under 1 s).
  Every line of music starts with short part names. Colors are the Rehearsal Player's dark score (`../player/dark_score.py`): warm notes, cool staves.
  A note colored #A6A6A6 in the score is drawn dim. Size: fit is small when a score has more than 6 staves.
- `show.py HEARD_FOLDER/TAKE SCORE [--piano="..."] [--as="stem=Name,..."]`: the player draws SCORE (a study score with more staves, same bars)
  for that take, and can play a piano part the take did not have. A new take needs it run again.
- `PICKING.md`: how picking notes into the arrangement staves and moving them works, and why.
- `ACCOMPANIMENT.md`: a piano part made by picking from staves transcribed from the recording: who decides what, how the staves are made and checked, what not to pick from.
- `pick.js` (the page), `pick.py` (the engine: picks, moves, undo, MusicXML), `pick_sing.py` (sings and plays what changed). A take gets them with `show.py --pick=FILE`; picks are saved in `picks/` beside the heard folder.
- `ugly.js`: purple squiggles under chords that are rougher because they sit low, with a popup (spectrum, sounds, what to try, the rule). `ROUGH SPOTS.md` says what counts.
- `check_ugly.py URL [TAKE] [--plant]`: works every squiggle out again from the notes, checks where it is drawn and presses every button, in a muted Chrome of its own. Use it on a test server.
- `chord_staff.py IN OUT [--before=PART_ID]`: adds a grand staff of held block chords, made from the chord symbols, to a study score. Named as "palette" in the picking file, its notes go to a voice one at a time, on ooh or aah.
- `check_audible.py URL TAKE`: is every staff that is on plainly heard, in Everything, Sources and Arrangement (3 s).
- `check_saved.py FOLDER` (FOLDER holds `picks/` and `saved/`): do the Save button's two files hold the notes on the page, and open elsewhere.
- `check_pick.py` (random changes against a second model of them; env SEED, N), `check_new.py TAKE PICKS_FOLDER` (the "missing from the source" marks, derived again),
  `check_oohs.py TAKE NEW_FOLDER SEED` (makes a whole arrangement of words and random oohs; then `pick_sing.py TAKE NEW_FOLDER --once` and check_sound on it),
  `check_sound.py PICKS_FOLDER TAKE` (are the sung pitches and piano keys the written ones; needs librosa).
- `check_along.py PORT TAKE`: measures that line-up silently, on a server started with `CIAB_DEVICE=BlackHole2ch_UID`. 2026-12-22: 0.00 ms at
  four places over 72 s. Not measured: an interface's own converters, where the Mac's figures are trusted (Scarlett 8i6: 2.5 ms both ways).
- `/board` on the player shows HEARD_FOLDER/board.html if a song has one: the whole song as section cards, to plan from.
- `check_take.py HEARD_FOLDER [--stems]` (run with ciab's own Python, see its header): is the cursor on the sound, and is each note
  sung at its written pitch.

M1 Max, one singer with piano, 2026-12-21: 16 bars on "ah" 13 s, 4 bars with words 22 s, 16 bars with words 107 s (while other
tests ran). Two singers with piano, 8 bars with words: 76 s and 100 s;
`shift.py` on the same 8 bars, 14 notes changed: 10 s, 13 of them on pitch, unchanged notes identical to the sung take. The cursor was 15 ms from the piano's attacks from first bar to last. ciab
now and then sings a wrong note (1 of 68): `--tries=3` retries notes it hears as an octave off, not others.

Install: its `scripts/install.sh` stops for want of `averaged_perceptron_tagger_eng`; `nltk.download` it with ciab's Python and
run the script again. 5 of its 381 tests fail without the optional string renderer's data, which the installer does not fetch.
The Rehearsal Player (`../player`) is a Mac app that needs a PDF and a map for each song, so this page is separate from it.
