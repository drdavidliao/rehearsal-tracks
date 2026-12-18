Part of the method in `SKILL.md`: its rules for every job apply here too, and its index says which file holds each section number.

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
