---
name: "choral-pdf-to-singable-musicxml"
description: "Turn a choral PDF into MusicXML correct enough to sing or drive singing synthesis; covers revoicing, closed-score collapsing and print layout, plus an opt-in Cantai mode. Use for rehearsal tracks (part-predominant-left and balanced mp3s from Sibelius audio stems), follow-along or memorization videos and sheets (any score animated over audio, including a commercial recording), or MusicXML/MIDI from sheet music."
---

# Choral PDF → singable MusicXML

## README

When the user types `README` — on its own, in any case — print the block below
back to them and stop. Do not start work, do not ask a clarifying question.
It is a reminder card for someone who does not handle these files every day,
and the whole value of it is that it comes back the same every time.

These are sentences to type to Claude, with the file attached; nobody runs
the scripts by hand. Print the commands as code blocks, so they read as
something to copy rather than as quotations.

**PDF → MusicXML.** Attach the PDF and write something like:

```
Convert the attached PDF into a MusicXML file.
```

If there is an OMR attempt (Newzik or similar), attach it too:

```
Convert the attached PDF into a MusicXML file. The attached MusicXML file is Newzik's attempt, in case that helps.
```

**Plan arranging / revoicing.** Attach the MusicXML and write something like:

```
Prepare a BENCH for the attached MusicXML so I can write arranging/voicing instructions.
```

Then click to select a run of beats and type what should happen there.

**Add kludges for Cantai.** Attach the MusicXML and write something like:

```
Make the attached MusicXML compatible with Cantai.
```

This changes the notation to suit Cantai (divided parts split, drum sounds
named). Never print from it.

Then open the MusicXML in Sibelius (sibelius.com) to play it with Cantai
(cantai.app).

**Make rehearsal tracks.** First wait for Cantai to finish rendering: an
export writes only what Cantai has rendered so far, and silence for the rest.
In the Mixer (Play > Mixer, or M), click the gear on each Cantai voice's
strip; the singer's picture on that panel has a spinning halo, and a pulsing
dot beside "Rendering..." sits at its top left, until that voice is rendered.
When every halo has stopped, export one audio file per staff
(solo each staff, File > Export > Audio), put them in one folder with the
MusicXML they were rendered from, connect or attach it, and write something
like:

```
Make rehearsal tracks from the audio files in the Shenandoah folder. The MusicXML there is what they were rendered from.
```

Include the MusicXML: optional, but strongly advised. Without it, a voice
Cantai stopped rendering looks exactly like a voice that is resting, and can
only be asked about; with it, every silence is checked against the score, bar
by bar. Without it, write:

```
Make rehearsal tracks from the audio files in the Shenandoah folder.
```

That is Step 9: check every stem, then per part one predominant-left mp3, plus Balanced, Balanced panned and Balanced 3D tracks, named for
the chorus's posting site. Claude first shows the section each part's files will be
filed under, for you to click and change: the posting site shows a file whose
section it does not recognise to everyone.

**Make follow-along videos.** Once the rehearsal tracks exist, write something
like:

```
Make follow-along videos for the Shenandoah folder.
```

If the MusicXML there is a Cantai learning file, include the print-faithful one
too (the closed score the singers hold is best) and say which is which; the
videos show the print file.
That is Step 10: one mp4 per mp3 used, the score lighting up note by note, rests
included, in each part's colour. The lyric sheet comes with them (10.1): a
PDF of everyone's words (the portrait page to print, then a landscape page), and
beside each video one more of that page, 16:9, with each
syllable lighting up as it is sung. The first time, Claude drafts how the
words fall into sections and rows, names the sections from the music, and picks
a bold key word and an emoji for each row, before rendering.

**Revoice recorded tracks.** With a publisher's practice set for other voices
separated into vocal stems (Ultimate Vocal Remover) in the song's folder, beside the
accompaniment track and the revoiced MusicXML, write something like:

```
Make TTB tracks from the SSA practice tracks in the Shenandoah folder: everything down an octave, formants down a minor third. Soprano 1 is Tenor 1, Soprano 2 is Tenor 2, Alto is Baritone and Bass.
```

That is Step 9.5: shifted, measured, spliced by bars, mixed and balanced by ear-weighted
measures; then the videos as usual.

**Use a human singer's practice set.** When a singer sends finished tracks (Balanced, an
accompaniment track, and a Predominant and Muted mix per part) for a song that already has
follow-along videos, write something like:

```
I got human-sung tracks for Shenandoah; they're in its folder. Make Tenor 1, Tenor 2, Baritone and Bass tracks from them, and the usual videos from the existing ones.
```

That is Steps 9.6 and 10.4: what each mix holds is checked against the score, parts are spliced
from the set's other mixes where needed, and the old videos are retimed onto the new audio
without redrawing a frame.

**Sync a dance video.** With the follow-along videos made and a choreography video in the
folder, write something like:

```
Sync the dance video in the Shenandoah folder to the Balanced follow-along video.
```

That is Step 10.3: the dance retimed to the tracks, stacked above the score, and the
score laid over it with its white see-through.

**Plan note-learning rehearsals.** Put the MusicXML and the score PDF in the
song's folder, connect or attach it, and write something like:

```
Make a note-learning lesson plan for the Shenandoah folder.
```

If the choir already knows the tune (a pop song they have in their ears), add:

```
They already know this one: take the tricky bits down tempo instead of drilling rhythms.
```

That is Step 11: a printable checklist (landscape, two columns) of every
lettered section, in the order to teach it: which part is played first, how
many times (P = play, S = sing), what is a repeat, what is almost a repeat and
why, and the bar to type into Logic for each start. And a copy of the score
PDF with the same steps stamped on it (circled A1, A2 … on the part's staff)
and the unison passages shaded, for forScore.

**Rehearse from the score with the player app.** With the stems, the score PDFs and the MusicXML in
the song's folder, write something like:

```
Set up the rehearsal player for the Shenandoah folder.
```

That is `player/README.md`: build the Mac app and write the folder's `player map.json`. The score
is clickable by the beat, with a choice of parts, tempo, a loop and single-note fixes (one head of a tie on its own, from
the heads' times in the map; a map made before 2026-11-30 gets them from `player/tie_times.py`). Where the folder
has a human-sung set sung natively in the correct octave, the map uses those tracks in preference to Cantai output. The track maker's name may not be in the filenames: look for `(Part) Predominant`, `Accompaniment Track` and `Balanced Voices`. A set may be renamed between copies (one set's "Bass 1 Predominant" is byte for byte its "(Baritone) Predominant"), so compare checksums before calling a part missing. Run `player/pitch_guide.py FOLDER XML check` on every map made from human-sung stems: they're sung freely, and an attack fit can be bars out on slow legato singing while every attack-based check looks fine; the README says how to time such a song by its pitches. Run `player/center_stems.py FOLDER --write` and then `player/balance_check.py` on every such map: separated stems keep their mix's stereo, and in some of the track maker's sets that is the part on the left with all the other voices on the right (a stem then plays the whole choir), in others the part at its seat, which the player's pan doubles. On Windows
or anything else:

```
Read player/PORTING.md and build me a version of the rehearsal player for Windows.
```

`BENCH` in the second command means the clickable beat-grid page: build it
with `python3 -m chorale.bench`, publish it, and read the spans back with
`python3 -m chorale.instructions`.

Written up after repairing one badly-converted TTBB octavo end to end, then
extended by a second job that took a scanned SATB octavo through OMR repair,
a TTBB revoicing, and print layout. The numbers below are measured,
not guessed. Everything here assumes the goal is a file good enough to *sing
from or synthesise*, which is a much higher bar than a file that opens.

**Decide the deliverables up front.** Steps 0–5 produce a *print-faithful*
file: what the engraver wrote, nothing more, suitable for Sibelius/Dorico/MuseScore
engraving and for most synths. Step 6 is a separate, opt-in post-process that
rewrites lyrics so Sibelius's Cantai singer sounds every note; its output is *not*
for printing. Steps 7–8 are for the other common ask: re-voicing the piece for a
different ensemble and laying it out to be printed and sung from. Step 9 turns
the finished score into rehearsal tracks, and Step 10 turns those into follow-along
score videos and a lyric sheet, printed and on video (10.1). Step 11 plans the rehearsals where a section leader teaches the notes
from tracks. Never mix the
Cantai file with the rest — deliver the faithful file always, and the Cantai file
in addition when asked for learning tracks.

**The scripts are files in this repository.** Run those; never rewrite one from its description here. *Scripts*,
near the end, says what each needs: `check_pdf_type.py`, `find_performer_instructions.py`, `musicxml_qc.py`,
`cantai_mode.py`, `lyric_collisions.py`, `stem_vs_score.py`, `stem_audit.py`, `verify.py`, `music_fonts.py`,
`rehearsal_mix.py`, `score_video.py`, `lyric_sheet.py`, `dance_sync.py`, `mp4out.py`. Larger pieces: the `chorale` package
(Steps 7–8), `dorico_reader.py` (a Dorico PDF read into MusicXML, 2.7), the
`scanproof` package (proofreading a transcription against its scan, 1.2), the
`voiceshift` package (recorded tracks revoiced in audio, and the bar grid of a recording, 9.5), the `mixset` package (a human singer's finished practice set, and old videos retimed onto new audio, 9.6 and 10.4) and the `lesson` package (Step 11).

**Nothing is delivered until `verify.py` has run on it** (Step 5), and its table
goes into the handback as printed. The rules in this file are prose, and prose
gets skipped: on the unaccompanied TTBB the extension lines were derived from the notes instead
of read from the PDF (2.5), check 10 was never run, and a
missing hyphen in a lyric was found only by eye. A check that exists as a script that fails
out loud does not get skipped.

**Nothing is copied to the user's computer until its checksum there matches.** Every
file, every time: scores, PDFs, mp3s, mp4s, plans, and this repository's own files.
The desktop bridge's copy reports success for a file it has written, not for what it
wrote: sending a newer version from a workspace path already sent from earlier put
the earlier copy on the user's computer, twice in one afternoon (a one-page lyric
sheet where the two-page one was reported delivered, and four repository files left
at their previous versions), and the first was found only by opening the folder.
Send each version from a path never used before (a fresh folder per round), then
compare `md5sum` on both sides, and for an mp4, whose copy can arrive a few KB larger
with the same content, the streams instead:
`ffmpeg -i x.mp4 -map 0:v -c copy -f md5 -` (and `0:a`). Staging a file from the
user's computer into the workspace gets the same check before it is edited: a stale
copy edited and sent back overwrites the user's newer work. Say a file is delivered
only after the checksums agree.

**Every claim about pitch, interval, rhythm or harmony is computed, never
eyeballed or recalled.** This covers what you tell the user, what goes in a
handback, a commit message or a "why" note, and what you predict a change will
or won't do. Work it out in code, in a form where the answer is arithmetic:
- pitches as step/alter/octave and MIDI numbers
- intervals as a count of diatonic steps plus a count of semitones, both
  from those
- rhythms as onsets and durations in exact fractions of the beat
- harmony as pitch-class sets

Only then put it into words. A notehead's position in a PDF goes from geometry
to staff position to step/octave in code (2.2), not by eye and not by mental
staff-space arithmetic.

On an SATB with piano, a corrected engraving moved two soprano noteheads up
6.8 pt, two staff spaces. That was reported as "up a third". One staff space
is already a third, so it was E4 to B4: four steps and seven semitones, a
fifth. The next claim was just as fluent and just as unchecked: the fix
"wouldn't change any unison shading". But B4 put the soprano exactly an octave
above the bass for the whole bar, and the lesson marks changed. Both were
caught afterwards by eye, not by the work. If a musical fact can't be computed from
what's at hand, say that instead of naming one.

```
pip install pdfplumber lxml music21 verovio cairosvg pillow numpy fonttools brotli slab reportlab pypdf pycairo
# and poppler-utils for pdftoppm / pdftotext
```

**No song titles in this repository.** The pieces this method is used on are
commercial, and their names stay out of the repo: out of SKILL.md, README.md,
the scripts and their comments, commit messages, and any file committed here.
That covers the title, the composer, lyricist and arranger names that identify
the piece, publisher catalogue numbers, and quoted lyric fragments longer than
a generic word or two. When a lesson goes into this file, describe the piece by
what it is — "the unaccompanied TTBB", "the scanned SATB octavo", "a TTBB
with two soloists and piano" — and write examples with a public-domain title
(*Shenandoah*) or none. The piece's own folder is a different matter: PDFs,
MusicXML, stems, bench pages and mp3s are named after the song as usual, and
never live in or get committed to this repo (`.gitignore` refuses score, audio
and bench files as a backstop). Before committing a change to this repo, search
the diff for the titles of the pieces worked on in the session.

The only thing fetched from the network is the MusicXML schema, at verification
time (Step 5).

## This repository is public

Write every lesson in general terms. Nothing that identifies the user goes into a file or a commit message here: no
names of people (track makers, arrangers, directors, singers) or choruses, no site the chorus posts on, no song
titles, file stems or lyrics beyond a single word needed for a technical point, no home or Dropbox paths, no quotes,
rulings or stories of the user's rehearsals and concerts, no date that dates a rehearsal. Keep the rule and its
technical evidence (bars, tempos, measurements, what went wrong) under a neutral label ("a TTBB ballad", "a
human-sung set"); the specifics belong in the song's own `_build/` notes. Dates of work and measurement are fine.

## Design before you build

Before writing a script or running a process that produces something (a transcription, a stem, a player map), write
down what the output is, piece by piece, and for each piece what evidence fixes it. Wherever no evidence fixes a piece,
say what will check it instead. List every way a piece can come out wrong, derived from that account rather than
remembered from past faults. Each failure gets a check that runs on every build and covers everything the user sees,
not only what is easy to score. Name the assumptions that only data can settle, with the test for each. Agree the design
with the user before running anything.

When a fault turns up anyway, find which step of the design missed it. Fix that step, turn the lesson into a check, and
run it over every output already made before calling the fix done. A fault the user finds is a gap in the design, not
just a bad item; a fix that names one bar or one song has fixed the item and left the design as it was. A sentence of
advice in a README fails the same way when it could have been a check. So every correction from the user becomes three
things: a rule here, an automatic check wherever one is possible, and a sweep of every existing output.

Write down every property of the input the design relies on, and check each one against every input, not the first:
nothing about a file is constant until it has been measured to be. A scan's pages need not share a size (in one TTB
octavo pages 2 and 4 are 1224 pt tall and the other five 1008 pt), a page's crop box need not
be its media box, and a score's systems, clefs, keys, meters and first bar (a pickup) change within it. The player took
one page height for the whole PDF and drew every cursor on the taller pages 216 pt below the music.

**Anything that follows or reads music starts from how a musician who knows the piece does it.** Before choosing a
signal method for an alignment, a score follower or a reader, write down how a singer or pianist who has rehearsed the
piece would do the job. They count beat by beat in order, expect the next pitches and attacks from the voices and the
piano separately, and recognise landmarks. They know where the holds and tempo marks are, and shrug off a wrong note
or a pianist's fill. Make each habit a part of the design, and ask the user which bars might confuse it. The phone-footage
maps were generic audio fits (an offset and a tempo ratio per 6 s window) with no bars or counting in them.
They slipped whole beats after holds, in grooves and through a stringendo, which no musician would do, and every downbeat had to be
tapped by hand (`roomsync/DESIGN.md`).

Bound the scope by what the inputs plausibly are, say so, and check the boundary with the user while designing: the
user's boundary for score PDFs is anything that reads in forScore on an iPad without nasty surprises, which rules out sideways
pages and rules in mixed page sizes and crop boxes.

The score is the copy the singers hold. Find out where that is recorded (the site or shared folder the chorus gets
its music from, a file the user names, a folder kept for exactly that copy) and take it from there. If nothing records
it, ask the user. Never infer it from file names or from which file looks published. Match it to the local file by MD5
(or by name, size and page images, and say which), and record that per song in the design. It can be our own
engraving: an adaptation made for the chorus is the score, and a publisher's octavo the singers no longer use is not.
Choosing "the original" from file names once took the publisher's PDF for a song whose singers hold an edited
adaptation, and put the adaptation among "our engravings, not originals"; two finished transcriptions had been
checked against an unposted copy of their scan.

**Bring every rule the repository already holds.** A new thing that draws music, words or chords (a slide page, a
player, a video, a trainer, a part) starts by gathering every engraving and layout rule written anywhere here: this
file's Steps 2.4-2.5, 3, 5, 7, 8 and 10 and its scripts' checks, each project's DESIGN and README, the chorale code
and the handoff notes. List them in the design, check the new work against each with a render, and fix it or say why
a rule doesn't apply. The carol slides were built as if from scratch: an upper part's own words drawn under the staff
(7.7 and `divided_part` set them above), held syllables with no extender line, barlines through the words between
staves. Each one was found in review, one at a time.

Say what a claim was read from. "The MusicXML has no piano part" is what a part list shows; "the song has no piano" needs
the score read.

**Anything a person operates (a tap page, a trainer, a prompt to answer): write the walkthrough before any code.**
Go moment by moment from the page opening to the user closing it. At each moment, say what they see and hear, what they
must do, and what they know right then. That includes how they know where they are and what comes next. Write the
exact on-screen wording in the walkthrough, since the user only sees that wording and never the design behind it.
- **A lead-in before every timed action.** Any action that must land at a moment in the music needs enough of the
  music heard before it that the user can feel the pulse and count in. Two bars is a floor, and a count-in works too.
- **Know which moment it is without watching the screen.** People time an action by expecting it from the music. They
  can't react to something that moves on screen in time.
- **Every slip.** Say what happens when a key comes too early, too late, twice or not at all. Say the same for getting
  lost, for wanting to stop, and for going back. Say how the user notices each one and how they recover.

Then give the walkthrough, and nothing else (no code, no design notes, no conversation), to a fresh subagent told to
play the user. Have it report every moment where the user can't know what to do. Have it also report every wording
that could be read two ways. Revise and repeat until nothing it reports would stop the user. Then show the user the
walkthrough and the critique, and get their approval before building. Both tap pages built for one job
failed in ways a walkthrough would have shown:
- **Four-bar prompts asked for the downbeats with no lead-in.** Bar 1's prompt started where the audio did, with
  nothing heard before beat 1 to count in from.
- **A highlight moved one beat per tap, worded "tap as the highlighted beat sounds".** Nobody can react to a cursor in
  time, and the wording reads as one prompt per beat.

Example: the player maps were checked by `pitch_guide.py check`, which scores sung notes only. The beats that fit is
least sure of are the ones no voice sings, so the check couldn't see them. Fixing one song's intro, then its middle
section, one at a time, left the same fault in 26 of 30 maps until `player/unvoiced_check.py` looked at all of them.

## A transcription is the whole page

Transcribe every staff of every system, piano included, and everything printed on them: notes, rests, ties, slurs,
dynamics, hairpins, articulations, fermatas, tempo and expression words, staff text, boxed rehearsal marks, repeat and
ending marks, chord symbols, and lyrics. Never transcribe only the voices, or only the staves the job at hand seems to
need. The only exception is one the user writes explicitly for that piece. A voice-only transcription left the player
maps' voiceless bars with no written accompaniment to time them against: the piano that fixes those bars was printed
in the scan and missing from the file.

Where the print itself leaves a syllable out (a hyphen under a note with no syllable, while every other part sings the
word whole), keep the sung syllable and list the place in the handback.

**How a whole-page transcription is built and checked** (seven scanned octavos, 2026-11-14):

1. Type the whole score in one `chorale.fullscore` file (its docstring is the format: notes as score text, then
   `@part`, `@dir`, credits, `@credit-page`). Build it with `python3 -m chorale.fullscore` and nothing else. When the
   page prints something the builder cannot write, extend the builder in the repo and rebuild; never patch the
   MusicXML afterwards in a song's folder, and never stand in invented text for a mark ("three tremolo strokes" written
   as words is wrong twice: the words are not printed and the strokes are missing).
2. Proofread every staff with scanproof (1.2), the piano included, reading pitches from `scanproof zoom` against the
   named guides: the automatic head reader is a donor at most (it read A5 for E6 in one bar of sixteenths).
3. Write `completeness.json` (every printed staff, every system's staves and bars) and run `completeness_check.py`.
   For a scan, the marks check needs `marks.tsv`, typed by a second reader who never sees the transcription. Its
   disagreements are settled on the page, one crop each: on the first seven songs it found missed tenutos, accents on
   the wrong staff, an extra dynamic, lost chord suffixes and marks a bar early, and was itself wrong as often.
   A finding goes into `reviewed.tsv` only with what the page shows; a checker or builder limit is fixed in the
   repo, not noted away.
4. Anything printed that the file still lacks goes into `completeness.json`'s `known_missing`, which fails the check
   until it is empty. A stamp means complete, not "complete except".

A check picks what it reads by what that thing is, never by how often or where it happens to stand. The lyric font
was once "the most common font": in one score two sizes printed exactly as many letters, the parts after the score set
lyrics bigger, and a scaled page used a third size; it is now the font whose words are the file's sung syllables, per
page, on the score's pages. A mark between two systems once went to the nearer one; it goes to the one that has a mark
of that kind unmatched. A hairpin was counted where its lines meet, which for a diminuendo is its end: the file's side
counts it there too. Each such fault was swept over every checked song when it was fixed.

`completeness_check.py` compares a MusicXML with its score (Step 5) and runs on every transcription; nothing built from a
transcription (a player map, parts, a lyric sheet, a video) is made from one that has not passed it. A map with no
rehearsal marks while its score prints them is a transcription error, fixed in the transcription.

## Step 0 — Triage. This decides everything.

Do not start converting until you know which kind of PDF you have.

```
python3 check_pdf_type.py score.pdf
```

**VECTOR** (exported from Sibelius/Finale/Dorico/MuseScore): every notehead is a
font glyph at an exact coordinate, every slur is a bezier, lyrics are a text
layer. Do not run OMR. Read the file. Go to Step 2.

**SCAN** (photo/photocopy): pixels only. OMR is the only route. Go to Step 1.

A PDF can look identical on screen in both cases. Check, don't assume. In the
case this was written from, the PDF was a 2008 Sibelius 4 export — 1,568 music
glyphs, 1,940 vector paths, zero images — and the OMR being used
was solving a problem that did not exist.

`check_pdf_type.py` only knows the font names listed in it. A Sibelius export in
**Helsinki** (Sibelius's other house font) reports "unrecognised music font" —
it is still fully extractable, with the same code points as Opus once you undo
the Mac Roman mapping (see the appendix). Add the font name to the script when
you meet a new one.

It also prints each music font it found and where its code points are read:
the appendix (Opus, Helsinki), `music_fonts.py` (Finale's Maestro, Petrucci and
MaestroPercussion; Overture's AloisenNew), SMuFL code points (Bravura, Leland),
`dorico_reader.py` (Dorico). A font with no map yet: map it before reading a
note. Render every code the PDF uses from the embedded font file (by glyph name,
so a subset's odd cmap can't hide it) and crop one instance of each from the
page, look at both, and add it to `music_fonts.py` with a SMuFL glyph name;
never fill a table from memory or from another font's layout. `verify.py`
(checks 11, 12, 17), `completeness_check.py` and `find_performer_instructions.py`
read the new font from there. Two traps met so far:

- **One text, two glyphs.** A PDF writer that puts glyphs its encoding lacks in
  a second, symbolic subset numbers them from `!` in order of first use and
  gives them a made-up text: in one Overture export `#` was a bass clef in one
  subset and a natural in the next. Map such a font by the glyph's *name* in
  the embedded font (the same in every subset), as `music_fonts.py` does for
  AloisenNew; a char's subset is its `fontname` prefix.
- **Lines drawn as fills.** Overture draws barlines and the line joining a
  system's staves as filled rects under 0.8 pt wide, and snaps each staff line
  to the device grid (gaps 3.96, 3.72, 3.96, 3.96 pt). `verify.py` reads such
  rects as lines and allows 7 % between a staff's gaps; heads far from the top
  line can then read 0.15 half-space off in check 12: crop them before calling
  one a misplaced note.

## Step 1 — If it's a scan

OMR is genuinely required. Expect to repair it. The failure modes seen in real
commercial OMR output, all from one 64-bar piece:

- **A hidden time signature carried forward for 39 bars.** The engraving had a
  2/4 bar and then returned to 4/4 *without printing the 4/4*. The OMR read every
  symbol correctly and never noticed that 39 consecutive bars contained twice
  their declared meter. About half those bars were then truncated to 2/4 —
  music silently discarded — and half were left overfull, where the editor
  displays the first half and hides the rest. This is what "measures are missing
  their second halves" looks like.
- **Clef-octave flip-flop.** A treble-8vb tenor staff exported as treble and
  treble-8vb alternately, eleven times, with pitches rewritten to match each
  flip. Notation looks fine; playback jumps octaves.
- **Dropped chord tones** — a four-note chord read as three. Invisible to any
  duration check.
- **Garbled lyrics** — a two-word phrase broken into stray letters and quote marks, `1S` for `is`,
  `taıns` for `tains`. For synthesis the lyrics *are* the deliverable, so this
  alone can make OMR output worthless.
- **Lyric fragments filed as tempo directions**, floating above staves.

Run the QC script (Step 5) on anything OMR hands you, before you build on it.

### 1.1 Treat OMR output as a donor, not a draft

On a 67-bar SATB-with-piano octavo the commercial OMR (Newzik/Maestria) was
worth keeping only for the **piano**, and even that needed twenty hand repairs.
The vocal staves were faster to transcribe from scratch against image crops than
to audit: the OMR had dropped a chord tone here, read G3 for B3 there, A4 for
G4, C♮ for C♯ — and nothing in the file tells you which readings it got right.
Budget the job as *transcribe the voices, repair the piano*; the piano is never left out (see "A transcription is the whole page").

Hand-transcription wants a compact text source you can read and diff, not XML.
A one-token-per-note line format (`B3q=hap- B3s=-py F#3e. E3q=day`, `R`
for rests, `~` for ties, `(` `)` for slurs, one block per voice, one line per
bar, bar number as the line label) is fast to type, trivially checkable against
the meter, and makes a revoicing (Step 7) a text edit rather than an XML edit.

**Check the OMR's bar numbering before you trust any bar reference.** That file
had 69 measures for a 67-bar piece, and real bars 19–20 were filed as measures
21–22 *in two parts only*, the rest unshifted. Write an explicit `real bar → OMR
measure` map per part and route every repair through it. A repair applied to the
wrong measure looks exactly like a repair that didn't work.

**Work from crops, not pages.** `pdftoppm -r 300` the scan, then cut each system
and each questioned bar to its own PNG and look at it. A crop of one bar answers
"C♯ or D?" in seconds; a full page does not. Keep the crops — you will come back
to the same bars when the user reports a problem three rounds later, and a
named crop library (`pf_b47rh.png`, `z05_b25.png`) is the difference between
re-answering a question and re-deriving it.

**Hand transcription from a scan: the text format has what a scan needs.** On a
scanned unison TTBB with piano (a film song, 65 bars), a 16th-triplet ornament and
a spoken passage in x-noteheads forced a separate builder for that piece, because
`chorale.scoretext` had no way to write them. On a scanned SSA with piano, the
next piece's builder had its own parser. The parser now takes everything those
two pieces needed, and `musicxml.note_xml` writes it out:

- `x` before the pitches: an x-notehead (`xE4e=hey`).
- `3` after the duration: a triplet member (`C5q3`).
  `scoretext.mark_tuplets` places the brackets. `ScoreSpec.divisions` must then
  be a multiple of 3, and `ticks()` raises if it is not.
- `~` on one pitch of a chord: a tie on that pitch only (`Ab4~,C5q`).
  `scoretext.link_ties` sets `tie_stop` per pitch.
- `H`: a hidden rest. `M`: a whole-bar rest, written with no duration.
- `{flags}`: words for the piece script to draw (`G4q{marc}`).
- ` | `: two voices in one bar. Parse with `parse_score(path, voices=True)`.
- `@NAME = tokens`: a macro. `&T` or `&24`: this bar is the same as that
  block's bar, or as bar 24 of this block.

Write the piece in this format rather than writing another builder. Section 1.2
proofreads a transcription in this format against the scan.

### 1.2 Proofread a hand transcription against the scan

A hand transcription from a scan is not done until it has been compared with the
scan by `scanproof/`. The comparison covers every staff of every bar, from the
pixels. Reading it over by eye does not replace this. On an SSA-and-piano octavo
from a phone scan, the transcription had been checked by hand bar by bar, and
errors still reached the user: a phantom head inside two tied chords, and wrong
spoken notes. `scanproof` then found four more errors that the hand check had
passed:

- a piano chord with E♭4 F4 for F4 G4, in two bars;
- a B♭3 added under two beamed eighth chords, in two bars;
- a voice note a step low.

Three things about where the errors were are worth knowing before you start:

- **They were systematic.** One kind was touching chord heads, two notes a third
  or a second apart, read as an extra head between them. The eye makes the same
  mistake that a naive detector makes. The other kind was a bar typed by analogy
  with a parallel bar that the engraver had changed. A `&` reference then copied
  the error into every bar that pointed at it. When one of these turns up, check
  every other chord and every other parallel bar of the same kind.
- **The transcriber's sense of which notes were doubtful did not predict where
  the errors were.** Check everything, not just the bars you are unsure of.
- **Ask the user with pictures, not note names.** Show the scan crop above and
  the transcription's rendering of the same bars below
  (`python3 -m scanproof question`). "B♭4 or C5 in bar 51?" makes the user
  find the bar. The pair of images shows the error at a glance.

**A score whose systems change their number of staves, or a page with two kinds:** cut each system to its own image and give
scanproof one project per run of the same staff count. On a TTBB phone scan with solo staves coming and going (98 bars, 5 to 7
staves), six projects worked; the detector supplied four system-end barlines it could not see, all right on the overlays' numbers. Dump what `heads.read_staff` reads per bar before typing: it is
most of an OMR for filled heads (it misses whole notes and reads ledger notes poorly), and typing against it is quicker.

**A singer's stems are a second proof.** With a practice set in hand, pYIN each part's stem at each note. On that scan it found
what scanproof cannot: an accidental carried through the bar typed as natural on a later beat (the print shows no sign there, and
a head-position check is happy), in four bars, on every staff that had it. Low bass eighths read a semitone sharp from the scoop; look for
patterns, not single notes. Where stem and print disagree in one part only, the print wins and the user hears about it.

**Look at notehead sizes, not only positions.** Small (cue-size) heads mean something: on that TTBB scan,
every bass "split" into octaves printed the lower octave small, an "if you prefer" note, with the upper note the
one sung (and in places the one the baritones sing too). The transcription had typed them as full-size chord
notes, so the open file, the videos and the player's map all treated the optional low note as the part. scanproof's
pitch check passes them, since the pitches are right. Measure them: threshold the crop, open with a 5×5 square to
drop staff lines, stems and ledger lines, and compare each blob's area with the full-size heads beside it (full
heads about 20 px wide at 300 dpi; cue heads 11–15). Look at a zoom of every split, because a ledger line through a
head or a curled page makes one size misread. Hollow heads need a look by eye. Mark them `<type size="cue">`.

**Run it.** It works from the piece's folder, outside this repo:

1. Write `proof.json`; its format is in `scanproof/project.py`. It gives:
   - the page images (`pdftoppm -r 300 -png`),
   - the transcription (`score`, the score text, or `musicxml`),
   - every system's staves from top to bottom, with each staff's clef, whether
     it has x-noteheads, and the blocks it is transcribed in,
   - the key,
   - `grand_staff` for a piano's two staves.
2. `python3 -m scanproof bars proof.json` drafts the bar table from the
   detected barlines. It also draws every page in `out/overlay/`, with staff
   lines in red, barlines in blue, system ends it had to guess in orange, and
   bar numbers.
   - Check every page.
   - Correct the draft and save it as `bars.json`.
   - Copy the printed bar number at each system start into `first_bar`, so a
     missed or invented barline raises at once instead of shifting every later
     bar.

   On the SSA, detection missed five barlines (pale ones, and system ends at a
   curled edge) and invented one (a column of stems). This table is the one
   step a person checks, because every finding after it depends on it.
3. `python3 -m scanproof check proof.json` reads and compares everything:
   pitch set, notehead kind, note value from beams and flags, accidentals
   against the key and the bar so far, and dots. It prints the counts and how
   often the note values read agreed with the transcription. Expect a few
   hundred findings on a 77-bar piece, nearly all of them the detector's.
4. `python3 -m scanproof review proof.json` writes review sheets. Each one
   shows the scan with every head the reader found circled and named, the
   beams it counted, the transcription, and the findings. **Look at every
   finding.** Do not sample them or skip a type. Each of the four errors above
   showed up as a "pitch set differs" finding, among about 200 findings that
   were all the detector's.
5. Where a sheet leaves any doubt, run
   `python3 -m scanproof zoom proof.json BAR STAFF [X0 X1]`. It enlarges the
   spot with every line and space named in the margin and a guide across the
   page. Decide a step from the zoom, not from the sheet: on a curved phone
   scan the eye misplaces a head by a step as easily as the detector does.
6. Fix the real errors, rebuild, and run `check` again. Their findings should
   be gone, and nothing new should appear.

**In the handback, list two groups separately:**

- **Real errors.** For each, give the bar, the staff, what it was and what it is
  now.
- **Detector errors.** Group them by cause and say that, for each one, the scan
  agrees with the transcription. On the SSA the causes were:
  - misses: heads in tight clusters, faint stems, pale heads on ledger lines;
  - false hits: beams, flags, tuplet numbers, stains, an accidental assigned
    to the wrong head of a chord;
  - wrong note values: a stem traced the wrong way through stacked ledger
    lines, a beam that leaves a stem on one side only, a missed chord head
    letting the stem window reach a beam.

Also name three more things:

- anything printed that the transcription cannot express (the SSA had a
  tremolo on a piano chord, which the value reader saw as three extra beams);
- print anomalies kept as they are (a dotted half that would overfill its bar);
- what was not checked: rests, ties, slurs, dynamics, articulations, and the
  words, which are compared separately against a lyric sheet.

## Step 2 — If it's vector: read the glyph stream

Use `pdfplumber`. The whole score is sitting there as typed objects.

### 2.1 Geometry first

**Staff lines** are horizontal vector `lines` in groups of five, evenly spaced.
Find them by scanning sorted line tops for runs of 5 with equal gaps:

```python
tops = sorted(l['top'] for l in page.lines
              if abs(l['y0']-l['y1']) < 0.6 and (l['x1']-l['x0']) > 150)
# then find runs of 5 whose consecutive gaps are equal within ~0.15pt
```

The length filter is not optional. Ledger lines are short (about 10 pt), but where
chords climb or drop far off the staff they stack at exactly the staff-line spacing, so a
run of five of them looks like a staff to a finder that doesn't check length. On a Finale
TTBB with piano, a finder written fresh for the piece, which counted any horizontal
segment, locked onto a stack of ledger lines instead of a real line in two piano
systems. Every note in them came out one staff line off. Check 12 still passed, because
the shifted positions were still whole half-spaces. Use `staves_of()` from `verify.py`
instead of writing a new one; check 17 (Step 5) is what caught this.

The gap is your **staff space, SP**. Measure it; do not hardcode. Everything
below is expressed as a multiple of SP so it transfers between page scales.
(In the reference file SP = 4.2525 pt.)

**Barlines** are vertical lines spanning a staff top to bottom. Take only those
present on ≥3 staves of the system — stems and slur edges produce false hits
otherwise. If the count doesn't match the printed bar count for that system,
tighten to "present on all 4 staves".

**Systems** are groups of staves (4 per system for SATB-with-piano, etc.). Build
a page→system→measure map once and reuse it.

### 2.2 Pitch: exact, from glyph position

Assign every glyph to the **nearest staff on the whole page** (not the nearest
of the current system — otherwise the top staff swallows glyphs from the system
above).

That rule is for glyphs drawn **on or beside their own staff**: noteheads,
rests, accidentals, clefs, dots, flags. **It is wrong for stems and beams**,
which are drawn away from the staff by design and routinely end up geometrically
nearer a neighbouring staff than their own. Do not assign those to a staff at
all — see 2.3.

Then:

```python
centre = (char['top'] + char['bottom']) / 2
d = round((staff_top_line - centre) / (SP/2)) * -1 - 2   # staff positions below the top line
```

That `- 2` is a font-baseline offset. **Calibrate it** rather than trusting it:
find the key-signature accidentals, which must land on known positions
(treble E♭ major = B♭ on the middle line, E♭ top space, A♭ second space), and
solve for the constant. Then verify against a bar you can read by eye.

Top line is F5 in treble, A3 in bass. Map `d` down the diatonic ladder.

**Note: `<pitch>` in MusicXML is SOUNDING pitch.** Under
`<clef><sign>G</sign><line>2</line><clef-octave-change>-1</clef-octave-change></clef>`
the note *displays* an octave above what you encode. Transcribe what you see on
the page, subtract one octave at build time for 8vb parts. Getting this backwards
puts the tenors an octave high in both notation and synthesis.

### 2.3 Rhythm: from noteheads, beams, flags and dots

- **Notehead type** from the glyph code (filled / half / whole).
- **Beams**: slanted beams are filled `curves` with exactly 2 distinct x values,
  each with 2 y values ~0.5·SP apart. Flat beams are `rects` of the same
  thickness. *You must handle both* — a beam that happens to be horizontal is a
  different object type in the PDF.
- Count beams crossing a stem's x within its y-range → 1 beam = eighth,
  2 = sixteenth, 3 = thirty-second.
- **Flags** are glyphs (unbeamed notes only).
- **Dots** are in a *different font* (OpusSpecial) with a different baseline —
  roughly 0.85·SP lower than an Opus glyph at the same staff position.
  Calibrate separately. Dot x-offset ≈ 1.6–2·SP right of the notehead.
- **A chord prints one dot per notehead.** Count distinct dot *columns*, not
  dots, or you will read a dotted eighth as double-dotted (0.5 → 0.875).
- **Triplets** are marked by a "3" in the OpusText font. Find the group of 3
  consecutive equal-duration notes bracketing it and scale by 2/3.
- **Chord grouping keys on a shared stem, not a shared x.** Group the noteheads
  one stem claims. A chord's noteheads do spread over ~1.3·SP of x, because a
  second is drawn offset by one notehead width (≈1.28·SP) — but that spread is a
  *consequence* of the grouping, not the test for it. Two notes in different
  voices can print at the same x, and a stemless whole note sitting under a
  stemmed note there is not a chord member; grouping by x merges them. (One
  piano left-hand bar summed to 288 in a 144 bar before this was fixed.)
  Deduplicate identical (x, staff-position, glyph) triples — Sibelius
  double-strikes some glyphs for faux-bold, which otherwise produces phantom
  chord members like `C4+C4`.

**Stems and beams are page-global. Never assign them to a staff.**

Nearest-staff assignment (2.2) tips from one staff to the next at the midpoint
of the gap between their centres, and on a grand staff that midpoint is only
about 3 SP below the upper staff's bottom line. Measured on one reference page
at SP = 4.375: the piano right-hand staff ran 614.7–632.2 and the left hand
659.3–676.8, so the boundary fell at y = 645.75 — **3.10 SP below the RH bottom
line**. A down-stemmed lower voice clears that routinely. The beam under the RH
lower voice spanned 645.2–651.8, straddling the boundary, and the three stems
feeding it had centres 5.1, 2.9 and 0.7 pt from flipping. This is not a quirk of
one engraving: any grand staff, and any vocal staff carrying a stem-down lower
divisi voice, has the same geometry. A stem only has to reach ~3 SP below its
own staff.

So keep them in two page-global lists and let each staff query those:

```python
# per page, not per staff
V = [...]   # every vertical line of stem linewidth
B = [...]   # every beam rect and 5-point filled curve
```

- A **stem** is claimed by a notehead when its x matches the notehead's left or
  right edge and its y-range reaches the notehead's baseline.
- A **beam** counts for a stem when it crosses the stem's x **and** its
  interpolated y falls inside the stem's y-span.

Both tests are already in the pipeline; they just have to run against the
page-global list instead of a pre-filtered per-staff one. This is strictly safer
than proximity, because y-containment is what discriminates: staves sit ~45 pt
apart here and a stem is 11–15 pt long, so a beam belonging to the neighbouring
staff at the same x is 30+ pt outside this stem's span and cannot match.
Proximity throws away the one measurement that resolves the ambiguity.

*The symptom, if you get this wrong.* The beam vanishes from its own staff's
beam list, so every note in that group loses its beam count, reads as a quarter
instead of an eighth, and the bar over-runs. It is easy to misdiagnose: the
*other* voice on that staff is fine, and the bar-length check fires on the staff
rather than the voice, so "this staff is 36 over" reads like a missed dot or a
tuplet and sends you looking in the wrong place. The tell is that the over-run is
always one beam group's worth of notes and always on a staff carrying two voices.
On the reference file it cost nine bars — a 12/8 bar of 144 summing to 180, three
eighths read as quarters.

**Validate every bar against its time signature.** This is the single most
valuable check in the whole pipeline; it catches beam misreads, missed dots and
the hidden-meter trap in one line. When a bar over-runs by exactly the amount
that one note being longer than it should be would explain, the constraint tells
you which reading is right.

**Accidentals: attach by column, not by distance, and check every one.** Bar lengths,
the notehead grid and check 17 all pass on a wrong accidental, since the head is where
it should be. Engravers pack a chord's accidentals in columns right up against it, the
outermost furthest away: with a second in the chord (one head displaced right) and
three columns, the outermost sat 4–5 staff spaces from its head, past the 3.2–3.4 SP
cut-off the Finale TTBB with piano's extractor used. Eleven piano accidentals were
lost that way (E♭ read as E, G♯ as G), and the stems, mp3s and videos were all made
from the file before a proof of the video screens against the print found them.
Attach an accidental to the chord at the end of an unbroken run of accidentals (each
within about 1 SP of the next) directly left of it; a key signature is set off from
the first note by a clear gap and stays out of the run. Then scan: for every
accidental glyph on the page, the file's alter for the head it stands in front of must
be that accidental. Nothing else catches it.

**A key change can be printed only at the end of the system before.** Six courtesy
naturals after the last barline of a system, and no key signature at the start of the
next, is a change to C there. The same TTBB's extractor read the key from glyphs
before a system's first note and so missed it at bar 107 (as it had at 136, which was
patched by hand), and every note in the two bars before the next key signature came out
flat that the print has natural, in all six voices. Look past the last barline of every
system for accidentals.

**Where a mark sits decides whose it is, and nearest-staff can be wrong for marks.** An
articulation or dynamic hangs off its note, and on a crowded page it can be nearer the
next staff, even the next system's (the Finale TTBB: an accent under bar 1's low piano
octave went to bar 4's tenors; a basses' accent-staccato between the staves went to the
tenor staff, which had no note there, and was lost). Give a mark to the nearer of the
two nearest staves that has a notehead under or over it, within a few staff spaces. And
a glyph within half a point of a barline is collected into both bars: a dynamic printed
once came out twice.

### 2.4 Lyrics: from the text layer

Filter `page.chars` by font (the text font, not the music font) and by a y-band
just below the staff. Rebuild words by x-gap. Two thresholds matter:

- Gaps **within** a word are 0.00 pt.
- Gaps at syllable/word boundaries are ≥0.25 pt.

So split on gaps ≥0.25 pt and at hyphens; do not use a larger threshold or you
merge `hope`+`is` into `hopeis` and `we`+`know` into `weknow`.

Sibelius fakes bold by drawing text twice — `TThhoouugghh`. Detect
even-length strings where every character is doubled and halve them.

Sibelius attaches a hyphen to whichever syllable it was typed after, so the
text layer has `a-` `bout,` in one place and `be` `-long,` in another. Treat a
hyphen as shared by both neighbours; marking only one side leaves a syllabic
chain with a `begin` and no `end` (or the reverse), which a synth that rebuilds
words from syllabics then pronounces as two non-words. After building the file,
reassemble every hyphenated word from its syllabics and read the list — that
check also catches engraver typos (`smil-ling`, `wa-ater`, a missing hyphen in
`beau-ti ful`) that are invisible on the page but wreck pronunciation.

Performer instructions are not always italic. In the reference Sibelius file
`Solo 2 (tenor):`, `Bari/Bass`, `T1/T2` and `Everyone clap!` were upright
Palatino at 8.4 pt, separated from the 8.8 pt lyrics only by size. Filter the
text layer by font *and size*, not by style.

Assign syllables to notes **across a whole system, not per bar**. Per-bar
assignment loses any word that straddles a barline.

**Do not match syllable centre to notehead centre.** This is the single most
productive source of wrong-but-plausible output, and it is silent — the words
read correctly, they are just on the wrong notes, and you only find out when
someone sings it.

Engravers *centre* a syllable on its notehead **but left-align it when the
syllable is held over following notes**, so the extender line has room. A wide
left-aligned syllable's centre then sits over the *next* note. Centre-matching
slides it one note right. In the reference file this corrupted 17 of 64 bars,
always in the same direction.

The rule that handles both alignments:

> the syllable belongs to the **first note whose centre falls inside the
> syllable's horizontal span**, among notes that can legally begin a syllable.

"Can legally begin a syllable" matters. A wide word often spans a tied note:

**A tie continuation never begins a syllable.** It sustains the previous one.
So tie-stop notes are excluded from candidacy *during* matching — not patched
afterwards. (Extract ties first, then lyrics. Order your pipeline accordingly.)

Verify with slurs as an independent signal: a syllable must begin at the start
of the slur it is sung over. If span-matching and slur-snapping disagree, one of
them has a bug. When both are right they agree on every syllable, which is a
much stronger result than either alone.

### 2.5 Slurs, ties and melisma lines

A slur or tie is a **single cubic bezier**: a path of exactly two operators,
`('m', p0)` then `('c', c1, c2, p1)`. This is unambiguous and complete.

- Control points above/below the endpoints tell you which side the arc sits on,
  which is how you assign it to the right voice of a divisi.
- Match endpoints to noteheads: try a tight x-window first (±1.4·SP), then widen
  *asymmetrically* — a tie leaves the right side of its note and arrives at the
  left side of the next, so long notes need ~5·SP of slack on the appropriate side.
- **Dashed slurs** arrive as ~0.6·SP fragments tiling end-to-end with small gaps.
  Merge contiguous fragments at the same height and direction before matching.
- **A slur crossing a system or page break is two arcs** — one ending at the
  right margin, one starting at the left. Stitch by staff and system index.
- **Tie vs slur**: same pitch *and* adjacent notes → tie; anything else → slur.
- A **divisi dyad** draws one arc above and one below. If both match the same
  chord member, give the upper arc the top note and the lower arc the bottom.

**Lyric extension lines** (the `____` after a held syllable) are thin horizontal
lines in the lyric band. Ledger lines live in the same band — distinguish by
line weight (ledger lines are drawn heavier) where the engraver varies it. Finale
(Maestro) draws both at 0.48 pt; there, a ledger line is a short line on a
staff's ledger grid (a whole number of staff spaces above or below it) with a
notehead over it. They are an excellent independent
cross-check: every extension line that runs past a following notehead should
correspond to a slur or tie in your extracted set. In the reference file that
check came out 32/32.

They are also the **source** of `<extend>`, not merely a check. Deriving extends
from your note model ("a lyric-less, non-tied note follows") misses every
syllable that is held only by a tie — `seen` tied over the barline gets no line
at all, and Sibelius then draws none. Instead: for each syllable, find the line
that starts within ~2.5 SP of its right edge (or, when the syllable runs to the
margin, the leading segment on the next system), put `<extend/>` on the
syllable, and walk the following lyric-less notes under the line, across system
and page breaks. Then check both directions: every printed segment consumed by
exactly one syllable, and every extend you emit backed by a printed line (a
slurred melisma with no printed line is the one case to keep anyway). Do not put
a text-less `<lyric><extend type="stop"/></lyric>` on the held notes — no
engraver writes that, and Sibelius/Cantai treat it as an empty syllable.

Two consequences of taking the lines from the page rather than the notes, both
learned on the unaccompanied TTBB (TTBB closed score, Finale/Maestro):

- **A syllable held only by a tie often has no line.** `hands,` tied over the
  barline into an eighth, `man` likewise, a third word tied from an eighth into a half:
  the engraving prints none, so the file carries none.
- **Unless the same word on the same figure prints one nearly everywhere else.**
  A word-end syllable on an eighth tied into a quarter, printed with a line 28
  times and without one 4 times in the same arrangement: the 4 are the engraver
  dropping it, and a singer reading them sees a clipped word where every other
  statement is held. Give those the line and list them in the handback.
  "Same figure" is the word, its note value and the length it is tied through;
  "nearly everywhere" is more than half of those statements.
  `dorico_reader.matching_lines` does it; check 10 accepts the line on the
  same count, so an `<extend/>` that nothing else on the page backs still fails.
- **A syllable in the middle of a word held only by a tie gets no extender.**
  `long-` held over a tie into `-in'` prints a hyphen, and an `<extend/>` on
  `long` makes Sibelius draw a line where the hyphen should be. The note model
  says "held, so extend"; the page says "hyphen". The page wins.
- **Held over a melisma of moving notes, it does get one, even where the page
  prints only a hyphen.** `be-` sung on a slurred pair of eighths before
  `-gins`, with a hyphen and no line under the second eighth: the hyphen there
  is standing in for an extender, and a singer needs the line to see that the
  syllable is held. This is a deliberate disagreement with the engraving, so
  say in the handback where you made it. `chorale.events.finalize` does both;
  checks 10 and 14 accept the line.
- **Sibelius draws a hyphen after a first or middle syllable even when it
  carries `<extend/>`**; it draws the line only after a syllable that ends a
  word. So in the print and display files, end the word at the held syllable
  and start the rest afresh (`begin` becomes `single`, the next `end` becomes
  `single`): `mu ______ sic`, confirmed in Sibelius on a TTBB with piano.
  `chorale.musicxml.break_words_at_melismas` does it on the finished file. Make
  the Cantai copy from the file before that step: Cantai reads the hyphens to
  pronounce the word.

Where a line runs off the right margin, the leading segment on the next system
is not always drawn at the height of its own lyric line: Finale puts it just
above the staff whichever lyric line it continues. Pair leading segments with
the lines that ran off the previous system by system and count, not by
height.

A syllable printed under a tied continuation ("you – – oo" across a tie) is usually not an engraving slip to correct to a
slur. Pop and gospel arrangers write out what classical engraving leaves to interpretation, as it leaves the timing of a
final consonant: there it would be "you" with an extender, and the printed "oo" says it is sung with a near-aspirated
restrike on the held note. Keep the tie and put the syllable on the tied note as printed; the reader starts no syllable on
a tie continuation, so a build script places it.

### 2.6 Tempo: the arranger's words, and measuring a recording

A score with no metronome marks still has tempo in it. Words like "Bright Broadway 2",
"Tempo de <another song's title>", "MAESTOSO", "BROADLY", "STRINGENDO" and "SUDDENLY SLOW DOWN!" are
the arranger's tempo marks. List every one with its bar and propose a number for each,
or measure them from a recording, and put the result in as hidden tempi
(`<metronome print-object="no">` plus `<sound tempo>`, in the first part only). Words
that are not tempo: "ACAPELLA" is scoring, and a title engraved close to the first
staff is not a mark.

To measure a recording (chroma of the score laid out on the tempo map, dynamic time
warping against the audio's chroma, then onsets to fix bar starts):

- **Trim the audio to the music before aligning.** Plain DTW pins the last score frame
  to the last audio frame. A concert recording goes on past the final chord (a piano
  fill, applause, room tone): about 20 s on one YouTube rip. The alignment has to put
  that time somewhere, and it puts it wherever stretching the score costs least. Find the
  end of the final chord from the loudness and spectral flatness curves (applause is
  flat and noisy), cut there, and check the cut by listening to or looking at the last
  few seconds.
- **Repetitive stretches are where it goes wrong.** In a vamp (the same two chords bar
  after bar, sustained "Ah!"s, a repeat), every bar has nearly the same chroma, so DTW
  can slide or stretch it at almost no cost. On the TTBB above, bars 161–173 came out as
  20 s against the real 12 s. Before aligning, ask the user for the start and end times
  of any vamp or repeated section, align each piece between those anchors separately,
  and place bars inside the vamp from onsets.
- **Align against a score you have checked.** A misread staff (2.1) gives wrong pitch
  classes, which pull the alignment off in exactly those bars. Run check 17 first.
- **Report the measurements as a table** of bar ranges, marking, and tempo with the note
  value spelled out ("half = 138"): Unicode note glyphs may not be readable. Say
  where the measurement differs from what the user hears (MAESTOSO measured 88 on one
  recording that sounds nearer 100) and which value went into the file.

### 2.7 A Dorico export: `dorico_reader.py`

Dorico writes its noteheads in Bravura at the font's *optional* code points —
black `U+F4BE`, half `U+F4BD`, whole `U+F4BC` — not at the SMuFL ones
(`U+E0A2`–`E0A4`); rests, accidentals, dots, flags and clefs are standard SMuFL
(`E4E3`–`E4E7`, `E260`–`E262`, `E1E7`, `E240`–`E243`, `E050`/`E052`/`E062`).
Chord-symbol accidentals are BravuraText `ED60`–`ED62`, the slash in `B/E`
is `E87B`, the metronome note `ECA5`. Beams are filled rects (flat) and filled
4-point polygons (slanted); ties and slurs are filled crescents (`m c l c l h`);
hairpins are open 7-point polylines. With those, `dorico_reader.py` reads an open
score (one voice per vocal staff, piano on two) straight into MusicXML: glyph
baselines sit exactly on their staff positions, so no offset needs calibrating.
Its `Reader` runs `read().voices().pitches().ties_slurs().lyrics(...).marks(...)`,
with `.tempo_marks()` and `.fermatas()` after `marks()` where the score has more than one tempo mark, tempo words, a
swing mark or fermatas (they are opt-in because older builds add those themselves), then `melisma_lines(...)` and `matching_lines(...)` (2.5), then `emit()`; a per-piece build script holds only the page range, the lyric
font and size, the parts, and any word fixes (`lyric_fix`), and calls `finish()`,
which writes the print file and the copy before `break_words_at_melismas` that a
Cantai file is made from. Keep that script and its log in the song's `_build/`
folder, never here.

What the first two Dorico SATB + piano arrangements taught:

- **One PDF can hold the full score and the parts.** A 29-page file was 13 pages
  of score then each singer's part and the piano part, at other staff sizes. Read
  the score pages only (`range(13)`), and give `verify.py` a PDF of just those
  pages. The parts are then a free independent check: read each with
  `Reader(..., nstaves=1)` (the piano with `nstaves=2`) and compare the note and
  syllable sequences with the score's. On one piece every voice agreed note for
  note and syllable for syllable.
- **The piano can be set smaller than the voices.** Staff space is per staff, not
  per page (`verify.py` checks 12 and 17 measure each staff's own).
- **Dorico's lyric extenders are short.** A two-note melisma prints a line of 6 pt,
  under two staff spaces; take lines of more than one staff space. Lines stop a
  few points short of the right margin: a line ending within two staff spaces of
  it runs on to the next system.
- **A hyphen typed after a word's last syllable prints as a hyphen, or several.**
  `rol- -  a-way` (the `ling` never typed), `see-` before a rest, `long-`
  before a new word. The chain then joins two words (`rolaway`);
  read the word list (check 9) and fix each by hand with `lyric_fix`, saying so in
  the handback. Where a syllable is missing (a repeated note with only hyphens under
  it while every other part sings the syllable there), add it and say so.
- **A syllable set wide can cover a slurred note.** Choose the note that starts a
  syllable from the notes *not* inside a slur (`ri-` over a slurred pair, then
  `ver`): the slur is the melisma.
- **Academico's `fi` ligature has no Unicode.** pdfplumber reports `(cid:57)`, so
  "find" reads `(cid:57)nd`; map it.
- **A tie runs from the last note of a system.** An arc leaving the right margin is
  a tie only when it leaves the last note of its voice on that staff and the arc on
  the next system arrives at the same pitch on the first note of its voice; otherwise
  it is a slur continuing.
- **Two same-pitch notes with a note between are not tied.** Check that nothing
  in the voice sits between them before calling the arc a tie.

What the next two (a 4/4 piece with 2/4 bars, and a 6/8 one) added:

- **Read the time signature; never assume 4/4.** Its digits are Bravura
  `E080`–`E089` on the top staff, numerator row above denominator; each bar gets
  its own `meter` and length, and `<time>` is written wherever it changes. A part
  page's multi-bar rest prints its count in the same digits, as a lone row: the
  reader skips a lone row rather than read it as a meter.
- **Low notes of a piano RH chord can sit nearer the LH staff.** On ledger lines in
  the grand-staff gap, the nearest staff is the wrong one. A head outside its
  staff belongs to the adjacent staff when its stem's far end is inside that staff
  (`restaff_gap_heads`); its staccato, accent and accidental go with it. `verify.py` checks 12 and 17
  use the same rule (`head_staff`). Ties under such notes likewise go to the
  neighbouring staff when the nearest has no head at either end.
- **Words under ledger notes fall past the midpoint between staves.** Below a sung
  staff whose next staff is also sung, take words down to a staff space above the
  next staff; never into the chord symbols over the piano. A soprano line that
  dips low had lost seven bars of words to the midpoint rule.
- **Chord symbols come in two sizes.** Dorico sets `(add9)`, `(add11)`, `(omit3)`
  smaller after the kind (5.5 pt after 8.5): pass `marks()` a tuple of sizes. The
  kind keeps its printed text, and hidden `<degree>`s carry the additions. A lone
  `/B` means the chord stays and only the bass moves: write `G/B`. A slash that
  rises above the search band, or a 5-pt suffix at another size, is dropped: read
  the last bar's symbols against the page.
- **A slur can leave the margin clear of every stem**, beyond tie distance of any
  head; catch it as outgoing from the nearest chord. Slurs nested or ending on one
  note need their own `number`s (check 8 fails otherwise).
- **The fi ligature's cid changes with the export** (it follows the font subset), and Dorico 4.2 has an fl one
  too. The one table is `verify.LIGATURES`, which the reader uses; read the word list for a `(cid:` left over and
  add it there, never in a build.
- **Arcs across a page break can match no note** (build-log problems). Read each against the page: a tie there changes
  what is sung (a held note read as a new attack), so put ties and slurs on in the build before `lyrics()`, which uses them.
- **Fermatas** (Bravura `E4C0` above, `E4C1` below): `r.fermatas()` puts each on the nearest note or rest of its
  staff, and on the other voices' items at that onset.
- **Single-note extenders.** The score can print a line under a word sung on one
  note, with nothing after it. Where the singers' parts print none, drop it and
  say so (check 10 then reports it); where nothing else decides, keep what the
  score prints (check 14 then reports it). Either way it is a handback item.

What an unaccompanied five-part score (S, A1, A2, T, B, 154 bars) added, all now in the reader:

- **Pass `nstaves` and `staff_names`.** `Reader(..., nstaves=5, staff_names=['S', 'A1', 'A2', 'T', 'B'])`;
  the build log labelled staves S A T B and crashed on a fifth.
- **A tie keeps its note's alteration across the barline.** An F♮ tied into the next bar is
  printed there with no accidental and is still F♮; the key signature made it F♯. Check 17
  compares staff positions only, so it passed; list every chromatic note per part and read
  it against the page.
- **An arc between two heads on the same line is a slur when the second carries an
  accidental that changes the pitch** (E to E♭, G to G♯). Read as ties, check 8 fails them.
- **A hairpin across a system break** is drawn on the next system without its tip, as two
  thin (0.6 pt) slanted strokes that the beam reader took for beams. The reader now pairs
  them into one wedge and ends the hairpin there; before, it stopped where it started
  (Verovio: "hairpin is ignored").
- **A rehearsal letter on a double barline mid-system sits wholly left of it**, over the
  previous bar's end; five of eighteen letters came out a bar early. A letter now goes
  to the bar whose start is nearest the box's centre.
- **Close-set staves push each part's words nearer the staff below**, so check 10 needs
  `--lanes` with both lanes per part (`0b=Soprano,1a=Soprano,1b=Alto 1,2a=Alto 1,...`);
  the default lanes reported 61 disagreements, all of them lanes.

What a swung SATB + piano in G (108 bars, Dorico 6.2) added, all in the reader except the swing mark:

- **Triplets.** The digit is Bravura `E883`. `Reader.triplets` times at 2/3 the run of notes the digit is centred over,
  three of some value (a quarter and an eighth count), and the emit writes `<time-modification>` and `<tuplet>`.
- **A key signature is counted on the top staff only.** A wide piano chord's accidentals can stand more than a staff
  space left of the chord, and they were read as a key change (18 false ones) and lost from the notes. On other
  staves only that many leftmost accidentals are the signature.
- **A clef just before a barline takes effect in the next bar**, in Bravura `E052` at size 9 or `F472`, the small G
  clef (a staff that swaps treble for octave-treble). Pitches were right without this, but the file showed the wrong clef.
- **A trill's auxiliary note** is a small head between `E0F5` and `E0F6`: not a note of the bar. Check 17 reports that
  bar, which is expected. `E566` writes a trill mark. `E5D4` is a doit, written as `<doit/>`.
- **Chord symbols can sit nearer the staff above than the piano**, so the midpoint band loses them. Where the words
  are another size than the symbols, the band starts at the staff above. The kinds now include `m6`, `m11`, `dim7`,
  `9`, `9sus4`, and a small `(#11)` (`F4DE`), whose hidden degree is altered.
- **A swing mark is in Metrico** (`E230 E232 = E2A0`; straight is `E230 E232 = E230 E232`), which `marks()` skips:
  `r.tempo_marks()` reads it, or tracks come out straight.

What five more (Dorico 4.2 to 6.1, November 2026) added, all now in the reader; their builds keep only word fixes and
one three-voice bar. Rebuilding the seven earlier songs gave byte-identical files.

- **A flag goes with its stem's heads**, not the nearest staff: a down-stem RH lower-voice eighth hangs its flag nearer
  the LH and read as a quarter (`restaff_flags`).
- **Rests go to the voice they complete.** A two-voice staff's rest on or near the middle line went to the wrong voice;
  rests are moved between the voices where that makes both fill the bar, one way only (`rests_between`). A rest in the
  grand-staff gap more than 1.5 SP outside its staff goes to the other piano staff when it is just what a voice there
  lacks (`rests_across`). A whole rest above a stemless note is voice 1.
- **Ties go by voice.** An arc over other notes of a one-voice staff is a slur, whichever way their stems point; a
  stemless whole note can be tied over another voice's notes; across a break a tie leaves the last note of its voice
  and arrives on the first of its voice. These caught ties the hand fixes had missed (Bb2 wholes, RH across a page).
- **Two whole notes a second apart** sit side by side 1.7 SP apart: one chord, not two voices. A stem touching a head
  from the wrong side (a crotchet's down stem against the half beside it) gives the head up, and a down-stem chord's
  onset column is at its stem.
- **Faux bold**: bold lyrics and marks are each letter drawn twice in one place ("lloonnee", "rriitt.."); the reader and
  verify read each once.
- **Text in the chord symbols' font** ("pedal ad lib.", even interleaved with a "D") is a run with a word space in it:
  written as words, not a chord. Kinds now include `maj9` and `aug`.
- **An extension line belongs to the syllable just left of it**: in "And I___" it is in reach of "And" too (reader and
  verify check 10). A word at a system's right edge keeps letters that run past the staff end.
- **Tempo**: `marks()` reads only page 1's metronome mark. `tempo_marks()` reads every page's, a dotted unit
  (`ECB7`; dotted quarter = 75 sounds as 112.5), the words beside it ("Lively, Irish jig"), and the swing marks.

What an SATB with piano from Dorico 6.2.40 (nine tempo marks; 2026-11-16) added:

- **A tempo mark can start mid-bar.** Dorico sets the metronome glyph at its position's note: at a bar's first note
  usually, but over m69's last eighth and m93's beat 4 here. `tempo_marks()` keeps the onset and the file writes it
  as the direction's `<offset>`; `player/make_map.py` now reads that offset (it took every tempo from beat 1, and the
  map ran 0.4-0.6 s ahead of the stems from m69 on; the attack drift report did not show it, `pitch_guide.py check`
  did: 0.61, then 0.93).
- **A word printed under a chord symbol** ("Evenly" under E♭) interleaves with it left to right: chord symbols are read
  one printed line at a time, and a lowercase token no chord kind reads is words. Kind `m9` added. The fi and fl
  ligatures were `(cid:39)` and `(cid:61)`.
- **A syllable can be drawn twice, a hair apart** (the tenor's "er" read "eerr"): read the word list; fix it with `lyric_fix`.

What an SATB with piano from Dorico 6.2.31 (an alto staff that divides in its last three bars, bass slash bars; 2026-11-27)
added:

- **Slash regions.** Dorico's slash notehead is Bravura `F4E3`, one per beat, for beats with no pitch (improvise, or strum
  the chord). The reader counts them per staff and bar (`slashes`) and the emit writes `<measure-style><slash>` start and
  stop around each run; the bars hold rests. Its count below the staff ("(4)", "(8)", "(12)", bars of the region so far)
  is not written; check 10 lists it as unmatched words.
- **Staff text in the lyric font and size, a row below the words** (three instructions under one
  staff) is read as the words: the lower row wins. Read the build log's "2 lyric rows" lines; put the sung syllables back
  with `lyric_fix` and add the text as a `words` direction in `r.dirs`. `completeness_check.py` then reports the text as
  printed words no part sings: list each in `reviewed.tsv`.
- **The ligature table is keyed by cid, and a cid means different letters in different exports**: `(cid:61)` is "fl" in
  one 6.2.40 score and "fi" in this 6.2.31 one ("flnd"). The table can't hold both; fix the word with `lyric_fix` and read
  the word list (check 9) for a wrong ligature as well as a leftover "(cid:".
- **Triplet eighths whose beamed groups alternate stem direction** (one group beamed below, the next above, a piano RH
  in a swung section) are timed only for the up-stem groups; the "3" under each down-stem group lies in the grand-staff
  gap and goes to the LH, turning plain quarters into triplet quarters there. Check 11 shows the bars; time them by hand in
  the build before `voices()`.
- **Two voices on a sung staff with one line of words**: `melisma_lines` reads voice 2's notes at voice 1's onsets as
  notes held under voice 1's syllables and gives every syllable an extender. Take them off with `lyric_fix(extend=False)`
  after `melisma_lines`; a slur there can also start on the other voice's note at the same onset (check 8).

## Step 3 — Exploding a condensed score into one part per voice

For singing synthesis you need one monophonic part per voice, because a synth
cannot sing a chord. Condensed choral scores put two voices on one staff.

### 3.0 Read the score's words before its notes

**Before deciding who sings what, find the instructions that say who sings.**
`Basses only`, `Tenors only`, `unis.`, `div.`, `tutti`, `soli`, `tacet`,
`Soprano solo`, `men`, `women`. They are ordinary italic text above a staff.

They are invisible to every check in this document. Pitches are right, rhythms
are right, lyrics are right, bar lengths are right — and half the choir is
singing a passage marked for the other half. Nothing catches it but reading.
They also never survive OMR: in the reference file the commercial OMR dropped
`Basses only` entirely, and I then wrote a whole explosion pipeline that
duplicated every unison passage to both daughter parts without ever looking.

Extract every italic run, discard the ones that are only tempo or expression
(`Ritard`, `a Tempo`, `Gently`, `Big Ritard!`, bar numbers), and treat whatever
is left as a decision you must make. Attribute each one to the staff **below**
it — an instruction sits above the staff it governs — and to the bar it sits in,
or the next bar if its text runs up against the barline.

**Scope cannot be inferred; state it by hand.** `Basses only` ended at the next
bar because that bar is divisi — two voices on the staff means both sections are
singing again — but nothing in the text says so. Encode the scope explicitly
with the reasoning next to it.

Make the build **fail** on an instruction that has no rule, rather than
defaulting to "everybody sings". A script that stops is a script that cannot
quietly hand you a wrong file.

A staff's role can change over the piece, not only within a bar. In a TTBB
piece with two tenor soloists (the two-soloist TTBB below) the treble staff
was `Solo 1 (tenor)` for bars 1–38 and `T1/T2` from 39; the bass-clef staff was `Solo 2 (tenor)` then
`Bari/Bass`; and bars 35–38 were `Everyone clap!` X-noteheads on both staves.
Encode this as a bar-range → part map written by hand from the instruction
list, give the solos their own parts, and give claps their own unpitched part:
a 1-line percussion staff, ordinary noteheads on the line, a `<score-instrument>`
plus `<midi-instrument>` with `<midi-channel>10</midi-channel>` and
`<midi-unpitched>40</midi-unpitched>` (GM hand clap), and `<instrument id>` on
every clap note. X-noteheads on B4 of a 5-line staff with no instrument mapping
display fine in Sibelius and play nothing.

```
python3 find_performer_instructions.py score.pdf        # --start 0 for a pickup bar
```

The script derives the system and bar layout from the PDF itself
and prints every hit with its staff and bar number. Anything it reports needs a
rule written by hand; make your build refuse to run until it has one.

### 3.1 Splitting the staff

Rules, in priority order:

- **First, account for every part in every system.** List the staves the system prints and the parts each one
  carries. A part whose staff a system does not print rests there, whatever the music on the other staves looks
  like. A shared staff keeps its names: stems up are its named upper part, stems down its named lower part, even
  where the upper voice gets new words printed above the staff and the lower one holds a note. Do the accounting
  for each bar before reading anything else into a voice. On a TTBB with a tenor duet, the T. 1/T. 2 staff carried a
  new melody (stems up, words above) over a held note (stems down) while the duet's staff was hidden. That line was
  read as the duet because it was the duet's tune. The accounting says Tenor 1 sings it and Tenor 2 holds the
  note; the duet rests.

0. **When mapping an extracted event back to an XML note in a multi-voice bar,
   disambiguate by duration.** Two notes of the same pitch in one bar — a held
   pedal and a passing note — are otherwise indistinguishable, and a tie landing
   on the wrong one puts a syllable in the wrong voice.
1. **Chord on one stem** → upper notehead to part 1, lower to part 2. *One
   stem* is literal: take the noteheads that stem claims (2.3), not the ones
   sharing its x. A stemless whole note printed at the same x belongs to another
   voice, not to this chord.
2. **Two stems on one column** (one up, one down) → upper voice to part 1, lower
   to part 2.
3. **Unison (single note)** → duplicate identically to *both* daughter parts.
   This is what makes the output singable; do not leave gaps.
4. **Second voice starting mid-bar** — the print shares the opening notes and
   splits later. The lower part gets voice 1's material up to the split, then
   voice 2's. Encode the lead-in with `<forward>`, not a rest.

   *Check for this explicitly.* A second voice that starts on beat 1 and ends
   before the barline is a bug, and a bar-length check will not catch it, because
   voice 1 still sums correctly. Audit every voice's span, not just the maximum.

5. **Lyrics are on the chord's first-written note**, which is not necessarily the
   note you picked. Read the syllable off the whole chord group.
5b. **Never place a borrowed or duplicated lyric on a tie continuation.** In a
   divisi melisma one voice holds the previous syllable while the other takes the
   new text; the tie is what tells them apart. Enforce it at the point you emit
   the note, not as a later sweep.
6. **Engravers print words on only one staff of a homophonic pair.** Duplicate
   them to the other staff, matching **by onset**, not by requiring identical
   rhythms — the lower staff often has extra passing notes, which should become
   melisma rather than blocking the copy.
7. **Melismas**: `<extend/>` on the syllable; following notes carry no lyric.
   Take the extends from the printed extension lines (2.5), walked over the
   **whole part**, not per bar, or every melisma that crosses a barline is
   missed and every tie-only hold gets no line.

8. **A tacet instruction beats every other rule.** If a section is marked out,
   that part gets a whole-measure rest no matter what the staff contains.

Target invariants for each vocal part: no `<chord/>`, one voice per bar, every
bar sums to its meter, and every sung note either carries a syllable or is
covered by an `<extend/>` on an earlier one.

### 3.2 Editorial cues belong to a voice, and the only clue is their height

A condensed choral score is a grand staff: soprano and alto share the treble
staff, tenor and bass the bass staff. `mel.`, dynamics and hairpins are attached
to **one** of the two voices on a staff, and the only thing on the page that
says which is whether the mark sits **above** the staff (the upper voice) or
**below** it (the lower voice). Record the placement when you extract the mark
and keep it attached; "it is near the treble clef, so it belongs to the treble
part" sends every alto cue to the wrong singer, and nothing downstream notices.
`mel.` means *this part has the melody* and must travel with the notes it labels
through any explosion or revoicing.

Small/cue-size noteheads are load-bearing too. Where a divisi prints its upper
line cue-size, the arranger is marking it optional, which also tells you that an
adjacent `mel.` belongs to the full-size lower line. Preserve it as
`<type size="cue">`, or at minimum write it down.

## Step 4 — MusicXML element order (Sibelius rejects what others accept)

music21, Verovio and MuseScore silently accept out-of-order children. Sibelius
refuses to import. Order inside `<note>`:

```
grace? cue? chord? (pitch|rest|unpitched) duration tie* instrument? footnote?
level? voice? type? dot* accidental? time-modification? stem? notehead?
notehead-text? staff? beam* notations* lyric* play? listen?
```

Inside `<direction>`: `direction-type+ offset? footnote? level? voice? staff?
sound? listening?` — and only **one** `<staff>`.

Two real errors from this exact pipeline: `<notations>` emitted after `<lyric>`
(because slurs were appended to finished notes), and a duplicated `<staff>` in a
direction (because a staff number was added to a direction that already had one).
A third, from adding ties to an already-built note: `<tie>` goes immediately
after `<duration>` and `<tied>` goes inside `<notations>`; appending `<tie>` at
the end of the note validates nowhere. Write a normaliser that reorders children
to the canonical sequence and run it as the last step of every build.

## Step 5 — Verify. All of it, every build.

One check comes before the list below. `completeness_check.py` compares the file with the page: every staff printed
is a part, every word printed is in the file, every mark is where the page has it (SKILL.md, "A transcription is the
whole page"). The player's map scripts refuse a file without its passing stamp.

Run the script, on the **print-faithful** file (the Cantai file departs from
the page by design, and fails check 10 because of it):

```
python3 verify.py score.musicxml --pdf score.pdf [--lanes "0a=Tenor,0b=Lead,1a=Baritone,1b=Bass"] [--render pages/] [--original before.musicxml]
```

It prints one line per check below: PASS, FAIL, WARN, MANUAL (needs a person;
the line says what to look at), N/A (the line says why) or NOT RUN (the line
says which input is missing). Put the table into the handback exactly as
printed, with a sentence for every FAIL, WARN and MANUAL line saying what you
did about it. Do not deliver on a FAIL. A NOT RUN is reported as NOT RUN,
never dropped: an empty result and a check nobody ran look identical downstream.

`--lanes` tells it which part each lyric line of the PDF belongs to — `0a` is
the line above the first staff of a system, `0b` the line below it. With one
staff per part it defaults to part *k* below staff *k*; a closed score needs it
spelt out. Checks 10, 11, 12 and 17 read the PDF directly with the script's own
staff and barline finders, so they test the file against the engraving rather than
against your own extraction; they work on vector PDFs only.

Four things the checks got wrong on a Finale vector TTBB with piano, fixed in the script:
check 8 compared a tie on the upper note of a chord with the next chord's lowest note (a tie
on a chord member now needs the same pitch in the voice's next event); check 10 took an
extender between two staves for a ledger line because it sat on the upper staff's ledger
grid over a note of the lower staff (the notehead must now be on the same staff), and read
only the most common lyric size, missing two pages Finale had scaled a few percent; and
check 11 counted the courtesy key and time at a system's end as bars. Give `--lanes` every
lane the lyric lines land in: the tenor line between the staves came out as `0b` on one
system and `1a` on the rest.

On two Dorico SATB + piano exports the checks needed more, now in the script:
Dorico's notehead and rest code points (checks 11, 12 and 17 otherwise did not run);
each staff's own staff space (a piano set smaller than the voices put 1,516 heads
"off the grid"); extension lines down to one staff space long, and lines ending up
to two staff spaces short of the margin counted as running on; leading segments on
the next system matched to their lyric lane; `--lanes` taking `4a=-` to ignore chord
symbols set in the lyric font; the `fi` ligature; and a line where the page prints
only a hyphen after the syllable (2.5). `musicxml_qc.py` also stopped calling curly
quotes and an ellipsis garbled.

Tested on the unaccompanied TTBB: the delivered file passes; a copy with the two mistakes that
reached a delivered file put back (extenders on mid-word syllables, extenders on
tie-only holds) fails check 10 with 9 disagreements and check 14 with 18.

The checks:

1. **XSD.** Fetch `musicxml.xsd`, `xml.xsd`, `xlink.xsd` from
   `https://raw.githubusercontent.com/w3c/musicxml/v4.0/schema/` and rewrite the
   two `xs:import schemaLocation` attributes to point at the local copies.
   `lxml.etree.XMLSchema(...).validate(doc)` must be True.
2. **Bar lengths** against the meter in force. Zero exceptions.
3. **Ranges** per part via music21 — a tenor part reading B♭1 means you got the
   8vb clef backwards.
4. **QC script** below — lyrics, octave leaps in sung lines, clef-octave
   consistency. It reads the two parts of a shared staff separately, and lets
   a note with no syllable of its own sing the one the other part starts at
   that moment (the single shared line of 7.4).
5. **Render and compare to the PDF, page by page**, with Verovio + cairosvg.
   A render that looks wrong in a way your data doesn't explain means you have a
   pitch or octave bug, not a renderer bug.
6. **Every performer instruction found, and the scope you gave it.** If the list
   is empty, say you looked — an empty list and a list you never made look the
   same in the output.
7. **Hand back the judgment calls.** Every divisi bar, every place you duplicated
   lyrics, every literal-rest reading, every typo you fixed. The singer needs to
   know what you decided on their behalf.
8. **Ties and slurs pair up.** In every monophonic part, each tie start is followed by a
   same-pitch note carrying the stop; no tie runs into a rest. Sibelius plays an
   unpaired tie as a note held through whatever comes next. Every slur start is
   closed by the next stop of the same number in the same voice: on a shared staff
   a slur that starts in voice 2 and ends on a note merged into a voice-1 chord is
   closed by nothing, and is drawn on across the page to the next stop it finds
   (7.2).
9. **Words reassemble.** Rebuild every hyphenated word from the syllabics and
   read the list (see 2.4).
10. **Every printed extension line is consumed** by exactly one syllable, and
    every emitted `<extend>` has a printed line behind it (see 2.5).
11. **Cross-staff onset alignment.** Notes at the same onset in different staves
    share an x within ~1.5 SP. One line of code; it catches a mis-split voice or
    a mis-read duration before you ever look at a render.
12. **Every notehead lands on its own staff's grid.** Its computed staff
    position must come out a whole number of half staff spaces. A notehead
    assigned to the wrong staff lands at a non-integral position, because two
    staves in a system sit at arbitrary vertical offsets from each other. One
    line of code, and it is the only *positive* evidence that nearest-staff
    assignment (2.2) worked everywhere rather than merely not having been caught
    failing — including the ledger-line notes in a grand-staff gap, which is
    exactly where proximity is least trustworthy. On the reference file all
    1,949 noteheads came within 0.12 of an integer.
13. **Every voice can read its own part off a shared staff.** On any staff
    carrying two voices, reconstruct what each singer actually reads — the
    line-2 syllable wherever that voice has its own notehead, the line-1
    syllable wherever it is sharing one — and compare to that voice's own
    syllable list. Equality, or you have a lyric-line bug (7.4).
14. **No extender outruns its voice.** Every `<extend/>` must have a following
    note *in the same voice* for the line to run under. Verovio says
    "Syllable with underline extender under one single note" when it doesn't.
    The fix is to keep the tied note in that voice (7.4), never to drop the line.
    And the line must stop where its melisma does: the check walks each line to
    the next syllable on it and fails a line that crosses a printed rest or, given
    `--original`, runs under notes that sing words of their own (7.6). It also
    fails a line on a mid-word syllable held only by a tie (2.5).
15. **No lyric collisions in the layout you are going to print** —
    `lyric_collisions.py`, Step 8.
16. **A revoicing matches the original everywhere it was not asked to change.**
    Sample both scores on a 16th-note grid, per voice, and diff pitch and
    pitch-class; the only differences left should be the ones on the
    instruction list (7.5).
17. **The printed noteheads are the file's pitches.** For each bar and each staff, the
    set of staff positions of the heads printed in the PDF must equal the set the file's
    pitches would print at under the clef in force. When every head in a bar is off by the
    same amount, the check reports that shift: that is a misread staff (2.1) or a wrong
    clef octave. Tested on the Finale TTBB with piano: the delivered file differs only in
    one bar where grace notes had been left out, and a copy with the piano RH moved up one
    line in five bars fails in exactly those five bars. Check 12 passes on that copy. A
    FAIL here is either fixed or listed in the handback as a known omission (grace notes
    left out). Octave-shift lines (`<octave-shift>`) are read: heads under an 8vb line
    compare at their printed position.
18. **The printed accidentals are the file's alterations.** Check 17 compares positions
    only, so a sharp read where a natural is printed passes it. For each bar and staff,
    every accidental glyph (Opus, Helsinki, SMuFL, and the fonts `music_fonts.py` maps)
    goes to the nearest notehead right of it on its line or space, and the file must
    have that alteration there; every file note whose pitch needs a sign (the key, the
    bar so far on that pitch, all voices of the staff, nothing after a tie into the bar)
    must have one printed. A key signature is the first |fifths| signs of each staff at a
    system's start or a key change, before its first note (with a change's cancelling
    naturals); a sign the rules do not need is listed as a courtesy sign, not a failure.
    The summary counts signs compared and signs in key signatures: their sum is every
    accidental glyph on the compared systems, which is how to see nothing was dropped.
    Found by eye first, on a Sibelius TTBB with piano: a reader took a 4-flat key
    signature's last flat for the first note's accidental (D-flat for a printed D-natural,
    F-sharp for F-natural); check 17 passed. A copy with the five pitch-changing bars of
    that fault put back fails check 18 in exactly those five bars (and one bar it already
    reports, a head check 12 also misplaces). Runs where check 17 runs (the same staff count).

## Step 6 — Cantai mode (optional; not for printing)

The Cantai file is the print-faithful file made fit for Sibelius's Cantai singer, for learning tracks only.
`cantai_mode.py` makes it, by default:

- **Divisi: one singer per part** (below).
- **Melismas as printed.** Ties kept, each syllable whole on its first note, extenders as they were. On a
  two-part pop arrangement with a band (2026-12-17, Cantai 4.0.2) every tied melisma, 1-4 notes after the
  tie, was sung right, and the broken-up syllables of the old rule ("ti / i / i / ime.") sounded comic.
  Not yet tried on long tied melismas. The old rule is kept below, retired, behind `--break-melismas`: reach
  for it only where Cantai is heard holding a tied pitch through the notes after it, and then only on those
  bars if possible.
- **Drum sounds.** A drum-set or percussion part needs an explicit sound on every note. A drum staff's
  positions mean drums only by a convention the file does not carry: a part with one score-instrument, no
  `<midi-unpitched>` and no `<instrument>` on its notes imported into Sibelius silent. `cantai_mode.py` gives
  every part with unpitched notes one score-instrument + midi-instrument per sound (channel 10,
  `<midi-unpitched>` = General MIDI key + 1) and every unpitched note an `<instrument>`, chosen by display
  position and notehead from the common drum-set key (bass drum F4, snare C5, toms A4/D5/E5, hi-hat x G5,
  open hi-hat circle-x G5, pedal hi-hat x D4, ride x F5, crash x A5). Check that key against the score's own
  (a printed key, staff text such as "Conga Drums", what each head does in the music) and put every
  difference, and every position the key lacks, in `--drum-map` (JSON, e.g. `{"D4": ["Low Conga", 64],
  "F5 circle-x": ["Crash Cymbal", 49]}`); a position with no sound stops the script, naming its bars. A part
  whose notes already name sounding instruments is left alone. Listen to the drum staff after importing.
- **Tremolos softened.** Sibelius plays a tremolo as a stream of 32nds, each at the dynamic in force. Through a
  whole bar at ♩=174 (The Time Warp m124, a piano chord-to-note tremolo, no dynamics in the score) it hammered far
  above the rest of the piano (heard 2026-12-17); a pianist plays it as a light shake. In every part without words
  and without unpitched notes, `cantai_mode.py` writes each run of tremolo notes on a staff two dynamic steps below
  the one in force (mf -> p) and the dynamic in force again where the run ends; a part that prints no dynamic gets
  mf at each staff's first note so the level after matches the level before, and a keyboard staff with no
  dynamics of its own follows the part's. Marks go above staff 1 and below staff 2, so each applies only to its
  own staff. Real dynamic marks, not the `<note dynamics>` velocity attribute, because whether Sibelius reads that
  on import is unknown. At p the three-stroke tremolo still hammered, if less loudly: the 32nds come about 23 a
  second at ♩=174. So a tremolo of more than two strokes also gets two (16ths, nearer a pianist's shake; chosen
  over pp, and over plain held notes, 2026-12-17). Drum rolls are left alone. `--keep-tremolo-level` turns all
  of it off. Listen to the first tremolo after importing.
- **One caesura per gap.** Sibelius plays a caesura by lengthening the whole bar, every staff at once, after the
  current beat or the shortest note sounding at the mark (Sibelius Reference, "Caesuras and Breath Marks"). A print
  puts `//` on every staff, and MusicXML hangs each on the note before the gap: in a TTBB ballad's bar 14 the Basses'
  dotted half carried it at beat 1 and Tenor 2's quarter at beat 3, for one gap after beat 3 (reported as wrong in
  Sibelius 2026-12-18; the cause is read from the manual, not yet heard). `cantai_mode.py` keeps one mark per
  gap, on the note that starts last, and removes the rest; the print-faithful file keeps them all.
  `--keep-caesuras` turns it off. One caesura is still no guarantee with Cantai: in a ballad's export with a fermata
  and one caesura on beat 3, the four voices sang beat 4 at once and paused after it, while the piano paused first
  and played beat 4 two seconds later. Check that bar in every stem, voices against piano. What worked in
  the next export: no caesura or fermata, the note cut short with a written rest after it in every staff, under a
  slow metronome mark on that beat; ralls as a metronome mark on each beat, since the words alone are not played. In `chorale/fullscore.py`, a `breath` or
  `caesura` whose AT falls inside a held note goes on that note, and one it cannot place prints a WARNING (it used
  to be dropped in silence: Tenor 1's mark in the same bar).
- **Pedal for a "Ped. ad lib."** (`pedal.py`, a separate step, last.) Sibelius plays the words as no pedal, and a piano
  of broken chords sounds like a music box. `python3 pedal.py CANTAI.musicxml "TITLE (Cantai, pedal).musicxml"` chooses
  the changes from the bass and the clashes and writes them as hidden text, `~C64,0` on the new chord and `~C64,127` a
  32nd or so later, on both staves (Sibelius Reference, "MIDI Messages"). Then `--check IN OUT`, read the list of bars
  against the score, and overrule with `--change`, `--no-change`, `--dry`. It knows nothing of style: look at the last
  bar, fermatas, and runs. The print file never gets it.
- Respelled vocables and contractions (below), in the Cantai file only.

### Divisi: one singer per part

**Divisi: one singer per part, before anything else.** A Cantai voice sings one note at a time. On a TTBB
with a solo whose Cantai file kept the print's divisi on the staff (a two-note chord in three parts, and one bar
where the Bass staff had a held note in voice 1 over moving quarters in voice 2), every stem sang the top note of
each chord and voice 1 only: the lower notes were in no stem, and `stem_audit.py` passed the set. So the Cantai
file gives every divided part one part per singer, each carrying the whole line, and `cantai_mode.py` does it
first, by default (`--keep-divisi` turns it off):

- A vocal part with a chord or a second sounding voice in any bar becomes `Baritone upper`, `Baritone lower`
  (`upper`, `middle`, `lower` for three; more stops the script), which `rehearsal_mix.py` files as
  `(Baritone) lower`. Never a lone letter: a part named `Baritone b` came into Sibelius with its A3 drawn as
  B4, a major ninth high, where `Baritone a` showed A3. Suspected, untested: Sibelius read the "b" as a B-flat
  instrument's name. Ask what the
  chorus calls the halves before mixing (9.4).
- Outside the divided bars each new part is the old part, note for note.
- In a chord, upper takes the highest pitch, the next part the next; a part beyond the chord's size takes its lowest note. The
  note keeps the chord's words, beams, slurs, tuplets and articulations, and its own pitch's accidental and ties.
- Two voices on the staff: upper takes voice 1, lower voice 2. A note with no words borrows the other voice's syllable at
  the same moment, except a tie continuation or a note inside a melisma (a held note tied in must not re-strike).
- Ties left joining two different pitches are removed.
- It stops, naming the bar, where a second voice has chords too or does not fill the bar: split that by hand.

Check every split file against the print: at each moment the split parts' pitches together equal the print's,
the upper part is the top and the lower the bottom, the parts are unchanged outside the divided bars, and no sung note is left without
a syllable. On that piece a second, separately written split agreed bar for bar, and songs with no divisi came out
byte-identical. Hand over the new part names with the file: each new staff needs a Cantai voice in Sibelius
before rendering, and check in Sibelius that every new staff sits in the octave of the part it came from;
the tracks gain a predominant-left track per half.

### Respellings

**Respell vocables, in the Cantai file only.** Cantai pronounces each syllable
as though it were an isolated English word, so the `Li, li, li` and `Ni, ni, ni`
of a vocalise come out wrong — on the scanned SATB octavo Cantai
mispronounced them badly. Respelling to `lai` / `nai` in the
Cantai copy fixed it. Do it as a narrow regex over lyric text in the Cantai file
only (`[LlNn]i[,.]?`, preserving case and trailing punctuation), print the count,
and say in the handback which words were respelled. The print-faithful file
keeps the engraver's spelling. Look for this whenever the text contains
non-words: vocalise syllables, scat, and any invented syllable are the ones a
grapheme-to-phoneme model has no dictionary entry for. Short closing syllables of real words go wrong the
same way: a `-ful` + `-ly` pair was sung as one syllable ("fly"), and a contraction
printed as two words (`Ev'` `ry`) sang its second half as "rye". Respell each piece as a
word that says itself (`full` / `lee`; one word `Ev`-`ree`), only in the Cantai file,
and listen before the full export.

### Retired: breaking tied melismas (`--break-melismas`)

Kept as a record, in case a renderer holds a tied melisma again. Until 2026-12-17 this was the default.
Sibelius's Cantai singer reads lyrics from the score and, as of the reference score's renders,
**did not start a new sound on a note that has no lyric of its own when that
note follows a tie continuation**. It kept holding the previous pitch. The
notation is right, the ties are right, a sampled voice plays it right; only
Cantai sustains. Diagnosed on the two-soloist TTBB: bar 57, a syllable on an E♭ eighth →
E♭ half → E♭ eighth (tied), then D — Cantai held the E♭ through the D and the
following eighths; switching the staff to a Sibelius Sounds voice fixed it.
Pure slur melismas (no tie in the chain) sang fine. Adding text to the
lyric-less note fixed it.

So the workaround was lyric text on every note that must start a sound, and
nothing else: keep the print-faithful file as the deliverable for engraving and
produce a second file for learning tracks. Cantai's own guide documents only
that it "reads Sibelius's lyric hyphens to map phonemes correctly"
(https://cantai.app/sibelius); there is no published melisma rule, so expect
this section to age.

**The retired melisma rule, as implemented in `cantai_mode.py --break-melismas`** (runs on the finished MusicXML):

- A *melisma group* is a lyric-bearing note plus the lyric-less notes after it
  up to the next syllable or rest.
- If the group contains a tie continuation, every note in it that starts a
  sound gets a piece of the syllable: onset+vowel on the syllable note, the bare
  vowel on intermediate notes, vowel+final consonants (with punctuation) on the
  last. `gleams` over E♭ ~E♭ ~E♭ D B♭ C ~C D → `glea / ea / ea / ea / eams`;
  `now,` over C ~C D → `now / ow,`; `ful` over F ~G G → `fu / ul`; an in-word
  syllable such as `smil-` keeps its hyphen semantics on the outer pieces.
- A **dotted** tie-continuation in the middle of such a group is un-tied and
  re-sung on the vowel (`G3 half ~ G3 dotted quarter` → `G3 half`, `G3 dotted
  quarter: ea`). `--keep-dotted-ties` turns it off.
- `--untie-all` (with `--break-melismas`): every tie continuation inside a real melisma (a tie chain
  followed by at least one further sung note) is un-tied and re-sung on the
  vowel, so no tie survives in a melisma. Plain tied holds that lead straight
  into the next syllable (`seen ~`, `bright. ~`) are left alone; they never
  misbehaved. **This is the setting that finally worked** on the reference
  score; see the rounds below.
- Groups with no tie are left exactly as printed. So is everything outside
  melismas. Extension lines are re-derived so a piece gets `<extend/>` only if
  lyric-less notes still follow it.

**What to tell the user:** the pieces are pronounced by Cantai as isolated
words, so vowels drift (`lo` from `love` comes out "low"); pitch and syllable
timing are right, which is what a learning track needs. A bad piece is fixed
by retyping that one lyric in Sibelius with a phonetic spelling. The Cantai
file must not be used for printed parts.

**Do it minimally and in rounds, and expect the renderer to be inconsistent.**
The rounds of the retired melisma rule on the reference score: (1) every melisma note gets a syllable —
worked, but more than needed; (2) only after holds of 2½ beats or more —
too narrow, sustains reappeared where a melisma ran into a second tie;
(3) every sung note in a tie-containing melisma gets a piece, dotted
continuations re-sung — fixed most spots, but T1 still held bar 101 while T2,
whose XML was byte-for-byte identical, sang it correctly, with T1 soloed and the
Sibelius level meter flat during the hold: Cantai's own pre-rendered audio,
not a note event, and not something notation can address; (4) `--untie-all`,
which takes ties out of melismas entirely so no singer in the ensemble has to
stitch across one — that ended it. Keep the change log the script prints and
hand it over, so the user knows every place the file departs from the print.

## Step 7 — Revoicing, and collapsing voices onto shared staves

A director hands you an instruction list ("SATB → TTBB: soprano down an octave
to Tenor 2, alto to Bass, …, with these exceptions at bars 25–28, 43–44, 59–64").
This is a *transcription of someone else's decisions*, and the failure mode is
not wrong notes — it is quietly answering a question they already answered.

### 7.1 Work from a text source, not from XML

With the per-voice text format from 1.1, a revoicing is a new block of text per
new voice, every bar written out explicitly, one pitch per token. It is
readable, diffable, and you can hand the user the exact bars you produced for a
rule you were unsure about. Editing XML directly makes every question
"what did you do at bar 61?" expensive.

Read the instruction list back to the user in your own words before building,
and quote the bars. On the reference job an instruction that said "bars 61 beat 3
to 64 repeat the bar 59 beat 4 – 61 beat 2 span" was first implemented as
repeating a shorter span; only restating it caught that. When the user says a
restatement is false, treat it as a hard stop and re-read the source — do not
adjust the implementation around the misreading.

### 7.2 Merging two parts onto one staff

Two simultaneous events merge into one chord in voice 1 only when everything
printable about them agrees: same duration, same dots, same note type, both
notes or both rests, same tie start and stop, same slur start and stop, same
lyric text and syllabic. Anything else → voice 1 carries the upper part, and a
second voice follows after `<backup>`, with `<forward>` for its lead-in,
explicit `<stem>up</stem>` / `<stem>down</stem>` on the split stretch, and
`<voice>2</voice>`.

**A slur never changes voice.** The chord's one slur mark belongs to voice 1, so
a lower-part slur that starts in voice 2 (the parts split) and ends on a note
that merges into a chord (they agree again) is left open, and Verovio drew it
from bar 33 to bar 39 of a TTBB with piano; the reverse, a slur that starts on
a merged chord and ends where voice 2 has split off, leaves a stop with no start.
`collapse.merge_staff` keeps both ends of such a slur out of the chord, and
check 8 fails any slur that does not close in its own voice.

**The tie pass runs last.** `merge_staff` keeps a tie inside one voice, and in a later pass splits moments where the
parts sing different pitches after they have split in that bar. That later split could start voice 2 on a bar's first
beat with a note tied in from a chord of the bar before: the tie changed voice (verify.py check 8, "tie start with no
matching stop"; a TBB, 17 Dec 2026). The tie pass now runs again after the split pass until nothing moves. A sweep
over every user of `merge_staff`, the version before and after side by side, found it in that score only.

Parts diverge and reconverge **several times inside one bar**. A prefix merge
— agree until the first difference, then two voices to the end of the bar —
produces needless two-voice writing and duplicate lyrics. Sync on every position
where both parts have an event and the two are mergeable; write two voices only
in the stretches between syncs.

**Two voices on one staff, as drawn (a keyboard reduction that adds an instrument's
line to the piano's, or any shared staff).** Ruled on review, after a first build
drew one fixed voice stems-down through the other's tied chord:
- The voice lying higher takes stems up and the other stems down, decided per bar
  or per beamed group (never flipping inside a beam), whichever voice number it is.
- Ties and slurs curve away from the other voice: the up voice's over/above, the
  down voice's under/below (`<tied orientation>`, slur `placement`).
- Rests sit on their own voice's side and never touch another voice's element
  (notehead, dot, accidental, stem, beam, tie, slur, articulation, rest): move them by
  staff positions (`<rest><display-step>/<display-octave>`), above or below the
  staff if needed. Move a colliding rest clear in one jump: moved a step at a time,
  Verovio lifts the other voice's beam over the rest and the two climb together.
  Where two rests collide, move only the one nearer the outside.
- Check it on the rendered SVG, every bar, on the print layout and a screen-shaped
  render: no stem or beam of one voice crosses a tie or slur of another, no rest
  within a quarter space of another voice's element (glyph boxes from Verovio's
  `data/Leipzig.xml`), no rest outside the staff crowding a dynamic, text or chord
  symbol. A bar that cannot be drawn clean (one voice's notes inside the other's
  tied chord cross its ties whichever way the stems point) is listed and asked about
  with a picture, not hidden.
- **A reduction keeps the sounding music as its spine; voices and rests are
  re-organised for legibility, not preserved.** It is not a document from which the
  source parts, rests included, could be recovered. Hide a rest that only records the
  source's voicing (another voice of the staff starts with it and sounds through it);
  move a note into another voice of the same instrument where that voice rests, to
  avoid two same-way stems side by side; write a held chord as struck where the
  instrument's pedal holds it anyway and its tie would tangle with another voice;
  put a voice's notes on the staff where they read best (a bass-guitar fill above the
  bass staff goes under the right hand). Check that every attack (onset, pitch)
  survives; nothing else of the source's layout needs to.
- Ties need room: fan a chord's ties (upper half over, lower half under) where they
  stack, give Verovio a larger `tieMinLength`, and check tie length, arc height and
  the gap between neighbouring ties on the render; check two same-way stems of
  different voices for a minimum gap.

### 7.3 Directions can land where voice 1 has no note

On a merged staff, a dynamic, a rehearsal mark or a `mel.` belonging to the
lower voice can fall on a beat where voice 1 is in the middle of a held note.
If you only emit directions at voice-1 note starts, those vanish — silently, and
only in the bars where the parts diverge, which is exactly where the marks
matter. Attach them at the barline with an offset instead:

```xml
<direction placement="below">
  <direction-type><words font-style="italic">mel.</words></direction-type>
  <offset>8</offset>
</direction>
```

`<offset>` is in divisions and comes *after* `direction-type` (Step 4).

**Dynamics on a shared staff go on their part's side.** A dynamic only one part has goes above the staff for the
upper part and below for the lower, with no part name; one both share goes below the staff, under the lower part's
words, so only the upper part's own marks stand between the staves, and the space there closes to a fixed clearance.
Where one part's mark is followed by the same mark in the other part and that part sings nothing in between, print one
plain mark at the first entrance: a change during a rest cannot be heard. Not where a cresc., dim. or hairpin goes
with either mark. Above or below, words go nearest the notes and marks outside the words. (Ruled on review of a TBB
closed score, 17 Dec 2026; part names on marks a beat apart, "mf (Bar.) mf (B.)", read as clutter.)

### 7.4 Lyrics on a shared staff — decide by words, not by beats

This is the part that goes wrong. **Decide the number of lyric lines for a bar
by comparing the two voices' syllable *sequences*, not their note positions.**

- **Sequences equal, each syllable starting at the same moment → one lyric
  line.** Drop the lower voice's copies entirely.
  This is the common case: both parts sing the same words, one takes a two-note
  melisma where the other has a plain quarter. The merge cannot chord them, so
  the lower voice gets written out as voice 2 — and its duplicate syllable, the
  same word on the same beat, plus an extender for the melisma, lands on a
  second lyric line beneath an otherwise-empty one. That is the stray
  `ing______` under a bar whose text is already complete. But keep the
  extender: where only the lower voice holds the syllable over more notes, the
  one line carries the lower voice's copy, extender and all, instead of the
  upper's. For singers who do not read music, the slur alone did not
  tell the basses to hold "no" over two notes while the baritones sang it on
  one. A line-2 extender still open when the words move to line 1 must be
  ended (7.6).
- **Sequences differ → two lines,** line 1 the upper voice and line 2 the lower
  voice, *for every bar of the divergent passage*, including bars where one of
  them is silent. So do the same words entering at different moments
  (staggered entrances on one word, a beat or two apart): a shared copy lines
  up with one entrance and not the other, so each voice gets its own under its
  own note.

A per-bar collision test — "does a voice-2 syllable start on the same beat as a
voice-1 syllable?" — gets both cases wrong. It prints the duplicate in the first
case. In the second it flips between one and two lines from bar to bar, so a
single continuous phrase in one voice is split across two lyric lines: every
word is present, and the part cannot be read. On the reference score this hit
bars 20–26, 38–42, 48–49 and 54–58 in the tenors and eleven more in the low
voices, and it is what showed on the page as stray syllables.

Two details that follow published practice, checked against the engraved
original:

- **Do not copy a shared syllable onto both lines** where the parts are chorded
  together. The second line appears only over the bars where the parts diverge;
  a singer follows line 2 while it exists and line 1 where the notes are shared.
- **Through a passage where the two parts sing different words, the upper part's words go above the staff and the
  lower part's below**, each next to its own notes; a chord both sing there carries its syllable above, and the two
  rows hold through the whole passage (`carols/render.py` `passages()`). Number the rows by where they print, so the
  lower part's own words share the row of the words sung together below the staff. Where there is an original PDF,
  follow it (7.7). An earlier version of this bullet put both lines below the staff; that mashed two rows under one
  staff, each far from half its notes, and was followed in a new closed score until corrected in review.
- **Words another staff already gives are printed once.** A row whose syllables are exactly another staff's at the same
  moments (by words, not rhythm: a melisma one part adds shows by its slur) is left off, the lower row only with the
  upper, so no singer reads past another part's words; stretches start and end on whole words. The one shared row
  between the staves is centred in the white space there (7.7: "one line between the staves that both staves' parts
  read").

**A tie never changes voice, and a held word keeps its line.** Merging is decided
bar by bar, so a note held in voice 2 across a barline can land in a unison
that merges into voice 1. The tie then jumps voices, and voice 2 has no note
left for its syllable's extender to run under. Keep the tied note in voice 2 —
a unison with one stem up and one down — and the line draws. Do not delete the
`<extend/>` instead: an earlier version of this file said "the tie shows the
sustain", and that was a workaround passed off as practice. The engraved
original of the reference score prints both parts' lines into exactly such a
unison, the upper tie curving in from above and the lower from below.

**A word never changes row.** Rows are decided per bar, so a lower-part word can begin on row 2 (a bar where the
words differ) and end in a bar where the parts merge into chords and share a row. Verovio draws a hyphen within one
voice: the row-2 "run-" found no next syllable in voice 2 and dashed on to the end of the system, while "-ning" printed
on the shared row (a TBB, two places). Keep the finishing notes of such a word out of the chord, the lower part's in
voice 2 with its own syllable, and give that bar two rows. verify.py check 9 catches the broken chain; check the
render as well.

**Verify by reconstructing the read** (check 13). Walk each voice and collect
the syllable it would actually sing — line 2 where it has its own notehead,
line 1 where it shares one — and compare to that voice's source syllable list.
On the reference piece: 131 / 135 / 144 / 138 syllables, exact on all four.
Nothing else catches a split phrase, because every syllable is present in the
file and the XML validates.

### 7.5 Cross-check the revoicing against the original

Sample both scores on a 16th-note grid, per voice, and diff pitch and
pitch-class; do the same for lyric position. Everything the director did not ask
you to change must match, so the only differences left are the ones on the
instruction list — which you then read back to them. On the reference job this
caught an alto line extracted from the wrong half of a condensed staff, a bug
no bar-length, XSD or range check would ever see, because the wrong notes were
all perfectly plausible altos.

**Checking someone else's revoicing: what goes back to them.** When the revoicing is the director's and the job is to
check it, the notes and any shaded copy for the director carry only three kinds of item: what was changed (typos
fixed), what they must answer, and what could surprise them in performance. Never mark "this is fine as you wrote it"
(a note that is a chord tone rather than a literal source note, a walk that differs from the piano but sounds right):
a mark pulls the eye and reads as something to fix. Those findings go in the user's own report. Letter each item
(A, B, C ...) in score order so the director can answer by letter.
Before calling something in their engraving a typo, read it by the conventions a choral arranger writes with. A note
with no syllable where every part sings the same words is the "words written once" convention, not a missing word:
leave it blank. Words under one voice of a shared staff (a "Bom" under the stems-down notes only) belong to that voice
only. A single line on a shared staff that later splits into chords is everyone on that staff in unison, branching off.

### 7.6 Crossed parts on a shared staff

When the lower part goes above the upper, three things break on the page and
nothing in the data catches any of them.

- **Never chord crossed notes.** Two parts that agree in rhythm, ties, slurs
  and syllable will merge into one chord, and a chord cannot say whose note is
  whose: Baritone D3 under Bass E3 reads as the Baritone singing E3. Refuse the
  merge whenever the lower part's note is above the upper's (a unison is not a
  crossing) and write that stretch as two voices.
- **Stems keep identifying the part.** Voice 1 stays up and voice 2 down even
  while crossed. In a bar crossed throughout, voice 2's tie then defaults to
  curving under, straight through voice 1's noteheads; write it
  `<tied orientation="over">`. Sibelius honours the side. A probe showed it
  ignores `bezier-x`/`bezier-y`/`bezier-x2`/`bezier-y2` and `default-y` on a
  tie, so the height of the arc cannot be set from the file; any further lift
  is a hand touch-up in Sibelius (Tie Middle Y). Verovio picks the tie side by
  voice number rather than stem, so write the side explicitly on every tie of a
  shared staff.
- **A lyric line is not ended by a rest.** Both Sibelius and Verovio run an
  extender on to the next syllable-less note in the same voice, however far
  away. Splitting one crossed note off a chord gives voice 2 exactly such a
  note, and a line from seven bars earlier ran across three systems to reach
  it. So does 7.4 dropping the lower voice's copies where both sing the same
  words: its notes there are syllable-less, and an open line-2 extender ran on
  under them into the next divided bar, six bars away. Put a syllable-less
  voice-2 note that follows an already-finished voice-2 line into voice 3; that was the only encoding that worked in a
  Sibelius probe. Do not write `<lyric><extend type="stop"/></lyric>` for
  Sibelius: it reads it as a new, empty syllable and every held word whose line
  ended that way lost its line. A `print-object="no"` syllable was printed
  anyway. The empty stop is fine for Verovio, and only for Verovio.

### 7.7 Words where the original prints them, and fermatas once

When the closed score is built from an original PDF, read from each system of
the scan where each part's words sit, and keep to it. On the TTBB with piano the
octavo prints the tenors' held vowel under the tenor staff, the baritone
melody on a second line under that (above the bass staff), the basses' held
vowel under the bass staff, Tenor 1's divisi words above the tenor staff, and in
most bars one line between the staves that both staves' parts read. `collapsed_part(..., lyric_place=f)` takes `f(role, bar, offset)`
returning `'above'`, `'below'`, or None for "printed on the other staff's line",
and writes it two ways:

- **The file for Sibelius keeps every part's words on its own staff**, with the
  print's above or below as `placement`, and None falling back to below. A
  syllable printed only on the other staff would leave these notes with none,
  and Sibelius would run the line before it on under them (7.6). Lines stay
  numbered by voice (1 upper, 2 lower), so check 14 holds. Whether Sibelius
  honours `placement="above"` on import has not been checked yet.
- **The display copy for the videos is laid out as printed**
  (`hide_unprinted=True`): a syllable sung but printed on the other staff is kept
  as `print-object="no"` (the video reads it from the printed copy with the same
  text at that moment, on the line facing its staff), and `f` returns
  `(side, number)` so that each printed row is one lyric number. Numbered by
  voice, a row that takes one bar's words from the upper voice's chords and the
  next bar's from the lower voice's notes was drawn as two rows. A chord both
  parts sing, whose words the print gives on two rows (Tenor 1 above, Tenor 2
  between the staves), carries the syllable twice; the video gives each row its
  own light (the MEI verse's `@type` names its line in the SVG), so Tenor 2a's
  video lights only the row between the staves, where a singer would read it. Then run
  `end_lines_for_verovio` on it: renumbered lines would otherwise run on under
  notes whose words have moved to another row, and Verovio (not Sibelius) stops
  a line at an empty `<extend type="stop"/>`. A cue the print sets on the lyric
  line after a syllable (an alternative vowel in brackets) goes into the
  syllable's text, not a direction, which Verovio puts on a row of its own.

Verovio ignores a MusicXML lyric's `placement`; `score_video.py` sets
`@place="above"` on the MEI verses (a chord's verses sit under the `<chord>`,
not its notes). Verovio also spaces a row's syllables apart only within one
layer, so where a row takes words from two voices the next bar's first syllable
printed over the last; the script moves such a syllable right until
it clears its neighbour, and drops an extender squeezed to a stub, which read as
a full stop after the word.

**Once the parts split within a bar, they stay split for that bar, except at a
unison.** Where both parts sing the same rhythm and word on two different pitches
after they have split, the print gives each part its own stem, the upper part's up
and the lower's down (the TTBB with piano at bars 13, 42 and 64). Merged into one
chord on one stem, the note read as one part's whichever way the stem went: down,
it looked like Tenor 2's alone, and a first fix that forced it up made it look like
Tenor 1's alone. `merge_staff` keeps such moments out of the chord; a unison still
merges into one note, stemmed by position, as the print's "unis." notes are.

**A fermata once per staff and beat.** Collapsed onto one staff, both voices'
fermatas stack one over the other, and a piano beat of two eighths got one over
each. Voice 2 gets a fermata only where no voice-1 event is sounding; the piano
gets one per beat. In a part's video a fermata is black where it sits on that
part's note or rest, or where that part holds its own fermata on the same staff
to the same moment (the basses' bar rest at bar 51, under the baritones' held
note), and grey otherwise.

**Unrolling D.S., Coda and repeats** into a score in the order sung: take the play order from the file's `<sound>`
marks and barlines, compare it with the order read off the pages, and test it on a recording (duration, and each
repeated passage's audio against its first playing). A slur or line open at a jump ends on the jump target's note only
where that note is the same tie continuation the written next bar's slur ended on. Bars numbered in the order sung
carry the printed number and pass where they differ ("83 (67, 2nd time)"), at system starts.

## Step 8 — Laying out a part for print

### 8.1 Verovio and cairosvg, the parts that surprise you

- **`unit` is the staff-size knob**, not `scale`. With page dimensions given in
  1/10 mm, `unit = staff_height_mm / 4 * 10 / 2`. `scale` only zooms the output
  and changes nothing about how much music fits on a page.
- **Verovio prints only the accidentals the file writes.** It takes the pitch
  from `<alter>` and what to print from `<accidental>`, and works out nothing
  itself. Sibelius does work them out, so a file that leaves them to the reader
  imports right there and renders wrong in Verovio: a closed-score video showed
  B-flat for every chromatic B-natural, the file having no `<accidental>` at
  all. `score_video.py` writes the missing ones: per staff, both voices
  together, against the key and the bar so far, none on a note tied over the
  barline. A collapse can need one the open score did not, since two voices on
  one staff share the bar's accidentals (one natural in the ballad TTBB).
- Page size and margins are in 1/10 mm. **`cairosvg.svg2pdf(..., dpi=254)`** maps
  those units to a real page; without it a US-Letter score comes out 22 × 29 in.
- `breaks: "encoded"` honours `<print new-system="yes"/>` and
  `<print new-page="yes"/>`. `breaks: "line"` honours system breaks and
  paginates automatically — useful for a pilot, wrong for a final layout.
- `justifyVertically` spreads systems from the top margin to the bottom margin.
  With three or more systems that reads as even spacing. With two it opens one
  chasm in the middle; leave it off.
- cairosvg PNGs have a **transparent** background. Composite onto white before
  converting to greyscale, or every ink measurement comes back NaN.
- Verovio's SVG inner coordinates are 10× the viewBox units (viewBox in 1/10 mm,
  drawing in 1/100 mm), which matters when you measure anything out of the SVG.

- **Verovio prints no bar number at a bar that carries a rehearsal mark, and lays numbers out without avoiding
  dynamics.** A label that must show (a pass label on an unrolled score) is drawn on the SVG, at system starts, just
  above whatever ink is under it. Verovio ignores MusicXML 4.0's `<measure text>` and prints the `number` string: keep
  `number` unique for the tools and put the printed label in `text`.
- **Words above a staff stand too high**: Verovio reserves a dynamic's first slot under them and then lifts the
  dynamic over the words, so the words sat up to 12 mm over their notes. Move each such row down to its notes and stack
  the staff's marks above it on the SVG, measured from the glyph outlines (`polyline` hairpins and `polygon` beams
  included). Where that leaves too little room under the staff above, lower only that system's staff: `spacingStaff`
  does nothing under vertical justification, and MEI `staffDef@spacing` applies to every system.
- A trailing space in a direction's words is lost on import (tempo words before a metronome mark, words joined to a
  dynamic), whatever space is written; put a no-break space back on the page.
- **Moving a staff on the SVG** moves its notes, words and marks, the lower ends of barlines and the system line, and
  the bracket: a bar (`rect`) and a hook glyph (`use`) at each end, which moving path points alone leaves hanging.
  Check every bracket ends at its last staff, and every page's music clears the footer.

### 8.2 How many bars fit on a line — do the arithmetic, don't guess

Density is usable width ÷ staff height, and it transfers between page sizes.
A published octavo at a 6.35 mm staff on a 6¾ × 10½ in page has ~137 mm of
usable width and prints about **2 bars to a system** — call it ~10.8
staff-heights per bar. US Letter with 14 / 11 mm side margins gives ~191 mm,
1.4× as wide, so the same density is ~2.8 bars. **Three bars per system is the
ceiling**, at a 6–7 mm staff. Four runs the words together, and Verovio will not
always warn: its "justification is highly compressed" warning fires on note
spacing, not on lyric width, so a system can be flagged clean and still print
`weknow`.

Vertically, a four-staff system (two voice staves plus piano) with lyrics and
chord symbols is about 78 mm at a 7 mm staff. **Three fit a Letter page and fill
it. Two fit and leave the bottom third blank**, and no staff size fixes that:
filling the page with two systems needs ~11 mm staves, at which only 1–2 bars
fit per line and the piece grows from 12 pages to 17. Say this to the user
rather than stretching the spacing — they are usually asking because of paper.

Where you must shorten a system, shorten the *texted* ones. Four-bar systems are
fine through passages where the voices are resting or holding.

### 8.3 Measure the crowding

`lyric_collisions.py` renders the laid-out file, pulls every syllable's x, y and
font size out of the SVG, groups them by baseline and reports every pair whose
gap is smaller than the estimated width of the first. That turns "does this look
cramped" into a number you can iterate on, which is the only practical way to
choose system breaks across a whole score. The width estimate is approximate:
treat a gap a little under the estimate as tight-but-legible and a gap well
under it as a collision, and use the tool comparatively between candidate
layouts rather than as an absolute.

### 8.4 Missing-glyph rectangles in the PDF

Verovio draws notated accidentals as **paths**, but **chord-symbol** accidentals
as `<text font-family="Leipzig">` at private-use code points (sharp = U+EA66).
cairosvg does not implement `@font-face`, so with no Leipzig installed on the
system, every chord-symbol sharp and flat renders as a tofu box while the music
itself looks perfect — `A/C□`, `D/F□`. `smuflTextFont` does not change this.
Install the font; Verovio ships it base64'd inside its own CSS:

```python
import re, base64
from fontTools.ttLib import TTFont          # pip install fonttools brotli
css = open('.../verovio/data/Leipzig.css').read()
open('Leipzig.woff2','wb').write(base64.b64decode(
    re.search(r'base64,([A-Za-z0-9+/=]+)', css).group(1)))
f = TTFont('Leipzig.woff2'); f.flavor = None; f.save('Leipzig.ttf')
```

then `mkdir -p ~/.fonts && cp Leipzig.ttf ~/.fonts/ && fc-cache -f`. The same
trick works for Bravura, Leland, Gootville and Petaluma, which ship the same way.
On a Mac that is not enough: Homebrew's cairo finds fonts through CoreText, not
fontconfig, and the boxes stay. `chorale.printing.register_with_coretext` registers
the file for the rendering process only (`score_video.py` installs it into
`~/Library/Fonts` instead). An emoji in a text direction prints as a box on any
system, since cairo cannot put a colour font into a PDF; `chorale.printing.draw_emoji`
replaces one that opens a text with a picture of it.
Check for the problem by scanning the SVG for characters above U+007F: anything
in the private-use range is a font you need installed.

### 8.5 What travels to Sibelius

Layout goes in `<defaults>` — `<scaling>` (millimetres per 40 tenths),
`<page-layout>`, `<system-layout>`, `<staff-layout>` — plus `<print
new-system>` / `<print new-page>` on measures. Sibelius honours the breaks and
then runs its own vertical justification (Engraving Rules → Staves → "Justify
staves when page is at least N% full").

Set `<system-distance>` generously. 110 tenths at a 6 mm staff is ~17 mm between
systems, which is not enough clearance for lyrics under one system and chord
symbols over the next, and Sibelius will overlap them — the same layout that
renders cleanly in Verovio. 150 tenths with `<staff-distance>` 85 behaved.

Bracket the vocal staves with `<group-barline>no</group-barline>`. A joined
barline runs down through the lyrics between the staves; engraved choral
octavos break it at every vocal staff. The piano's two staves still join.

### 8.6 Credits: who wrote the piece, and why nobody sees it

Getting a name onto the page took four rounds, because the two readers want
opposite encodings and neither complains.

**Position every credit.** MusicXML page coordinates are in tenths and the
schema's own documentation says the `default-x` and `default-y` attributes
"adjust the origin relative to the bottom left-hand corner of the page". A
`<credit>` without them therefore sits at (0, 0) — the corner of the paper,
flush to the edge, no margin — and several unpositioned credits pile up there,
so all but one look dropped. Verovio skips them; Sibelius draws the pile.

**Put every line that belongs in one corner into ONE `<credit>`, as successive
`<credit-words>`.** The spec says "a series of credit-words and credit-symbol
elements within a single credit element follow one another in sequence
visually"; only the first carries the position, and the line break is a literal
newline at the end of each. This is what MuseScore writes. Sibelius keeps one
credit per zone of the page — given six separate `<credit>` elements aimed at
the same corner it drew the last and silently dropped five — but renders every
`<credit-words>` of a single credit as its own line. Verovio is the mirror
image: it draws every separate credit and only the *first* line of a block. So
encode the block, and expand it into separate credits on the way into Verovio
and nowhere else.

**`credit-type` is not decoration.** Sibelius routes a typed credit into its
Score Info fields instead of onto the page. Leave the type off any line you
want to see; the names still reach Score Info through
`<identification><creator>`, which is where that metadata belongs.

**The copyright notice is its own problem.** Sibelius turns `<rights>` into a
copyright line pinned to the *bottom margin* — which is also where it
justifies the staves down to after import, so the notice and the last system
land on each other. Widening the bottom margin moves both together and cannot
separate them. Drop `<rights>`, place the notice as a positioned credit inside
the margin band a few millimetres off the paper edge, and justification can no
longer reach it; leaving `<rights>` in as well gets two notices. Verovio needs
that line painted onto the rendered page separately — it converts credits into
the page *head* only and drops a bottom-positioned one under all three
`footer` settings.

**Page numbers: every print has them.** They are indispensable:
a director stops a rehearsal with "top of page 4". Verovio draws none in this
setup, so `Print.render` paints them into each page's SVG, on by default, as
octavos print them: none on the title page, then the top outside corner (odd
pages at the right margin, even at the left), baseline 7.5 mm below the paper
edge. Turn them off (`page_numbers=False`) only for a page nobody sings from.
Check the first system's ink clears the number (on a TTBB octavo at 11 mm top
margin the ink starts 10–11 mm down, the bar number on even pages included).
Not at the bottom: the lowest system can run to within 9 mm of the edge, and
page 1's copyright line is there.

**When a reader silently omits something, probe rather than tune.** Three
rounds of adjusting attributes taught nothing. One throwaway file carrying six
differently-encoded credits, each labelled with the encoding that produced it,
answered every question in a single import. Build the probe the moment you are
guessing twice about the same thing.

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

### 9.7 Credits a sound library's licence requires (`credits.md`)

`credits.md` holds the exact credit lines, each under a short name ("the Salamander credit"). Copy the line from there;
never retype or reword it. A library author's name printed because the licence requires it is the one exception to the
no-names rule above.

- **Ask which piano played** when a set's piano came from Sibelius or another sampler and nothing on record says. Add
  the credit only when that library is in the audio: a publisher's recording, Pianoteq or Sibelius's own sounds don't
  get it.
- **MP4:** a footer in small plain text, legible at phone size, clear of the music and words, on the title or end card
  for a few seconds or throughout. `score_video.py ... --credit salamander` does it: the line from `credits.md` at the
  foot of every frame, score and lyric videos, in a strip kept free for it. Look at a rendered frame to check it.
- **MP3/M4A:** the comment tag: `python3 credit.py salamander --tag FILES` writes it and reads it back, `--check` only reads.
- **Wherever it is posted:** the same line in the description.

How to install that piano and set it up in Sibelius: `piano-sound.md`.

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

- **Closed score, the one the singers hold.** Non-auditioned singers struggle to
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
  own: pin every pass (below, "Every pass of a repeat is timed on its own"). The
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

**Time a word to its consonant, not to where the vowel reaches pitch (rule since 17 Dec 2026).** A singer
places a word where its consonant starts. Where a word starts with a stop ("p", "t", "k") or follows one ("…tch
of"), the voice cuts off for the closure 0.1-0.2 s before the vowel's pitch arrives (plus any break or glottal
stop). Lights timed to the pitch arrival in a TTBB slowing looked late; lights 0.12-0.2 s early looked
closer. What was right: the first 10 ms where each part's Predominant level falls 5 dB under the 50 ms before it
(the closure), median over the parts, less 30 ms. A pitch-arrival check will then read those words 0.2-0.3 s
EARLY; that is expected, so say so in the notes rather than move the lights.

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

**Where a hard consonant leads, the lights look late.** In a stretch of staccato shouts (a
one-word refrain on accented quarters at half = 138) the voices' attacks landed 42 ms before
their lights, while everywhere else the voices came 0-30 ms and the piano 15-25 ms after. That
stretch was audibly off, and it was the only one where the sound led the
picture: sound early is noticed sooner than sound late. An anchor 35 ms earlier over those bars
(and one after them to restore the offset) put the lights just before the attacks. Measure it
per section, as the median of each note's nearest audio onset within ±100 ms of its light (less
than half a beat), per stem, voices and piano apart.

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

**Name the closed score's staves after the parts on them.** The display file's
staves are matched to the open file's parts by name: "Tenors" matched none of "Tenor 1",
"Tenor 2a", "Tenor 2b", so nothing on that staff lit, and "Basses" matched only
"Bass". Giving the video's copy of the closed score the part names "Tenor 1 Tenor 2a
Tenor 2b" and "Baritone Bass" placed all 503 notes and rests from the open file, none by
voice. The staff labels on screen are the abbreviations, so nothing changes there.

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
All of it goes on record (next paragraph).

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
every copy as the rule near the top says: the mp4s arrive a few KB larger, so compare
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

### 10.5 Narrated memorization lessons (`memorize/`)

A lesson video is a script of segments (narration phrases voiced one by one, and sung excerpts of the
song played with its lyric video's lights, `readlights.py`), laid end to end by `lesson.Lesson`, which
also mixes (narration matched to the music by integrated LUFS), writes chapters and an `.srt`, and
renders only the distinct frames. The page never moves: no camera, no zoom.

- **Over the lyric sheet** (`draw.py`): words fade or vanish block by block, key words pulse while named.
- **As a story map** (`flow.py`): a flowchart instead of the sheet. Everything about the song is in a spec
  file in the song's `_build/` (labels, items, links); `flow.py` has no song content. Items have fixed
  places from the first frame (laid out with everything shown): links draw along their curves, nodes grow
  out of the point their link lands on, leaves fade in. The one movement is a node the script shows away
  from its place (two cards side by side before the card that goes between them) sliding home; no link is
  drawn to it until it is home. A line can be sung on its own (`sing='leaf:ID'`) with its words faded. Leaves
  hold the lyric sheet's rows word for word with the sheet's bold key words, emoji, part tags and lights;
  the parts' colour legend stays on screen. A later chorus is lit on the first chorus's leaves through an
  alias, aligned **word by word**: one chorus sang "believe" on one syllable where another had "be-lieve".
  The alias answers *where* a sung syllable is drawn, never *who* sings it: the highlight's colours are the
  parts singing the later chorus's syllable (a line only baritones and basses sang the first time was sung by
  everyone the second time, and showed two colours). A line sung on its own runs to the end of its own last
  syllable and stops before the first other syllable that starts after that, or its tail plays the next
  line's opening words before the lesson has put them up; other parts' words sung over the line stay, lit
  where they sit.
- **Roman numerals over the words** need the chords analysed from the score (voices and accompaniment):
  count a pitch sung by several parts at once once (unison voices otherwise drown the chords), take the bass
  from the downbeat, and list every chord whose fit has a near rival of the other major/minor colour, then
  judge those from the score (a suspension over a pedal fitted as a minor iii7). A verse in the relative minor
  is analysed in that minor, or its numerals read wrong. A chroma check against the recording only catches
  gross errors: chords with the same notes (Gm7, B♭6) tie, and sung melody notes pull every span.
- **Section kinds live in the lyric sheet plan** (`"kind"` on each section), which the lyric videos also
  shade by; `draw.Sheet(plan)` reads them there. An older lesson's song file may still pass a dict (section
  key -> kind, a repeated heading keyed "Chorus 2", "Chorus 3"), which wins.
- **Plates before the audio** (`python3 -m memorize.plates PLAN.json`, into the song's `_build/plates/`): the
  lyric video's page unlit and with nominal lights (the lyrics file's tempo marks, all parts and one part's
  view), and the lesson's states over the sheet: the whole sheet; each section spotlit, the rest darkened;
  key words only (a key word's syllable copied plain into another row is not shown: only words set bold);
  pictures only (a placeholder chapter strip, equal shares). The header (title, centred label) is fitted once
  per song to every label its frames show, so nothing changes size between frames or chapters. Each build checks that every row
  of the plan is drawn, every section has a kind and shade, no section box overlaps another or leaves the
  screen, no word leaves the screen or its section's box, and that the lyric plate is the lesson's full sheet
  apart from the strip and scale (compared after scaling and a 2 px blur). On the first lesson's song the
  plates matched the delivered lesson's frames above the strip to a mean grey difference of 0.07–0.15.
- **Lights read from a lyric video** (`readlights.py`) are measured against each band's own unlit colour,
  the lightest it is in any frame: on a page shaded by kind, "differs from white" read every chorus as lit.
  On an older white-page video it gives the same lights as before, frame for frame.
- **Checks** (beside the first lesson's: excerpt places by cross-correlation, a frame at each light change,
  LUFS): every sung syllable has a place on the map; every taught row is in exactly one leaf; no box overlaps
  another; **no connector passes through a box it doesn't join** (an arc to a far column cut the corner of a
  taller leaf in between); every item is revealed before the first whole-song pass.
- **Check highlights against the source, not against the code that draws them.** For every light frame of
  every sing, rebuild what should be lit from the lights file and the score's parts (place through the alias,
  colours from the sung syllable) and compare it with the view, place and colours both; every lit word is on
  a leaf fully on screen (the one exception: the lead-in before a line, where the end of the line before may
  sound on a leaf not yet put up, which isn't drawn at all). Every narration pulse is a word the phrase says,
  on the map, on a leaf shown while it pulses (a phrase naming "somehow you will" pulsed "believe").
  A check that only asks "is the lit word somewhere on the map" passes all of these.

## Step 11 — Note-learning lesson plans

A different job from tracks and revoicing. A section leader teaches notes and
rhythms online (Jamulus for the singers, muted listeners on Zoom), playing each
part from existing tracks in Logic: "Tenors, listen once, then sing it twice." The
plan says, for every lettered section, who is played first, how many times, what
is a repeat and what is nearly one, and where to cue Logic. By hand that means working it
out by eye and scribbling circled labels on the PDF in forScore; this does both.

```
python3 -m lesson "Song.musicxml" --pdf "Song - Full score.pdf" --pages 1-13 --out .
python3 -m lesson "Song.musicxml" --pdf "Song - Full score.pdf" --rhythm slow
```

It writes `<title> - lesson plan.pdf` (a checklist to print: US Letter, landscape,
two columns) and, with `--pdf`, `<pdf name> (lesson marks).pdf`: the score with
the steps stamped on it. The MusicXML is what the plan is worked out from, one voice per staff (any piano
ignored): SATB, or any other sung parts, taken from the score's part names (Soprano, Alto 1,
Alto 2, Tenor, Bass). A numbered part keeps its name in the checklist ("Alto 1+Alto 2 in
unison"), since A1 is already a step label; a second part of the same voice is drawn in
reddish purple. The PDF must be the vector
engraving it was read from, since the marks are placed from that PDF's own staff
and bar positions (`dorico_reader.py`, 2.7); `--pages` picks the full-score pages
when parts follow. The director prepares the whole piece and may be asked to stop
anywhere, so the plan always covers every letter.

### 11.1 The rules, as the director teaches

- **The unit is the lettered section.** An intro whose only singing is the pickup
  into A is "piano only".
- **The same notes as an earlier letter** (at any transposition, words free to
  differ): everyone sings it once, **all S**. The plan names the most recent
  identical letter ("= L"); a key change adds "give the starting pitches".
- **A letter runs from phrase to phrase, not barline to barline.** Notes at the end
  of a letter's last bar that start the next phrase are the pickup to the next
  letter (its cue starts there): from beat 3 on, with words, after a rest, or
  straight after a word that ends a phrase with punctuation ("long." then the next
  phrase's first word, no rest between). The letter's last bar is compared only up to where that
  pickup starts, and the earlier bar it is compared with is cut at the same beat.
  A note held over into a letter's first bar from the phrase before, up to a rest,
  belongs to the letter before. Otherwise a letter that repeats an earlier one
  exactly, except that the earlier one's basses pick up into the letter after it,
  reads as a near repeat with a "new notes, rhythm and words" bar to drill; and on
  an SAATB, L's last bar was drilled for every part because three of them began
  M's first word on its beat 3, straight after L's "long.". A bar that is only a beat's
  rest and then words running over the barline leads in too, from beat 2: in a swung
  SATB the chorus's three-note entry was cued without its lead-in, and its last bar
  was drilled as all new though every part had sung it.
- **A note held for another length before a rest is not drilled.** Where a bar
  has the same attacks, pitches and words as the earlier letter's and only a
  note's length before a rest differs, it is a **say** step at that bar,
  "m99: '<syllable>' is a crotchet, then a crotchet rest (m51: a minim)", for the
  director to announce. A note's length follows its ties ("a quaver tied to a
  minim, then a crotchet rest"), and each rest is measured, not inferred. Every
  sung bar is checked against its parallel bar in the earlier letter, also one
  that matches some other earlier bar. That holds at the letter's last note too:
  a brief announcement belongs there as well. In a letter that also
  has drilled bars, the announcements come first, each part's together (the
  second "And in bar 105 …"), not in bar order: the singers see only their own
  part, so the director turns to each part once. Without this, on
  an SAATB the basses had been given P+SS for one shortened note. A letter's last
  bar holding only the next letter's lead-in, where the parallel bar still had the
  part singing, is a say step as well: the held note stops at the barline, or one
  note less comes (`Planner.ended_early`).
- **Nearly the same:** at most a third of the sung bars differ (and under half).
  Only the parts that changed, only the bars that changed, from one bar earlier
  for a run-in; then everyone from the top of the letter. A "why" note says which
  bars differ from which bars of the earlier letter ("m62–63 differs from m30–31
  (in C)"), and for each part whether the
  notes, the rhythm or the words are new. Bars sung to other words on the same
  notes (punctuation aside; a vocalise spelt "a" or "aa" is one sound) are
  drilled with them, though they don't count towards how much of the letter
  is new: on an SAATB, F's two-syllable line (a word, then one slurred "oo") came back in L as a
  full line of new words, and the sopranos' block had started only
  where their notes changed, three bars later, with the altos left out. A part
  whose bars there differ only in their words gets P+S ("new words only"), never
  P+SS. A bar sung as some other earlier bar, words and all, is known and not
  drilled. The
  spoken line names each run of bars ("Only bar 67 and bar 72"). On the score
  the why tag is laid out after every badge: within the block's bars, short of
  the next badge on its row, in short form ("m101–105 vs m53–57 (F): S new
  notes…") or a row up where the long one doesn't fit.
- **Otherwise it is taught part by part:** **P** (play, they listen), then **SS**
  (play twice, they sing), or **S** once when the part is easy, or has the same
  rhythm and words as a part already taught. Parts in unison for most of the
  letter are taught together.
- **Who goes first rotates:** never the part that led the previous letter, the
  part that has led least otherwise. Nobody wants the same part first yet again.
- **Long or hard letters are taught in halves** (10+ bars and not easy, or 8+ bars
  and hard): the part whole once (P), then each half P+SS; a half the part has
  already sung elsewhere is sung once, S(known); a half the part rests through is
  left out (not "S(known)" for bars it never sings). A dashed line marks the split
  on the score.
- **Halves split the learning, not the bars.** The split is a bar line where most
  parts breathe that divides the effort evenly, with a pull towards the letter's
  four-bar phrases. Effort is each bar's difficulty, cut where the part has sung
  the bar before (earlier in the piece, or earlier in the letter) and cut less
  where only its rhythm is familiar. In an 11-bar letter of three bars of one
  motif, a cadence bar, two bars of a new and harder motif and five easy ones,
  the split goes after the cadence (4 + 7 bars), keeping the new motif with the
  easy tail rather than cutting at the middle bar.
- **A part that sings over the split has its own.** Its second half starts at the
  nearest new phrase of its own (after a beat's rest or more), scored by how long
  the breath before it is, whether it comes back in with another part's rhythm
  there, and how close it is. A countermelody that runs on over the others' split
  finishes its phrase; a pickup into the split bar starts the second half. The
  checklist gives that part's halves and cue ("altos: m78–83 and m84–88, in on
  beat 4 of m83"), and the dashed line runs through that part's staff alone, just
  before its pickup note.
- **Rhythm.** Bars a part finds tricky (attacks on 16ths, off-beat notes held over
  the beat, ties across it, dotted figures) are found by score. Two ways to treat
  them, chosen per piece with `--rhythm`:
  - `drill`: slow spoken rhythm work, **Rh m24**. Where several parts share the
    rhythm in those bars (flagged or not), it is one step for all of them, first
    in the letter, and it leaves their own turns.
  - `slow`: for a song the choir already has in its ears. No drills: a part with
    its own tricky bit gets **P↓+S↓+S** (listen and sing down tempo, then at
    tempo); shared tricky bars make the closing everyone step **S↓+S**.
- **Compound meter is counted in its own beats.** 6/8, 9/8 and 12/8 have
  dotted-quarter beats, counted `1 & a 2 & a` (16ths `ta` between, only in a
  beat with a note on one). 8ths on `&` and `a` are ordinary there, not
  off-beats; an 8th held over the next dotted-quarter beat, a tie across it, 16ths
  and dotted 8ths still count as tricky. The dashed beat lines fall on the dotted
  quarters, a lead-in starts in the bar's second half, and cues read "in on beat
  2a" (the a of 2). Counted in quarters, a 6/8 piece read `1 e & a 2 & 3`, put a
  beat line mid-beat, and flagged most bars. Simple meters are untouched.
- Difficulty is measured, not heard (`--easy`, `--hard`, `--rhythm-threshold`).
  Expect the director to overrule some of it; the plan is a draft for their pen.

### 11.2 What the plan prints, and why

- **One label per step, with the plays in shorthand** after it: `A1 Tenor P+SS`,
  not a box per play. `P`, `S`, `SS`, `Rh m24`, `↓`, `m26–29 P+SS`.
- **"Say" lines only where they earn their place:** a repeat ("Letter J is the same
  as letter F, so let's sing it together just once"), a near repeat, taking a
  letter in halves, parts in unison, and the closing "now everyone together". The
  arrangers this was built for write homorhythm as a matter of course: never
  remark on parts sharing rhythm and words, in a letter's opener or before a part.
  A letter taught in full gets no remarks about resembling earlier material.
- **Texture notes name each group once:** "S+Alto 1+Alto 2+T same rhythm and words; Alto 1+Alto 2 in unison",
  not every pair (ten pairs with five parts). Parts in unison count as sharing rhythm and
  words too, and a group inside a stronger one is not repeated.
- **Printable, and dense:** landscape, two columns, 7.5–8.5 pt. A part's step stays
  in one piece but a letter may break across columns; keeping whole letters
  together left half-empty columns.
- **Logic cues.** `/72` is what to type (Logic's Go to Position). Logic counts every
  bar in the project's first time signature, so a 2/4 bar or a meter change moves
  its bar numbers off the printed ones; `analyze.logic_positions` works out where
  each printed bar falls ("/32 3" for printed m34) and the checklist prints both.
  A phrase with a pickup is cued at the pickup bar's downbeat, "in on beat 4½",
  so the singers hear a lead-in. There is a blank for a track that does not start
  on bar 1.
- **The marks go on the PDF, not the MusicXML.** MusicXML can carry circled,
  coloured words as directions, but where and how they appear is up to the reader,
  and forScore reads only PDF. The engraving's own geometry places each mark:
  - A step's badge: a translucent circle in the part's colour (Okabe–Ito:
    soprano vermilion, alto gold, tenor green, bass blue; everyone purple) above
    that part's staff where its phrase starts (on a pickup note in the bar before
    the letter, lifted over a dynamic there, or left of it with the caption on
    the left where the words above leave no room; after a note held over into
    the letter; otherwise the letter's bar; a badge on a note, a say step's
    too, goes over a beam or stem there, or just after it where the words above
    leave no room; where just after it would cross the barline or sit on a
    dynamic, just before the note's head or accidental, caption left, or else past
    the barline and the dynamic), below the words of the staff
    above, stepped right of a dynamic under it and clear of the boxed rehearsal
    letter, with the shorthand beside it. Several on one staff and bar share one
    caption; a caption keeps off a boxed letter on the top staff; with no room on the right it goes left; with no room on
    either side it runs on to the right past the dynamic in its way, and only
    then above (where it lands on the words of the staff above).
  - "Everyone" steps sit a row higher, by the letter; a spoken drill for everyone
    shares that row.
  - Bars flagged as rhythmically tricky get dashed red beat lines through the
    staves of the parts they are tricky for, like bar lines just before the first
    note of each beat (interpolated where no note starts on it), so the beats can be
    seen in a bar full of 16ths and off-beat entries. They are drawn in both rhythm
    modes: slowing a bar down does not make its beats easier to find.
  - Over the same staves, the count to speak, each syllable over the moment it
    names: `1 & 2 &`, or `1 e & a` where the part's run of flagged bars has
    16ths (decided per run, so one passage reads one way). A beat with no note on
    its `e` or `a` shows only `2 &`. The count sits just above the staff, higher
    where notes climb over it; a badge's caption moves back into the bar before so
    the count can run on, and a count syllable under a badge's circle is left out.
    **A rhythm shared by counted parts on adjacent staves is counted once**, over
    the top one of them; the beat lines still run through them all. A count
    syllable that would land on printed words (the staff above's, where the
    engraving leaves no row: 3.5 pt between a staff's words and the next staff on
    a Dorico 5.0 SATB with piano, where 58 of 198 syllables sat on words) is left
    out, and the run prints which (`count syllables left out`); an extender line
    may run behind one. Nothing was free below the staff either: stems and beams
    came within 3.5 pt of the part's own words.
  - **Every run prints a collision report**: each badge circle, caption, why tag
    and count syllable on printed words, an extender line, a dynamic, or (a
    circle) a barline (`Stamper.collisions`). Read it before looking at the pages.
    Songs marked before the report still list a few collisions (a
    count's `1` on a dynamic printed above the staff, the most common; a few badges
    on extender lines or dynamics where no side was clear).
  - A small `Rh` circle marks a part's own rhythm spot; a pale yellow "why" tag sits
    on the highest staff a near-repeat's micro-work touches.
  - **Unison is shaded amber:** a solid box over the parts on the very same notes,
    bar by bar, and a dashed box of the same shade over a part doubling it at the
    octave, as though extending the first. Boxes run from the first sung note to
    the last, one per system and per run of adjacent staves. Two parts only an
    octave apart get dashed boxes if it lasts two bars or more; single bars of
    that are everywhere and are left alone.

### 11.2a Instructor scripts from a director's notes

When a director's emailed notes become a script to read aloud, the voice is a master class run to the
minute: terse, complete imperative sentences, every moment planned. "Fill in" means the missing verbs and words that
make shorthand into speech ("seat belt, tray table" becomes "Fasten your seat belt and lock your tray table"), not chat. No
warm-up lines ("Get a pencil out", "Let's go through..."): assume pencils are in hand. Each point is: who, page and
measure, the fix stated as an action on beats, then scripted "Listen." / "Sing." with the player setting under each. One
point per page, with a score excerpt and the notes in question highlighted, so the reader never looks away to the player.
Every command is a physical action at a place, never a state of mind: not "Expect each tempo change" but "Above the last
beat of measure 47, draw two arrowheads pointing right" (one measure early, where the eyes are before the change), with the
mark drawn into the excerpt.

### 11.2b A review list late in the term: the tricky spots, stated exactly

Near a concert, a review pass covers only what is hard to read even for choristers who read music, not whole songs.
Rank it by a published standard, not a home-made score: ABRSM's sight-singing parameters (Singing for Musical Theatre
syllabus, "Sight-singing parameters" table, grades 1–8; once a feature is introduced it holds for higher grades). Grade
every bar of every part; list the stretches with features the table never allows (semiquaver syncopations, semiquaver
rests, triplets tied over a beat, tritone and major-7th leaps), ranked by how densely they are packed. Say which of your
readings fill the table's silences. Almost-repeats are listed only where the expected note isn't there (a phrase that
stops at the barline this time, nothing on beat 1); "this letter is a bit different" is of mild interest only. Leave out
block-chord letters, exact repeats, easy entries and endings. Say exactly what changes in each spot ("basses 69: 'town' stops at the barline; in 53
it was held a semibreve into 54"), never "it's a bit different". Choristers want the exact answer even where pop rhythms
fall between the notation's cracks; "sing what you like, it won't matter" upsets them. Label each spot with its words so
singers can find it without counting bars.

### 11.3 Not done yet

- A part that divides on its staff (Alto 1 and Alto 2 on one alto staff, for a few bars) is planned as one part: the plan
  doesn't teach the two lines apart.
- A say step's caption with no room beside its badge, that would run on past the next dynamic onto the next bar's badges
  (or sit above, on the words of the staff above), is just "say"; the checklist has the words. Before, it ran into the next
  letter's badges and captions on three staves at once (an SATB with piano, say steps for m70 against J's badges in m71).
- Unisons shorter than most of a letter are shaded on the score but not yet taught
  together in the plan (a letter whose first four bars are S+A+T in unison still
  teaches them one at a time).
- One voice per staff; the marks need a PDF `dorico_reader.py` can read.
- A caption keeps off printed words at its own height (the staff above's words, a boxed letter at a system's start),
  running on past them to the right when neither side is clear. Below the top staff it never crosses the system's
  bracket and opening barline; on the top staff the badge circles also step past a tempo word or boxed letter, and a
  split label steps past a bar number (the Dorico 6.2.40 SATB with piano, 2026-11-16; swept over six other songs' marks, where the
  same rules moved badges off bar numbers and boxed letters and captions off brackets).
- Between the words under one staff and the next staff there can be too little room for a badge (10 pt against 12.6):
  a lower staff's badge then steps right past the word it touches, or left of it, never further than about a word
  (an SATB with piano, m73, G1 on "oh"). An extender line counts as part of its word there, as long as a place
  clear of both is within reach in the badge's bar; otherwise the badge keeps clear of the words alone. A caption
  keeps off extender lines the same way: it runs on past one only when that lands it within about a word of where it
  would go ignoring lines (a caption had run to the far end of a "Doo" line). The badge lifted over a pickup's
  dynamic now counts words that reach into it (the tenor's "Aa" ended 0.5 pt below the bass's badge, which sat on
  it). A part's own "2nd half" label, 12 pt over its line, goes just under the
  words of the staff above when it would sit on them, stepping past a dynamic or bar number there (m58).
- A marked PDF the user has loaded into forScore is not remade when the marks code improves: their hand markings there
  are drawn over the old placements, and a moved badge could end up half under one. Ask which songs are not loaded yet
  and remake only those, keeping the old PDFs in `_build/`. Captions can still collide where systems are tight, and counts crowd in a narrow bar
  of 16ths. With five staves the gap between systems is small: an "everyone" badge, a
  "why" tag and a split label are kept below the words of the system above, and an
  "everyone" badge with no room there joins the letter's row (after the part badges, or
  before the boxed letter at the page edge). Look at every page.

## Step 12 — Memorization cards for a repetitive part

For a part that is mostly one rhythm on "doot doo", memorizing by the words doesn't help. What works, after
trying tonic/subdominant/dominant "route maps" (a path bouncing between functions; useful for seeing
the harmony, too much to read in time), is one landscape US Letter page in simplified notation, read in time while
singing. The first one (a TTBB bass part) was built by a script in that song's `_build/` folder (song-specific row
lists; not general code yet). The rules it ended with:

- **Plain bars: stemless heads, one per new pitch, packed.** A bar is only as wide as its heads: no hidden filler
  reserving the width of the notes left out. A bar that repeats the previous bar's pitch still gets its head, so
  every bar is visible. Each bar gets its barline and its own small number.
- **Everything else is written out in rhythm**, with its syllables: words, any other rhythm, held notes, an extra
  note. Include a bar whose rhythm is easy to get wrong on autopilot even if it is "plain-ish" (a dotted figure in
  an intro of long notes). Also write out the plain bar that sits in the same column as a written-out variant: the
  matching rests make the variant's extra note obvious.
- **Extra notes** (a "doo" added on beat 4) are orange with a soft halo. **Optional printed octaves** are cue-size
  heads under the sung note, as the print has them (see 1.2 on reading sizes).
- **Bar order, no cross-references.** "26–33: same as 10–17" was unreadable in time; draw every bar where it
  comes. The only exception kept was an immediate repeat ("1 more time").
- **Verse passes stacked in shared columns.** Lay each pass of the same blocks out together (one part per pass in
  a single Verovio layout, so measures share widths), then print each staff as its own line in bar order. Looking
  straight down shows the same musical job in every pass. A pass that skips a block leaves blank space there (no
  staff lines, no barlines), not empty measures. Never join different passes with a brace or barline.
- **Narrow gaps between four-bar phrases**, the same columns on every line; a phrase after a gap opens with its
  own barline. A bridge starts a new line.
- **Shade the motifs**: each recurring motif and the bridge its own pale colour, exactly over the staff's height
  (a box that runs past the outer lines has edges that read as extra staff lines). Match motifs by
  pitch name, so a bar with only the low octave still counts.
- **Align excerpts on one line by their staff lines**, not their boxes (labels above push a box down). The intro
  goes alongside the title block, not under it.
- Chord symbols above the staff, from the score's `<harmony>`, each directly over the head where its chord starts. A
  new chord gets its own head even on the same pitch, so no symbol floats over empty space. In Verovio the heads'
  `<duration>` must match their `<type>` (a packed head of duration 1 at 2 divisions is an eighth, not a 16th), or
  harmony timestamps land beside the heads; and a long symbol needs hidden spacer rests after its head, or Verovio
  pushes the next symbol right, off its head. They widen packed bars, so scale the shared layout to the page width
  after adding them.
- Where the part's note differs from the piano's left hand by more than an octave, a faint grey cue-size copy of
  the piano's note beside it, marked "Piano differs".
- Page number, as always, and a version line at the foot ("Version: Mon 9 Nov 2026, 3:18 PM", the time it was
  built), so singers can tell which printout is current.

Verovio details that bit: its SVG is `overflow="visible"`, so cropping one staff out of a shared layout needs
`overflow="hidden"` and the inner `definition-scale` sized to the whole system; self-closing `<g .../>` must be
skipped when matching group nesting; `size="cue"` on `<type>` draws cue heads.

## Scripts

What each needs: `check_pdf_type.py` and `find_performer_instructions.py` need only
`pdfplumber`; `musicxml_qc.py` and `cantai_mode.py` need only the standard
library; `lyric_collisions.py` needs `verovio` and `lxml`; `stem_vs_score.py`
and `stem_audit.py` need `numpy` and `ffmpeg`; `verify.py` needs `lxml`, plus `pdfplumber` with
`--pdf` and `verovio` and `cairosvg` with `--render`, and calls
`musicxml_qc.py`, `find_performer_instructions.py` and `lyric_collisions.py`, and imports `music_fonts.py` (which needs `pypdf` and
`fonttools` only for a font read by glyph name, such as AloisenNew); `rehearsal_mix.py` needs `numpy`, `ffmpeg` with
libmp3lame, and `slab` for the 3D track; `score_video.py` needs `verovio`,
`cairosvg`, `lxml`, `numpy`, `pillow`, `fonttools`, `brotli` and `ffmpeg` with
libx264, and imports `stem_vs_score.py`, `verify.py` and `lyric_sheet.py`; `lyric_sheet.py` needs `pycairo`, `pillow`, `numpy`, `lxml`, the Noto
Color Emoji font and one of Carlito, Lato or Liberation Sans, and imports `score_video.py`; `dance_sync.py` needs `numpy`, `librosa` and `ffmpeg` with
libx264.

## Appendix — Sibelius "Opus" font glyph codes

Empirically determined. **Other engravers use other fonts** (Finale = Maestro,
Dorico/modern = Bravura, MuseScore = Emmentaler/Leland) with entirely different
code points. Re-derive by cropping one instance of each unseen code and looking
at it — that takes about five minutes and is the fastest part of the job.

| Code | Font | Meaning |
|---|---|---|
| `0xf0cf` | Opus | filled notehead |
| `0xf0fa` | Opus | half notehead |
| `0xf077` | Opus | whole notehead |
| `0xf0aa` | OpusSpecial | augmentation dot |
| `0xf0e4` | Opus | eighth rest |
| `0xf0ce` | Opus | quarter rest |
| `0xf0c5` | Opus | 16th rest |
| `0xf0ee` | Opus | half rest |
| `0xf0b7` | Opus | whole / whole-measure rest |
| `0xf062` | Opus | flat |
| `0xf023` | Opus | sharp |
| `0xf06e` | Opus | natural |
| `0xf026` | Opus | treble clef |
| `0xf03f` | Opus | bass clef |
| `0xf0dc` | OpusSpecial | the "8" under a treble-8vb clef |
| `0xf032` / `0xf034` | Opus | time-signature digits 2 / 4 |
| `0xf06a` / `0xf04a` | Opus | eighth flag up / down |
| `0xf072` / `0xf052` | Opus | 16th flag up / down |
| `0xf055` | Opus | fermata |
| `0xf03e` | Opus | accent |
| `0xf02c` | Opus | breath mark |
| `"3"` | OpusText | triplet bracket number |

**Maestro** (Finale): accent `>` 0x3E; `0xF9` is accent and staccato stacked above the
note in one glyph and `0xDF` the same below, so read both marks from it (read as a
staccato alone, every accent on a TTBB's shouted one-word refrain was lost); a plain staccato
dot is `.` 0x2E, the augmentation dot's code, told apart by sitting over or under its
head rather than 1.6–2 SP to its right.

**Maestro, Petrucci, MaestroPercussion (Finale) and AloisenNew (Overture)** are
mapped in `music_fonts.py`, each entry drawn from the embedded font and checked
on a page crop. Maestro and Petrucci share the Opus byte layout (through Mac
Roman: `œ` black head, `˙` half, `w` whole, `∑` whole rest, `Ó` half rest, `Œ`
quarter rest, `‰` eighth rest, `≈` 16th rest, `j`/`J` eighth flags up/down,
`V` treble-8vb clef, `P`/`F`/`p`/`f` mp/mf/p/f, `%` segno, `ﬁ` (0xDE) coda,
`ã` (0x8B) percussion clef, `~` a wavy-line segment); its `∑` and `≈` can
arrive from a second, symbolic subset with their right text. MaestroPercussion
has its own heads (`x` X head, `X`/`Y` circled X, `f` circled black). AloisenNew
has a layout of its own (`t` black head, `|` half, `A` whole, `a`/`b`/`c`/`d`
whole/half/quarter/eighth rest, `!` `"` `#` sharp/flat/natural in the Mac Roman
subset) and its clefs in the symbolic one, so it is read by glyph name.
`python3 -c "import music_fonts; mf = music_fonts.Fonts('score.pdf'); print(mf.symbol(font, text))"`
answers for any char; `verify.py` reads Opus and Helsinki by code point as above
and everything else through it.

**Helsinki** (Sibelius's other house font) uses the same code points, but
pdfplumber hands them back through the Mac Roman table, so they arrive as
ordinary Unicode: filled notehead `U+0153 œ` (= 0xCF), half notehead `U+02D9`
(0xFA), whole `w`, X-notehead `U+00BF ¿` (0xC0), quarter rest `U+0152 Œ`
(0xCE), eighth rest `U+2030 ‰` (0xE4), half rest `U+00D3 Ó` (0xEE), whole rest
`U+2211 ∑` (0xB7), augmentation dot `U+2122 ™` in HelsinkiSpecial (0xAA),
flags `j`/`J`/`r`, fermata `U`, accent `>`, marcato `^`, staccato `.`, treble
clef `&`, bass clef `?`, the 8 under a treble-8vb clef `U+2039 ‹` in
HelsinkiSpecial (0xDC), dynamics and tuplet digits in HelsinkiTextStd. Glyph
*baselines* (`matrix[5]`), not char-box centres, sit exactly on the staff
position — the key-signature accidentals landed on their lines with zero
correction, so no baseline offset was needed for this font.

In this file slanted beams were 5-point filled curves, flat beams were rects
0.5 SP high, ties/slurs were the 2-operator stroked curve of a pair (the
4-operator filled twin is the same arc), stems were vertical lines of one
line-width and barlines of another, and lyric extension lines had their own
line-width — three widths, three object classes, no ambiguity.

Derived measurements, in staff spaces (SP = distance between adjacent staff lines):

| Quantity | Value |
|---|---|
| notehead width | 1.28 · SP |
| beam thickness | 0.5 · SP |
| OpusSpecial baseline offset vs Opus | 0.85 · SP lower |
| dot x-offset from notehead | 1.6 – 2.0 · SP |

**Verovio's own output**, when you render: notated accidentals are paths, but
chord-symbol accidentals are `<text font-family="Leipzig">` at private-use code
points — sharp `U+EA66`. See 8.4.

## Credits

Pieces are described, not named (see *No song titles in this repository*).

`dorico_reader.py`, 2.7, the Dorico changes to `verify.py` and the whole of Step 11
come from two Dorico SATB + piano pop arrangements used in
note-learning rehearsals, modelled on a section leader's hand-marked scores and
checklists.

The Cantai section, the extension-line-as-source rule, the shared-hyphen rule,
the Helsinki appendix, the clap-part encoding and checks 8–11 come from
the two-soloist TTBB (TTBB + two tenor soloists + piano, with a clapped
passage), a 2021 Sibelius/Helsinki export.

The OMR-as-donor rule, the bar-remap warning, the cue-placement rule (3.2), the
whole of Steps 7 and 8, checks 13–16, the vocable respelling and
`lyric_collisions.py` come from the scanned SATB octavo (SATB + piano), a hand scan, taken through OMR repair, a director's TTBB
revoicing, collapsing to two staves, and print layout.

The page-global stem-and-beam rule (2.2, 2.3), the stem-keyed chord grouping
(2.3, 3.1) and the notehead-grid check (check 12) come from the 12/8 TTBB (TTBB + piano, six staves per system), a
MuseScore/Leland vector PDF.

The credit rules (8.6) and the probe-instead-of-tune habit come from putting
an arranger's and an adapter's names on that same scanned SATB octavo. The
crossed-parts rules (7.6), the tie-stays-in-its-voice rule (7.4) and the
barline rule (8.5) come from proofreading its TTBB print layout in Sibelius.

Step 9 comes from exporting Cantai stems and mixing rehearsal tracks for
the solo-and-TTBB piece (TTBB + Solo + piano), handed over from another
session; its ffmpeg checks and mix command were re-run on synthetic stems
before being written here. The Balanced track, the above-full-scale peak
measurement, the −21 dB default and the entrance-pattern note come from mixing
the set for the 2008 Sibelius TTBB. The part-left
tracks came from the set for the scanned SATB octavo, and the predominant-left
tracks that replaced both kinds from a set made by a human singer; `stem_vs_score.py` was
tested on its stems. The stop-for-good dropouts come from exports of the
two-soloist TTBB and the solo-and-TTBB piece.

The panned and 3D Balanced tracks, `rehearsal_mix.py`, the anchored line-up in
`stem_vs_score.py` and the check-what-landed rule (9.4) come from mixing the
unaccompanied TTBB's set, where the front pair of the 3D layout went from 45°
to 22.5° to 10° by ear.

`verify.py`, the page-over-notes rules for extension lines (2.5) and the
Finale ledger-line note come from the unaccompanied TTBB (a TTBB closed score,
a Finale/Maestro vector PDF bought as a download), where the extension lines
were derived from the notes, check 10 was never run, and the
result was caught by eye.

The voice-explosion requirements (one part per voice, no chords, `<extend/>`
melismas, the `<note>` element order that Sibelius enforces, and the
XSD/music21/Verovio verification stack) come from a prior handoff by another
agent working on the solo-and-TTBB piece. The vector-extraction method,
the OMR failure catalogue and the two scripts come from repairing the 2008
Sibelius TTBB.