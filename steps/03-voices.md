Part of the method in `SKILL.md`: its rules for every job apply here too, and its index says which file holds each section number.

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
piece with two tenor soloists (the two-soloist TTBB) the treble staff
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
