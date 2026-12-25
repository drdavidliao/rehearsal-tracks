---
name: "choral-pdf-to-singable-musicxml"
description: "Turn a choral PDF into MusicXML correct enough to sing or drive singing synthesis; covers revoicing, closed-score collapsing and print layout, plus an opt-in Cantai mode. Use for rehearsal tracks (part-predominant-left and balanced mp3s from Sibelius audio stems), follow-along or memorization videos and sheets (any score animated over audio, including a commercial recording), or MusicXML/MIDI from sheet music."
---

# Choral PDF → singable MusicXML

## Which files to open

This file holds the rules for every job. The steps themselves are in `steps/`, and this file alone is not enough to do
any of them. **Before starting a job, open every file its row names and read it in full.** A job that covers two rows
needs both rows' files. Filenames below without a folder are in `steps/`.

| Job | Open before starting |
|---|---|
| PDF or scan to MusicXML | Step 0 below decides which: `01-scan.md` or `02-vector-pdf.md` (and `02-dorico.md` for a Dorico export); then `03-voices.md` and `05-verify.md`; for a scan also 2.4-2.5 in `02-vector-pdf.md` (words, slurs, extender lines) |
| Cantai learning file | `06-cantai.md`, `05-verify.md` |
| Revoicing, closed scores, laying out for print | `07-revoicing.md`, `08-print-layout.md`, `05-verify.md` |
| Rehearsal mp3s from exported stems; separating a recording into stems | `09-stems-and-mix.md` |
| Rehearsal mp3s from a recording or a human singer's set | `09-recorded-tracks.md`, `09-stems-and-mix.md` |
| Follow-along score videos, lyric sheets and lyric videos; any score animated over audio | `10-score-video.md`, `10-video-timing.md`, `07-revoicing.md`, and 9.7 in `09-stems-and-mix.md` (the credit line some piano sounds need); with a human singer's set also `09-recorded-tracks.md` |
| Old videos moved onto new audio | `10-video-timing.md` (10.4), `09-recorded-tracks.md` (9.6) |
| Sync a choreography video to the tracks | `10-dance.md`, `09-recorded-tracks.md` (9.5 finds the beat) |
| Dance practice videos from step tables | `10-dance.md`, then `dance/README.md` |
| Phone footage of a rehearsal | `10-rehearsal-footage.md`, `09-recorded-tracks.md` (9.6, the two clocks), `roomsync/README.md` |
| Lesson plans, instructor scripts, review lists, memorization cards | `11-lessons.md` |
| Arranging: hearing drafts, picking notes from staves | `ciab/README.md`, `ciab/PICKING.md` |
| A piano part for an arrangement, or transcribing a recording's band to arrange from | `ciab/ACCOMPANIMENT.md`, `ciab/PICKING.md`, 9.0 in `09-stems-and-mix.md`, 9.5 in `09-recorded-tracks.md` |
| Narrated memorization lessons | `11-lessons.md` (10.5), `10-score-video.md` (10.1, the lyric sheet) |
| The rehearsal player app | `player/README.md`; for a scanned score also `player/SCAN_MAPS.md`; before timing a map, "Timings are saved" in `10-video-timing.md` |
| Anything new that draws music, words or chords | every file in the checklist at the end of this file |
| Anything that writes an MP4 | also the first paragraph of `10-score-video.md` (`mp4out.py`) |
| A tool in its own folder (`scanproof/`, `carols/`, `sightplay/`, `trainer/`, `needle/`, `production/`) | that folder's `README.md`, and its `DESIGN.md` if it has one |

**Where a new lesson goes:** into the step file for the job it came from, under the section it belongs to. It goes into
this file only if it applies to every job. Section numbers are referred to from code and documents, so never renumber
one; add a new section's number to the index at the end of this file.

## README

When the user types `README` — on its own, in any case — print `steps/readme-card.md`
back to them, whole, and stop. Do not start work, do not ask a clarifying question.
It is a reminder card for someone who does not handle these files every day,
and the whole value of it is that it comes back the same every time.

These are sentences to type to Claude, with the file attached; nobody runs
the scripts by hand. Print the commands as code blocks, so they read as
something to copy rather than as quotations.

Written up after repairing one badly-converted TTBB octavo end to end, then
extended by a second job that took a scanned SATB octavo through OMR repair,
a TTBB revoicing, and print layout. The numbers here and in `steps/` are measured,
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

**The scripts are files in this repository.** Run those; never rewrite one from its description here. *Scripts*
in README.md says what each needs: `check_pdf_type.py`, `find_performer_instructions.py`, `musicxml_qc.py`,
`cantai_mode.py`, `lyric_collisions.py`, `stem_vs_score.py`, `stem_audit.py`, `verify.py`, `music_fonts.py`,
`rehearsal_mix.py`, `score_video.py`, `lyric_sheet.py`, `dance_sync.py`, `mp4out.py`. Larger pieces: the `chorale` package
(Steps 7–8), `dorico_reader.py` (a Dorico PDF read into MusicXML, 2.7), the
`scanproof` package (proofreading a transcription against its scan, 1.2), the
`voiceshift` package (recorded tracks revoiced in audio, and the bar grid of a recording, 9.5), the `mixset` package (a human singer's finished practice set, and old videos retimed onto new audio, 9.6 and 10.4) and the `lesson` package (Step 11).

**Nothing is delivered until `verify.py` has run on it** (Step 5), and its table
goes into the handback as printed. The rules in this file and `steps/` are prose, and prose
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

**Replacing files already on the choir's site: delete, upload, check, one song at a
time.** Uploading under an unchanged name puts a second file of that name beside the
old one, which confuses singers, so the old ones go first: they are deleted by hand (I
open each old file's menu in turn and wait for its row to go; I never click Delete).
Remove a song's old files only when its upload is about to happen and someone can do
it: old files taken down ahead of an upload that could not follow once left five songs
about an hour with almost nothing visible. Then check each new file live by exact byte
count against the local file, and its section (voice part) against the old one's.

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
a generic word or two. When a lesson goes into these files, describe the piece by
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
player, a video, a trainer, a part) starts by gathering every engraving and layout rule written anywhere here: the
method's Steps 2.4-2.5, 3, 5, 7, 8 and 10 (the checklist at the end of this file) and its scripts' checks, each project's DESIGN and README, the chorale code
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
the Mac Roman mapping (see the appendix, in `steps/02-vector-pdf.md`). Add the font name to the script when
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

## Index: which file holds which section

"SKILL.md 7.4", in code or in a document, means section 7.4 of the method, wherever this table puts it.

| File in `steps/` | Sections |
|---|---|
| (this file) | 0 triage |
| `readme-card.md` | the card printed for `README` |
| `01-scan.md` | 1 scans; 1.1 OMR as a donor; 1.2 proofreading against the scan |
| `02-vector-pdf.md` | 2 the glyph stream; 2.1 geometry; 2.2 pitch; 2.3 rhythm; 2.4 lyrics; 2.5 slurs, ties, melisma lines; 2.6 tempo; Appendix: font glyph codes |
| `02-dorico.md` | 2.7 Dorico exports |
| `03-voices.md` | 3 one part per voice; 3.0 performer instructions; 3.1 splitting the staff; 3.2 cues; 4 MusicXML element order |
| `05-verify.md` | 5 verifying, checks 1-18 |
| `06-cantai.md` | 6 Cantai mode |
| `07-revoicing.md` | 7 revoicing; 7.1 text source; 7.2 merging two parts; 7.3 directions and dynamics; 7.4 lyrics on a shared staff; 7.5 cross-check; 7.6 crossed parts; 7.7 words as printed, fermatas, unrolling repeats |
| `08-print-layout.md` | 8 print layout; 8.1 Verovio and cairosvg; 8.2 bars per line; 8.3 crowding; 8.4 missing glyphs; 8.5 what travels to Sibelius; 8.6 credits and page numbers |
| `09-stems-and-mix.md` | 9 rehearsal tracks; 9.0 separation; 9.1 export; 9.2 stem checks; 9.3 Cantai export faults; 9.3b a wrong pitch; 9.4 mix; 9.7 licence credits |
| `09-recorded-tracks.md` | 9.5 revoicing a recording, bar grid; 9.6 a human singer's set |
| `10-score-video.md` | 10 score videos: drawing, rendering, checks on record; 10.1 lyric sheet; 10.2 any score over audio |
| `10-video-timing.md` | 10 (timing): timings saved as JSON, anchors, pins, holds, repeats' passes, drift, lead; 10.4 old videos on new audio |
| `10-dance.md` | 10.3 choreography video; 10.3d practice videos |
| `10-rehearsal-footage.md` | 10.3b timing a live room; 10.3c picture, framing, phone clock |
| `11-lessons.md` | 11 lesson plans; 11.1 rules; 11.2 what the plan prints; 11.2a instructor scripts; 11.2b review lists; 11.3 not done yet; 10.5 narrated lessons; 12 memorization cards |
| `history.md` | Credits: which job each rule came from |

## Checklist: every engraving and layout rule, by subject

For anything new that draws music, words or chords. Go down the list, open each section named, and put every rule that
applies in the design ("Bring every rule the repository already holds", above). "10" is the Step 10 text in
`10-score-video.md`; the index above gives the file for the rest.

| Subject | Where |
|---|---|
| Who sings: "unis.", "Basses only", "div." | 3.0, 3.1 |
| Cue-size notes; `mel.` and other marks that belong to one voice | 3.2 |
| Two parts on one staff: chord or two voices, stems, rests, ties' room, keyboard reductions | 7.2 |
| Crossed parts; which way a tie curves | 7.6 |
| Parts that split within a bar; unisons | 7.7; 10 ("A unison split by voice", "One rest where both voices rest") |
| One row of words or two, above or below the staff, words printed once | 7.4, 7.7 |
| Words broken by hyphens; a word that changes row | 2.4, 2.5, 7.4 |
| Extender lines: which syllables get one | 2.5 |
| Extender lines: where they end; stubs | 7.6, 7.7; 10 ("What the display does for you") |
| Words running into each other | 8.2, 8.3; check 15 in 5 |
| Slurs and ties: voices, system breaks | 2.5, 7.2, 7.4 |
| Dynamics, hairpins, directions on a shared staff | 7.3; heights in 8.1 |
| Fermatas: one per staff and beat; brackets | 7.7; 10 ("Stacked verses") |
| Accidentals | 8.1; in labels, 10.2 |
| Chord symbols and their accidentals | 8.4; 10 ("What the display does for you"); over simplified notes, 12 |
| Rests: placing, centring bar rests | 7.2; 10 ("Seven things that cost time") |
| Triplet brackets; scoops | 10 |
| Barlines and brackets across staves | 8.1, 8.5 |
| Empty staves hidden; a part's own staff always shown | 10 ("Closed score", "A part's own staff") |
| Staff size, bars per system, spacing, system breaks | 8.1, 8.2, 8.5 |
| Bar numbers, rehearsal marks, tempo marks | 8.1; 10 ("What the display does for you") |
| Repeats, D.S., codas: unrolling and bar labels | 7.7; 10 ("Repeats are unrolled") |
| Credits, copyright line, page numbers | 8.6 |
| Fonts: boxes for missing glyphs, letter spacing, emoji | 8.4; 10 ("Seven things that cost time") |
| Part colours, lights, shared notes, greying other parts | 10, 10.2 |
| Pages of words: columns, type size, key words | 10.1 |
| Marks, captions and shading stamped on a score | 10.2 (compare-these boxes), 11.2, 11.3 |
| Simplified notation on one page | 12 |
| The checks that catch these | 5 (checks 8, 10, 13, 14, 15, 18); 8.3 |

Rules also live outside these files: each project's DESIGN and README, `chorale/` (its README and the code),
`carols/_build/rules_audit.md` (the rules gathered once into one table, with how the carol slides met each), and the
`handoff-*.md` notes.
