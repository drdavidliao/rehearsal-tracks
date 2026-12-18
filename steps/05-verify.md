Part of the method in `SKILL.md`: its rules for every job apply here too, and its index says which file holds each section number.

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
