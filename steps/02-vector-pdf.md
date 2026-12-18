Part of the method in `SKILL.md`: its rules for every job apply here too, and its index says which file holds each section number.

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
