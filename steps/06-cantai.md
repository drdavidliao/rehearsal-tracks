Part of the method in `SKILL.md`: its rules for every job apply here too, and its index says which file holds each section number.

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
  whole bar at ♩=174 (a fast TTBB with piano: a piano chord-to-note tremolo, no dynamics in the score) it hammered far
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

**Contractions and "no chord".** Cantai sang "I'd" as "id" from a file with curly apostrophes. Write straight apostrophes
in the Cantai file and spell that word `eyed` there (whether the apostrophe was the cause is untested; listen for the other
contractions too). Write a printed N/C as plain text (`<words>`) in every MusicXML: as a `<harmony>` it needs a
dummy root, and Sibelius shows it as "CN".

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
