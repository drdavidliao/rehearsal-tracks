Part of the method in `SKILL.md`: its rules for every job apply here too, and its index says which file holds each section number.

## Credits

Pieces are described, not named (see *No song titles in this repository* in `SKILL.md`).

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
