Part of the method in `SKILL.md`: its rules for every job apply here too, and its index says which file holds each section number.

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
