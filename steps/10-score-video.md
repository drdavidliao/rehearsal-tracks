Part of the method in `SKILL.md`: its rules for every job apply here too, and its index says which file holds each section number.
Timing the lights to the sound (anchors, pins, holds, drift) is in `10-video-timing.md`. New sound on a finished video: "An audio-only fix never re-renders the picture", in `10-rehearsal-footage.md` (10.3b). 

## Step 10 — Follow-along score videos

**Every MP4 is written fragmented, then finished with `+faststart`** (`mp4out.py`: `FRAG` on the encode, `finalize()`
after it). A plain MP4 writes its index last, so a render in progress can't be opened: a path given for watching
a render that was still running led to a file that wouldn't play. A fragmented MP4 plays as far
as it has got; `finalize()` remuxes it by stream copy, in seconds, to the ordinary form players and uploads expect,
and keeps the fragmented file (raising) if any stream's packets changed. `FRAG` includes `-flush_packets 1`: without it
ffmpeg holds even the empty moov in its output buffer, and a small render showed 28 bytes on disk at frame 400 of 450
(a first test happened to probe a large render just after a 2 MiB buffer flush, and passed). And `delay_moov`: a
fragmented file otherwise has no edit list for x264's B-frame delay and the AAC encoder's priming, and every video frame
came out late against the audio, by 24 ms on a retimed follow-along video and by 1.3 s in another configuration; the
stream copy in `finalize()` keeps it. `python3 mp4out.py --selftest DIR` probes a partial file while ffmpeg still writes
it, and compares a fragmented-and-finalized VFR video (B-frames, AAC) with the same written plain: identical frame and
start times. Run it after any change to `FRAG`.
`score_video.py`, `lyric_sheet.py`, `mixset/retime.py` and `dance_sync.py` do this; anything new that writes an MP4
does too (a one-off render in a song's `_build/` included), and a long render's path is given to the user while it runs.

**A video that grows by sections is rendered in cached chunks.** When each new section of a frame-by-frame video is added,
redrawing the earliest sections wastes time. Number frames from a fixed zero in the song, cut
them into chunks (300 frames), and fingerprint each by drawing one frame in 12; draw only chunks whose fingerprint is new.
Encode chunks without B-frames (`-bf 0`) so they join by stream copy, then check the frame count and the sound offset of the
joined file. A change shorter than the sampling gap can slip through: redraw everything after one.

A **follow-along video** is the score on screen with each note, and its syllable,
lighting up in its part's colour while it sounds, over one of the rehearsal mp3s
(no new audio). The singers this is for may not read
well; the video is there so that someone who loses their place can find it again
by colour, and someone who cannot count rests can watch them go by. "Make
follow-along videos" means one combined video and one per part:

```
python3 score_video.py "TITLE (Cantai learning version).musicxml" \
  "TITLE - Balanced.mp3" "TITLE - (Tenor 1) predominant-left.mp3" \
  "TITLE - (Tenor 2) predominant-left.mp3" "TITLE - (Baritone) predominant-left.mp3" \
  "TITLE - (Bass) predominant-left.mp3" --display "TITLE.musicxml"
```

The first file is the one the audio was rendered from: the timing comes from it.
Each mp3 gives an mp4 of the same name beside it. The Balanced mp3 gives the
combined video, every sung part in its own colour; a `(Part) predominant-left` (or,
from an older set, `predominant` or `part-left`, or `Solo …`) mp3 gives that part's video, only that part lit and
everyone else, piano included, in grey. **A divided part with a track per division (Tenor 1a / 1b, upper /
lower) gets one video per division, each lighting only its own note where the part divides** (the other note grey
like any part not theirs; both lit where they sing the same note). Never light both notes in both videos: a singer
can't tell which note is theirs (user rule, 17 Dec 2026). Read from the audio which division sings which note, then pass `--lane "Tenor 1 1a=upper" --lane "Tenor 1 1b=lower"` (section and division as in the mp3 name): in a chord of that part the upper video lights only the top note, the lower only the bottom, the other note grey and never lit. Check the filed videos frame by frame: at every note window of the part, the two videos light the same pixels where one pitch sounds and the upper one's own lit pixels sit above the lower one's by the chord's interval where it divides. Use the predominant-left tracks for the part
videos unless asked otherwise. Always test on short clips first
(`--clip 104,20`, `--stills 50,114`) and show them before rendering whole
songs; a whole song is several minutes per video.

What was settled on, on the two-soloist TTBB:

- **Closed score, if that is the one the singers hold.** Non-auditioned singers struggle to
  follow one line through divisi, so the video pairs the sung parts two to a
  staff by the Step 7 rules (7.2, 7.4, 7.6: chords where rhythm, ties and words
  agree, two voices with stems up and down elsewhere, a second lyric line only
  where the words differ, crossed parts never chorded, a tie never changes
  voice). Before engraving, the score shown gets `verify.py`'s check 14, and the
  script stops on a line that runs past its melisma. Pairing defaults to
  consecutive sung parts in score order with soloists left alone; `--staves` names the pairs, `--open` keeps one part per staff.
  Staves empty for a whole system are hidden, as in print.
- **Show the print file, time from the Cantai file.** The Cantai learning file
  prints Cantai's split syllables ("glea ea ea eams" for "gleams"). Give the print-faithful
  MusicXML as `--display`; the script checks that it has the same parts, bars,
  notes and tempo marks, reports any bar that differs, and refuses different
  tempo marks. On the two-soloist TTBB the two files agreed exactly.
- **Or show the closed score itself.** When the folder has the closed score
  the singers hold (two parts to a staff) beside the open Cantai file, give the
  closed one as `--display`: it is shown as it is, not rebuilt. Whose each
  notehead, rest and syllable is comes from the open file: the parts singing
  that pitch at that moment, the parts resting there, the parts starting a
  syllable there (with two lyric lines at one moment, the second goes to the
  lower part). Voice 1 / voice 2 is only the fallback, and the script says how
  many it needed: on the folk-like TTBB with piano all 753 notes and rests
  matched the open file, none by voice. The staves' part names ("Tenor 1 Tenor
  2") are matched against the open file's; where a closed score's parts have no
  names at all (the ballad TTBB's did not), each sung part goes to the staff
  holding most of its notes, and the staff is labelled with the parts'
  names.
- **A unison split by voice belongs to each part by length, not pitch alone.**
  Where the two parts on a staff start the same pitch together but hold it for
  different lengths (one part's eighth inside the other's dotted quarter, a
  melisma's first note under the other part's held note), the closed score prints
  two noteheads at one spot, one per voice. Matched on moment and pitch only, each
  notehead went to both parts: on a TTBB with piano a Tenor 1 video lit Tenor 2's
  dotted half for its whole length and kept Tenor 1's melisma syllable lit 1.2 s
  into Tenor 1's rest, and the same happened in three other bars (both staves).
  The script now gives each part the notehead as long as its own note, wherever
  both lengths are printed there, and reports the count (`check, unisons split by
  voice`). Generally: whenever whose-is-what comes from matching another file, a
  key two printed things can share (moment and pitch) is ambiguous; match on
  every property that tells them apart, and count what the narrowing changed.
- **Words laid out as the singers' copy prints them** (7.7). Give the display
  copy built with the print's layout; the script sets its above-the-staff words
  above, and a part whose words are printed on the other staff reads them
  there. Where one word prints on two rows (a shared chord), each part lights
  the row it reads: the upper part the upper row, the lower parts the lower.
- **A closed score can put a second voice a beat early.** The ballad TTBB's
  repaired file wrote bar 51 (both staves) and bar 47 (the low staff) as voice 1,
  a `<backup>` of the whole bar, then voice 2 with no `<forward>` over the beats
  it shares with voice 1: voice 2's notes land one or two beats early, in the
  printed score as in the video. The script finds it (the voice is short of a
  full bar, and every one of its notes matches the open file exactly that gap
  later), inserts the `<forward>` for the video, names the bars, and says to fix
  the file. Tell the user.
- **Repeats are unrolled.** Every lit thing is placed by bar and position in
  the bar, then at each moment that bar is played: repeat signs (with
  `times`) and first and second endings, in play order. The screen turns back
  for a repeat, up to a second early as for any turn, and a fermata inside a
  repeat is re-anchored each time. D.C., D.S., coda and fine jumps marked in the
  file's `<sound>` elements are followed too (`play_order`); a jump with no
  matching segno or coda is not, and the script warns. Each pass is timed on its
  own: pin every pass (`10-video-timing.md`, "Every pass of a repeat is timed on its own"). The
  folk-like TTBB repeats its two-bar introduction.
- **Light mode, black on white like the page.** A dark screen was tried and
  rejected. `--dark` remains. Colours are colour-blind safe (Okabe–Ito), and
  the four parts sharing staves get the four strongest.
- **Rests light up too, with a progress bar.** A lit rest gets the same halo as
  a note, and a thin bar under the staff (above it for the upper of two voices)
  that runs from where the rest starts to where it ends *as the other staves
  print that time*, not just under the rest glyph. The bar fills in abrupt jumps
  of one pulse, like a note lighting: smooth motion hid the beats. The pulse is
  the coarsest note value that 95% of the part's sung bars keep to — the
  two-soloist TTBB's choir parts have six sixteenths in two bars and 224–283
  eighths, so eighths; "shortest note" would have given sixteenths, eight jumps a
  second, which reads as smooth again. Each jump lands where the other staves
  print that time, so the fill meets the piano's notes as they sound.
- **A part's own staff never disappears in its video.** Hiding empty staves
  removed the tenors' staff through the solos, so a Tenor 2 had nothing to
  follow and no rests to see lit.
- **Pages turn up to a second before the next page's first note**, never before
  the last note on the old page has started.

**Stacked verses sung on different passes (`--passes FILE.json`).** For a strophic song on one printed page: refrain,
then a verse and D.C. each time. The screen keeps the page as printed; the file says how often the D.C. is taken and
which lyric line each part sings on each pass:
`{"jumps": 4, "lines": [{"bars": ["1", "16"], "parts": ["I", "III"], "lines": {"1": 1, "2-5": 2}}, ...], "spoken": [...]}`
(the format is in class `Passes`). Open scores only, one part per staff.
- The lines not being sung, with their verse numbers, are grey until their pass. Each verse's melisma lines are drawn
  and checked by line. The run prints how many syllables light and names any that never does.
- `"spoken"`: a stretch one pass speaks. No note or rest lights in any part; the spoken words light in every view, so
  the silent parts can follow. Speech has no pitch to align: read the word starts off a spectrogram and pin them.
- A syllable in brackets ("(sim.)", "(spoken)") is an instruction and never lights. If the words stop being printed
  there, the harmony's notes alone light from that bar.
- `--bracket-fermatas`: every fermata in brackets, for one that holds the last time only. Pin both the start of that
  last held note and its end: with only its start pinned, the light left it after half a second and the rests after it
  lit while the singers still held.
- Lyric videos: `score_video.py` does not make them for a `--passes` song (run it with `--no-lyrics`). Write the score out in the order sung, one
  lyric line per pass and every bar with a number of its own, plan that, and light it with the same pins; show the
  printed bar numbers. Compare every light with the printed score's, worked out separately.
- A frame check that takes word and note positions from the renderer must take them from the same view: a part's own
  video can be spaced differently from the one with every part.

**Scoops** are drawn in every song whose file has them (Verovio draws none): a short curve into the notehead, inside
the note's group so it lights and greys with it. The run prints how many were drawn of how many in the file.

**The words as printed, in the display copy** (7.7). A closed score built for Sibelius
carries, on the lower staff, the syllables it borrowed from the upper one where the print
sets one line of words between the staves. In the display copy mark those
`print-object="no"`, take their `<extend/>` off (Verovio draws a hidden syllable's line
anyway), and run `end_lines_for_verovio`, or the last printed line on that staff runs on
across the system under the hidden ones.

**A part's video greys every staff it does not sing on, words and all.** Staff text
(a piano's "slow down" instruction), dynamics and hairpins belong to the parts on their
staff, found from the MEI `@staff` and the notes on that staff; in a part's own video
they are grey where that part is not on the staff, like the notes and rests there.
Tempo marks are everyone's and stay black. The display copy's staves are named after the
parts on them for matching (above); give each a `<part-name-display>` with the printed
name, or the first system's label reads "Tenor 1 Tenor 2a Tenor 2b".

**One solo mp3, several solo staves.** A human set's single Solos mix with two solo staves and a small-group staff: make the open
file's one part "Solo" (the staves' notes as chords and extra voices), name all three closed staves "Solo" with their printed names as
`<part-name-display>`, and pass `--closed`, needed because the part counts then come out equal. Give the lyric sheet its own open file
with the small group's lines left out, on one voice per part: its reader takes one voice's words. Anchor free-tempo bars and any rit from the
accompaniment's attacks, and set a tempo mark for what the recording does there.

**The all-parts video needs about 5 GB.** In an 8 GB workspace the Balanced video was
killed for memory when it rendered beside a part video; the log said only "failed". Render
it on its own (`--jobs 1`), and check `dmesg` for an oom-kill when a render fails silently.

**Name the closed score's staves after the parts on them.** The display file's
staves are matched to the open file's parts by name: "Tenors" matched none of "Tenor 1",
"Tenor 2a", "Tenor 2b", so nothing on that staff lit, and "Basses" matched only
"Bass". Giving the video's copy of the closed score the part names "Tenor 1 Tenor 2a
Tenor 2b" and "Baritone Bass" placed all 503 notes and rests from the open file, none by
voice. The staff labels on screen are the abbreviations, so nothing changes there.

**Every check goes on record, whatever it finds.** The script writes everything
it prints to `TITLE - video checks.txt` beside the videos, a line for each
check even when it finds nothing: accidentals written out (8.1), lyric lines
(`verify.py` check 14), a **pitch readback** (every note Verovio engraves, read
the way a singer reads it, from its written accidental or else the key
signature and the bar so far, tied notes from their first note, against the
pitch it sounds; any difference stops the run), and per mp3 the sync report.
`--proof DIR` also writes one unlit PNG per screen of the all-parts view.
Compare each with the print PDF bar by bar (pitches and accidentals, rhythms,
ties and slurs, words and where they sit, extenders) and add to the file, under
the proof line, per screen, what differs or "as printed", and a one-line
result; show the user screens only where something differs. The record is so
the user can see, song by song, which checks still find things and which have
gone quiet, and decide which to keep. Cost: the automatic checks take seconds;
the comparison a few minutes for five screens. On the barbershop-voiced TTBB
the readback found 61 notes in 21 bars reading a half step off (the file wrote
no `<accidental>` at all), which inspection by eye had passed, and the first
comparison found 8 cautionary accidentals the print puts in parentheses and
the video leaves out.

**Frames before the audio.** The layout does not depend on the audio, so it can
be settled while the tracks are still to be made: run with no mp3,
`score_video.py score.musicxml [--display ...] -o DIR --proof DIR/proof --stills 20,75 [--view Bass]`.
The proof screens are the ones the finished run will draw (the same Verovio
pages; a finished song's came out byte-identical with and without its mp3), so
the comparison with the PDF can be done and recorded now. Stills are timed by
the tempo marks as written, from the first downbeat, with every fermata its
written length (nothing to fit against), and named `<title> - nominal @20s.png`
(`<title> - (Bass) nominal @20s.png` for a part's own view): they show the
lights, the rest bars and the greys, not the sync. No video, lyric sheet or
checks file is written; `--clip`, `--anchor` and `--lyrics-only` need audio.
When the mp3s exist, the normal run fits the timing and renders as before.

**What the display does for you (16 Dec 2026), each found on a real score.** Bars are played in the order the
file's `<sound>` marks say: D.S. / D.C. to the segno or the start, then on to the coda at `tocoda`, stopping at
`fine`; on the way back no repeat is taken again and only the last of a set of endings. Tempo marks are read from
every part (one written only on a lower part was ignored). On a shared staff the lower part's dynamics, hairpins
and words are kept too (one copy where both parts have the same mark at the same moment). A rehearsal mark or
tempo over a staff hidden on its system moves to the first staff with a note in that bar (it used to land on the
system's first bar). A part whose words are printed once for two staves (its own syllables `print-object="no"`)
lights the printed word facing it, the same word at the same moment. A word's later syllable stays in voice 1
when a pair splits ("a-" chorded, then "-gain!" divided): moved to voice 2, Verovio drew hyphens on to the next
word bars later and the syllable twice. Accidentals hold per staff, not per part (a piano RH E-natural gave the
LH's E-flat a flat it does not print). Note symbols typed in words (`\u2669 = ca. 48`) are drawn from the music
font. An `<octave-shift>` placed by `<offset>` is moved onto the note it starts or ends at (Verovio ran the line
on for bars). And a screen whose staves run off the bottom stops the run: give a smaller `--staff-px`. A word's
last syllable moved to the lower voice with its melisma line ("Cre - das.___") has the syllable before it close its
own hyphen in voice 1. A staff named "Tenor I / Tenor II" is both parts (names match as whole words). An "N.C."
chord symbol is drawn as printed (Verovio drew its root, "C"). Checks printed every run: every melisma line of the
file is on the shown score and ends where the file's does (`check, extenders`); every sung part is on a shown
staff by the staves' names; every "N.C." found; every melisma line on the engraving itself (`check, extenders
drawn`: every melisma line the file has, including one read from words written once for two staves, runs from
its syllable to the right edge of the melisma's last notehead, the engraving convention (over a system break, to
the system's end; Verovio draws the rest on the next system). Until 17 Dec 2026 the lines ran the length of the last
note, to just before the next note or rest; on review the convention was chosen for its consistency with
engraving practice, though the longer line is easier for a non-reader. A word that already reaches the last
notehead gets no line. Verovio leaves some lines out and draws a stub under some words; the run draws or resets
each one and reads every line back from the finished screens, and `check, extender ends` measures each line's end
against its last notehead's right edge (taken from the music font's glyph outline). Only where a following word starts
well before that end does the line stop short of it, and those collisions are listed for a crop of the page above
the screen); and in each part's own view its staff is shown in every bar (the
run stops if not: a resting singer must see the rests go by). In a part's own view every mark of a staff that is not
its own is grey with that staff's notes: arpeggios, pedal marks, ornaments, octave lines, glissandi, breath marks,
chord symbols and ledger lines too (an arpeggio stayed black on a grey piano); only the staff's frame (lines,
barlines, clefs, key and time signatures, labels) and tempo and rehearsal marks stay black. Each still checks it:
`check, grey staves` finds dark ink inside a staff that owns none of the part's notes, other than that frame. An
`--anchor` on a bar with no sung onset (a piano's last chord) now stands. Not handled: glissandi from a chord or across
staves, and `circle-x` / `circled` drum heads (Verovio draws neither).

**Shared notes and words split top to bottom.** A notehead, rest or syllable
two parts share gets its halo and its ink in stacked bands, the higher part's
colour on top, like the parts on the staff. Split side by side, as first built,
it read as one part singing the first half of the note and the other the
second. A shared rest's bar is striped the same way.

**One rest where both voices rest.** In a divided bar where both parts rest at
the same moment for the same time, voice 2's copy is `print-object="no"` and the
printed rest lights for both parts. The ballad TTBB had a bar sung in unison
by Baritone and Bass that had to be divided only because a tie ran on into a
divided bar, and it printed every rest twice, stacked.

**Triplets with no bracket.** An OMR'd or exported file can give notes their
triplet timing (`<time-modification>`) and no `<tuplet>` marking, and they print
as plain eighths that do not add up (the ballad TTBB's exploded file: 28
groups). The script groups each voice's run of such notes into tuplets and marks
the ends, in the display copy only.

**Ties light, and ties and slurs are greyed with their notes.** A tie lights
while either of its notes sounds, so a held note reads as one lit shape. In a
part's own video every other part's ties and slurs are grey like their notes;
the first build greyed notes but left every slur and tie black. Neither sits in
a voice's layer in Verovio's SVG: they hang off the measure, and whose they are
comes from the MEI, whose `<tie>` and `<slur>` carry `startid`/`endid` and the
same ids as the SVG. A tie is its notes' part's; a slur that starts or ends on
a chord two parts share (a merged bar) is both parts'. Pieces carried over a
system break come without an id, as `class="tie id-<its id> spanning"`, like a
syllable's extender.

Seven things that cost time:

- **Verovio's `condense` does nothing for MusicXML.** Hiding empty staves works
  only for MEI with `<scoreDef optimize="true">`: load the MusicXML, take
  `getMEI()`, add the attribute, reload. Note ids survive the round trip.
- **Keeping one staff while hiding the others** takes an invisible note:
  in every bar where that staff has no note, add
  `<layer n="9"><note dur="1" pname="c" oct="4" visible="false"/></layer>`.
  `<space>` does not keep the staff. The extra layer pushes the rests off
  their lines, a whole-bar rest to above the staff: pin them, `loc="6"` for an
  `mRest` or a whole `<rest>` (some files write a bar's rest as a plain whole
  rest, and the first fix, on `mRest` only, left those floating in the Bass
  video), `loc="4"` for any other rest.
- **A bar rest written as a plain whole rest sits at the left edge.** Verovio
  centres only a rest marked `<rest measure="yes"/>`; the print file of the
  two-soloist TTBB wrote many bar rests as whole rests on beat 1, and they sat
  against the barline. Before engraving, the script marks every rest that fills
  its bar alone (per voice and staff) as a bar rest. And a layer that holds only the
  invisible note is no voice: counting it put the Bass's rest bars above its
  staff, where the upper of two voices goes.
- **Verovio keeps MusicXML note ids** (`<note id="…">`), rests included, but
  not lyric ids; a syllable is found through the note or chord it sits under.
  Except where its extender runs over a system break: the rest of the line is
  drawn at the start of the next system, outside any note, as
  `<g class="syl id-<the syllable's svg id> spanning">`, possibly on the next
  screen. It has to be linked back by that class and lit with its syllable, with
  its own halo; the first build left the continuation dark (bar 78, Bass).
- **Which pixel belongs to which note.** The lights are pixel-exact: every
  lightable piece (note, notehead, rest, syllable) is drawn in a colour that
  spells three bits of its index, red, green and blue, with the rest of the page
  hidden, and the index is read back per pixel. `ceil(log2(n)) / 3` renders of
  the page, about four, plus one all-black one for coverage. The first version
  drew one bit per render, black or hidden, and needed an inverted render per bit
  as well to catch overlaps (on the two-soloist TTBB a Baritone–Bass unison in a
  divided bar drew two noteheads on one spot, their bits ORed into a third
  note's index, and three unlit notes lit up); that was 21 renders a page and
  136 of the 180 s a video took. In colour the piece on top simply wins, as on
  the screen. Noteheads at the same spot are then treated as one note lit in both
  colours. Place halos from the SVG's notehead positions, not from pixels, or
  touching seconds give tall ovals.
- **cairosvg antialiases text with colour fringes**, so each channel of a
  letter's edge has its own coverage. Read the bits against the coverage of the
  same channel; reading all three against red's put one syllable's pixels under
  another staff and blew its halo up across two systems. Draw the base score in
  grey (the engraving is black and white anyway) and let a lit piece claim the
  unattributed ink inside its own outline, or a lit word keeps a blue and
  orange rim.
- **cairosvg honours `visibility="visible"` inside a hidden parent**, which is
  what makes the renders cheap: hide the page, show only the lightable pieces.
  It ignores `@font-face`, so the metronome-mark note is a box until Leipzig is
  installed (8.4; on a Mac in `~/Library/Fonts`, which cairo reads there); the
  script does that itself when fonttools and brotli are there.
- **cairo's letter advances are wrong where a glyph's ink overhangs** (Homebrew
  cairo 1.18, Quartz fonts): it reports the ink width, so Times Italic f is
  0.572 em for 0.278, and cairosvg, which sets text letter by letter, printed
  "al f ine" (17 Dec 2026). `render_png` takes advances from the font file
  (`_fix_text_advances`). Look at a still with italic words after any change to
  fonts or the cairo install.

**Variable frame rate.** The video has one frame per change of lights or page,
shown from the exact millisecond of the change: about 1,000 frames for 4:48
where 30 fps is 8,643, so nothing is rounded to a frame grid and nothing is
encoded twice. The frames go to ffmpeg as PNGs through the concat demuxer with
a `duration` each; give every file `option framerate 1000`, or the image
demuxer's 1/25 s time base rounds each change to 40 ms. Keyframes every 30
frames keep seeking quick. With several mp3s, each renders in its own process,
one per CPU core, and only the first video's sync is measured (they share one
timing). The seven videos of the two-soloist TTBB took 35 minutes the first
way and 9 minutes this way, on 2 cores.

**To see what is on screen at a time, take the frame that starts at or before it.**
`ffmpeg -ss T -i video.mp4 -frames:v 1` gives the first frame *at or after* T. With
one frame per change, that is the next change, up to a second later: checking a
lyric video at 97.3 s showed the frame from 98.05 s, a syllable already out, and
looked like a syllable that never lit. List the frame times
(`ffprobe -select_streams v -show_entries frame=pts_time -of csv=p=0`), take the
last one at or before T, and seek to exactly that time; when checking a passage,
grab every frame that starts in it and label each with its start time.

**Render in Claude's own workspace and copy the mp4s back** (11–13 MB each for
4:48 at 1920×1080). A desktop bridge that kills background jobs and stops each
command at three minutes cannot render a whole song, and the people this repo
is for should never be asked to install Homebrew packages or paste Terminal
commands. Running it on the user's own machine is only for someone who asks. Check
every copy as the rule near the top of `SKILL.md` says: the mp4s arrive a few KB larger, so compare
the streams, not the files: `ffmpeg -i x.mp4 -map 0:a -c copy -f md5 -` (and `0:v`) on
both sides.

### 10.1 The lyric sheet: made with the videos, every time

**What it is.** Every sung part's words on one printable page (`TITLE - lyric sheet.pdf`),
and beside each score video `TITLE - … , lyrics.mp4`:
that page, with each syllable lit while it is sung. A memory aid: the score videos teach the notes, this teaches the words
and who sings them. `score_video.py` makes both in the same run, with the same timing, so
they are never made separately and never out of step. Asked for on the two-soloist TTBB;
what was settled on:

- **One page for everyone, two columns.** One sheet per part only if the parts cannot share
  a page; on the two-soloist TTBB (six parts, 144 bars) they could. Words that several
  parts sing together (same bar, beat and word) print once. Before each row, a dot per part
  singing it in the part's colour from the score videos, and a short label under the dots
  ("Tenors", "All"); a word only some of the row's parts sing is italic with a small tag
  after it (two words the tenors sing alone). The bar the row starts in, in grey at the
  right, so a director can say "from 55". Blank space between sections, and each section
  headed.
- **Section names come from the musical structure, never from the words.** The first build
  named them from how the lyrics read and got them wrong: a verse with new words was
  called the bridge, and the real bridge (the only new melody, over a
  held pedal note) was called a verse. The rule: compare melody and harmony. The
  draft letters sections by melody that repeats bar for bar (a change of key allowed), and
  `lyric_sheet.py structure` prints the highest sung note at each onset, the bass and the
  accompaniment's pitch classes, bar by bar, to decide by. That piece came out verse,
  chorus, verse, chorus, verse, chorus, bridge, half verse (the verse melody's last two
  phrases only), chorus up a half step, tag. Name what the music shows, including a change
  of key: "Chorus, up a half step" tells singers something.
- **A bold key word in every row, followed by its emoji.** Without one there is no
  fixation point and the eye jumps about the page. Pick a word a singer can picture,
  the same emoji for the same word throughout, a row's second line
  included when it is written out on its own line. The letters are bold, not the
  punctuation or quote marks around them.
- **The largest type the page holds.** The first sheets kept every row on one line, so the
  longest row set the size for the whole page: 7 pt on the 16:9 page of two songs, too small
  to read on a phone, and two thirds of one screen left empty. The rule:
  larger type, as much of the page used as possible, more wrapping allowed, but broken at
  sensible phrase breaks. So the layout tries one column and more (one to three on the
  page, one to four on the 16:9 screen) and takes the count with the largest type, less
  0.5% per wrapped line. A row too wide for its column wraps, indented, onto as few lines
  as it can (three at most), or one more if that avoids a bad break. The breaks it prefers,
  best first: a rest of an eighth or more, or the end of a sentence; a comma or a short rest;
  a held note (two quarters) or a capital starting a sentence the words run into; before a
  word that starts a phrase ("and", "when", "in", "with"); before a subject ("I", "we",
  "there"). Never after "the", "a", "my", "to" and the like. A row the plan splits with
  `"continues": true` (only where the music really rests) still starts a new line. A
  section stays whole in its column when that fits; otherwise it goes on in the next one
  between two sung lines, under "NAME (CONTINUED)". Room left over goes into line spacing
  (1.34 to 1.8). Each row's dots sit high and its label tight under them, so at close line
  spacing the label reads with its own row, not the one below. On the eight autumn-2026 sets
  whose old sizes were recorded, the 16:9 type (as printed on page 2) went from 7.0–10.1 pt
  to 9.4–15.9 pt, and the printed page from 7.4–10.9 pt to 11.6–17.6 pt.
- **One video per mp3, 16:9, in the memorization lesson's layout.** `…, lyrics.mp4` is the
  same rows in its own columns at 1920×1080 (the portrait page shrunk onto a 16:9 screen is
  unreadable), drawn exactly as the memorization lesson draws the sheet (`memorize/draw.py`,
  10.5): each section in a rounded box shaded by its kind, every chorus the same shade, and
  the lesson's header (title; bar number and, in a part's video, "Bass in colour, other parts
  grey" centred; the parts' colour legend), with no chapter strip, so the sheet takes the full
  height. A section's kind (verse, chorus, bridge, tag, refrain) is the plan's `"kind"` on each
  section; the plan is not finished without one. (The 3:4 iPad video was dropped, 16 Dec
  2026.) A syllable
  lights in stacked bands, one per part singing it, top to bottom in score order as in the
  score videos; nothing is lit while everyone rests. In a part's own video that part's
  syllables light in its colour, the whole height, and syllables only others sing light
  grey.
- **One PDF, two pages: portrait first, then landscape.** Page 1 is the portrait page to
  print; page 2 is landscape letter with the 16:9 video's page
  on it, exactly, the full width at the top and the paper below it left empty. One file on
  the chorus's posting site, so nobody downloads the wrong one.
- **A syllable sung at one moment by parts with rows of their own is printed in each of those rows.**
  Printed once, in the first row, it left the other row's word broken ("TapesTapestry," where the
  tenors' and basses' "-try," fell on one beat). In each row it counts only for that row's parts (plus
  any part no row prints it for), so dots, italics and tags are as before; a key word chosen in one row
  is plain where only its shared syllable is copied into another. Every plan build (PDF, videos,
  plates) checks that each printed line, rebuilt from its tokens, is whole words: it starts and ends
  between words, a syllable that carries on is followed by its own word's next syllable, and no part
  tag falls inside a word. A print typo that gives two parts different spellings of one word at one
  moment ("Aw-" / "Af-ful-ly") fails it: `edits` change only the text shown, not which syllables are one,
  so the file the plan's `"lyrics"` names must spell the word one way (a copy for the sheet, if the
  print-faithful file keeps the typo).

**The plan.** How the words fall into rows is a judgement the file cannot make alone, so
it lives in `TITLE - lyric sheet plan.json` beside the videos (it holds the words: never
in this repository). When there is none, `score_video.py` writes a draft and stops before
rendering anything; it refuses a plan that still has an unnamed section ("A?"), a row with
no bold word, a word with no emoji, words in no row, or `"reviewed"` not true, and says
which. Finish the draft by hand:

1. Read `lyric_sheet.py structure` (the draft prints it too) against the lettering, and
   name every section.
2. Check each row starts and ends where a phrase does. The draft breaks rows after two
   quarters' rest, after any rest ending a sentence, and after a quarter's rest where the
   singers change; parts singing different words at once get rows of their own (with
   `"parts"`). It splits a line where a second soloist joins in, and joins two sentences
   run together over a short rest; fix both kinds.
3. Add `"words"`: bar, word, emoji (and `"parts"` where two parts sing that word in the
   same bar on different rows).
4. `"edits"` changes only what is shown ("ah" to "ah…" for a held vowel).
5. Set `"reviewed": true`; `python3 lyric_sheet.py pdf PLAN.json` shows the page in
   seconds, before the videos.

The words come from a print-faithful MusicXML with one part per sung part (`--lyrics`;
by default `--display` when it has one part per staff, else the score). Never the Cantai
learning file: its split syllables would print. `--no-lyrics` makes the score videos
alone. After changing a finished plan, `--lyrics-only` remakes the PDF and the lyric videos
with the timing fitted as usual and leaves the score videos alone. Each mp3's two lyric
videos take about two and a half minutes on 2 cores.

### 10.2 Any score animated over audio: the same lights, whatever draws them

Step 10's lighting is the house style for **every** score shown moving over
audio, not only for `score_video.py`'s output: a one-page memorization sheet, a
closed-score summary, a page timed to a commercial recording. On a unison TTBB
the job looked different enough (a one-page sheet, a film soundtrack instead of a
Cantai render) that a new renderer was written, and it lit only notes and words.
Everything else this section says then had to be added, one round at a time.
A renderer written fresh meets this list before its first video goes out:

- **Rests** get a halo and a progress bar that fills in pulse jumps. A bar rest's
  bar is centred on the rest glyph, as wide as the bar allows on both sides; the
  first bar of a piece, where the left edge is a repeat sign or a clef, still
  centres on the glyph.
- **Ties** light while either of their notes sounds (a stroke along the tie's
  curve, in its note's colour).
- **Hyphens and extender lines** light with their syllable, including the piece
  Verovio carries to the next system (`class="syl id-<syl id> spanning"`).
- **Two voices on one staff**: shared notes in the everyone colour, each side of
  a split in its own colour (pink above, cyan below was what was chosen, with
  purple for everyone), rests of a split voice in that voice's colour.
- **Portrait and landscape.** Not every singer has a tablet: make a 16:9
  landscape video beside the portrait one (the same sheet laid out as fewer,
  longer systems so it still fits one screen), and put both layouts in the PDF,
  portrait page first. Name new videos with new filenames when the audio changes,
  so earlier versions are not overwritten.
- **One frames folder per render.** A command that hits the tool's time limit is
  not always killed: its render kept writing frames in the background, a second
  render into the same folder picked some of them up, and one bar's progress bar
  vanished from the delivered video. Use a fresh temporary folder per render.

**Compare-these boxes (a memorization sheet).** A sheet for memorising a
strophic song marks what changes between verses by small amounts: a triplet
ornament in three verses and two 16ths in the fourth, a note held into the next
bar in one verse and not the other, C♯ against C♮.

- Mark them as the lesson overlay marks unison (11.2): a translucent rounded box,
  fill 0.2 and outline 0.6. Coloured noteheads alone were hard to see.
- **One colour per comparison group**, every member of the group boxed in it
  (three or four passages where the figure recurs, not only a pair), Okabe–Ito
  colours, and a short label in that colour naming what differs and where the
  partner is ("two 16ths (vs. m.19)").
- **Shade only the part that differs**, in time as well as in pitch: where two
  verses share a word's first note, the box starts after it. A box never covers
  an unchanged neighbour; clamp its edges against every unboxed notehead, rest
  and word on the system (estimate a word's width from its font size, about
  0.45 em per character).
- **Accidentals in labels as ♯ ♮ ♭**, not spelled out. Verovio's text font has no
  glyphs for them: set those characters in a font that has them (DejaVu Serif)
  in the SVG before converting.
- Spread the systems over the whole page (`justifyVertically`, and a matching
  `<system-distance>` so Sibelius spreads them too).
- In the video, when a halo enters a box, that box and all its partners flicker
  for at least a second. What was settled on, after a stronger flicker proved uncomfortable:
  **16th-note flicker only** (dark = the resting opacity, then a dip to fill 0.16 /
  outline 0.49); a burst of 32nds was too much. While the flicker starts, the
  rest of the page **washes out** rather than darkening (ink 0–255 shown as
  128–255, over a 16th, back over a quarter, from wherever the fade has got to
  when the next box arrives): dimming the whole screen, even to 75%, read as
  someone turning the lights off. Keep every change of this kind mild and slow;
  the people watching include the photosensitive.

**Timing to a commercial recording** (a soundtrack the score was engraved from,
not a render of it):

- Unconstrained chroma DTW of the whole piece piled the first 20 bars onto one
  moment 50 s in. Constrain it (`global_constraints=True`, a band of about 8% of
  the length around the printed tempo map) and it tracks.
- Then fit one audio time per barline, with coordinate ascent on the onset
  envelope at the score's note onsets and a penalty on tempo changes between
  bars; check the result with a melody pitch track (pYIN on the harmonic part)
  verse by verse, sweeping a shift of ±0.3 s: the right timing is the peak.
- **A verse can run at its own tempo.** The second verse ran at about 96 where
  the print says 100 and the whole-piece fit missed it; aligning that verse on
  its own (chroma DTW over just its bars and its stretch of audio) put every bar
  within 50 ms of a straight line. Anchor the last notes of a rallentando from the
  pitch track by hand.
- Dense orchestration hides the onsets: the onset check was flat there, and only
  pitch told the fit apart from a shifted one.
- Use gender-neutral part labels: "TTBB", or T1/T2/B1/B2, never "Men".
- **Swing and tempo for `score_video.py` on a commercial recording:** give `--swing` (where
  offbeat eighths fall, as a fraction of the beat; `voiceshift.bargrid` measures it), set the
  MusicXML's playback tempo to what the recording plays, and anchor bar 1 by hand (9.5).
