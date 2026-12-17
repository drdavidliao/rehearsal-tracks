# The carol slides against the repository's engraving rules

Every rule written in this repository that bears on how a drawn score looks, checked against the carol slides
(render.py, build.py, slides.html). The rules were gathered from SKILL.md (Steps 2-3, 5, 7-8, 10 and the scripts'
checks), chorale/ code and docs, the handoff notes, the other projects' DESIGN and README files, and the memory notes.
Rules for paper (page numbers, credits, footers), audio, cursors and lighting don't apply to a slide and aren't
listed. Status: **held** (already so), **fixed** (made so in this sweep), **open** (needs data read from the PDFs).

## Staves, voices, barlines

| Rule | Source | Status |
|---|---|---|
| Two parts share a staff as one voice, chords where everything printable agrees, else two voices stems up/down | SKILL 7.2, collapse.py | held (chorale.collapse.merge_staff) |
| Crossed parts never chorded; stems keep identifying the part | SKILL 7.6 | held (collapse) |
| A tie never changes voice; tie curves away from the stem, said explicitly | SKILL 7.4, musicxml.note_xml | held |
| Accidentals per staff, both voices together, none on a note tied over | SKILL 8.1, 10 | held (render.voice_notes state) |
| A staff empty for the whole line is hidden | SKILL 10 | held |
| Vocal staves' barlines don't join between staves; the system's left line does | SKILL 8.5, musicxml.py | fixed (build.barlines_by_staff) |
| A unison passage on one staff, marked with an instruction in italics above the staff | SKILL 3.0 ("ordinary italic text above a staff") | fixed: Tutti was bold, now italic |
| Ties in the notes' colour, over the staff lines | review | fixed (build.ties_on_top, slides.html) |

## Words

| Rule | Source | Status |
|---|---|---|
| A second line only where the parts sing different syllables | SKILL 7.4, collapse.lyric_split | held |
| Two lines for every bar of a divergent passage; never one line and two the next inside a phrase | SKILL 7.4 | fixed (render.passages) |
| The upper part's words above the staff wherever the parts sing different words; a shared chord's syllable where the upper part's goes | SKILL 7.7, musicxml.divided_part, printing.py | fixed (render.staff_bars marks, MEI @place via lyric_collisions.load_xml) |
| Words above the staff next to the notes, other marks lifted over them | printing.verses_above | fixed (render.words_under_chords) |
| Words the parts sing alike are one line however the page types them (an apostrophe straight in one part, curly in the other) | SKILL 7.4 (same syllables) | fixed (render.staff_bars compares as sung) |
| Melisma: extender on the syllable; a mid-word syllable held only by a tie keeps its hyphen; held over moving notes it gets a line | SKILL 2.5, events.py | fixed (carol.syllables) |
| An extender ends on its last held note, also where the next words aren't drawn | SKILL 7.6, 7.7, printing.py | fixed (render.ended_extenders) |
| An extender squeezed to a stub (under 0.6 space) is left out: it reads as a full stop | score_video.py (SKILL 10) | fixed (build.no_stub_extenders) |
| No lyric collisions | SKILL 8.3, DESIGN.md | measured: 0 pairs touching in 6,265 (real Times widths); the estimate of lyric_collisions.py flags 567 tight-but-legible pairs, none under 80% |
| Extender lines are taken from the printed page: a word end held only by a tie often has none; the page wins, unless most of the same word on the same figure prints one | SKILL 2.5, verify check 10, dorico_reader.matching_lines | fixed in the code (`seen_`, the majority rule, check_words reads the printed lines); the data: every song re-read |

## Chord symbols and numbers

| Rule | Source | Status |
|---|---|---|
| Chord symbols apart from each other | DESIGN.md | held (build spacing and shrinking) |
| Bar numbers above the barline, chord symbols a row above them | DESIGN.md | fixed: Verovio set both on one row; build.chords_over_bar_numbers lifts the chords where they meet |
| Chord-symbol accidentals as real glyphs | SKILL 8.4 | held (render.plain_accidentals) |

## Marks the page prints

| Rule | Source | Status |
|---|---|---|
| Everything printed is transcribed: tempo, dynamics, hairpins, rehearsal marks, staff text, fermatas, cue notes, cautionary accidentals | memory transcribe-everything, SKILL "A transcription is the whole page", Step 5 completeness | fixed in the code (`@mark`, note flags, slurs drawn); the data: every song re-read |
| A fermata once per staff and beat, on the note | SKILL 7.7 | fixed (with the marks) |
| Rehearsal figures and tempo once, on the top staff; dynamics below | musicxml.py | fixed (with the marks) |

## Found by the marks pass (every song re-read, 2026-12-15)

| Rule | Source | Status |
|---|---|---|
| A slur or tie across a system break is two arcs; an extender runs on at the next system's start | SKILL 2.5 | fixed (render.ended_extenders, build.extenders_over_breaks, build.ties_over_breaks) |
| A slur never changes voice; its ends pair within the voice | SKILL 7.2 | fixed: slurs numbered by voice, cross-voice ends from merges kept to their start's voice |
| Cautionary accidentals per note | SKILL 8.1, 10 | fixed: `{caut}` follows the pitch through merges |
| Dashed slurs as printed | review | fixed: `{dslur}` |
| Everything printed, drawn | memory transcribe-everything | done: 11 transcribers re-read all 32 songs; vector pages pass check_words (extender lines, staff text) and check_heads; scans proofread by eye |
| A part's words on one row through its phrase; a phrase both parts end alike keeps its two rows to its end | SKILL 7.4, 7.7 | fixed (render.staff_bars row1, line_xml numbering, passages' phrase end; found in review) |
| Rehearsal box just over what is under it, not over the whole line | review | fixed (build.tempo_on_top) |
