Part of the method in `SKILL.md`: its rules for every job apply here too, and its index says which file holds each section number.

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
