# engrave/: a scanned score engraved again as vectors, from its MusicXML

For a song whose score is a picture (a scan) and whose transcription is done. LilyPond draws; every page, system, staff, bar,
note column, stem, beam, dynamic, hairpin, word, box and articulation goes where the scan has it. The result is a NEW file
beside the original, never in its place.

Each song has a config, `_build/engrave/engrave.json` in its own folder (song titles and page texts stay out of this repo).
Paths in it are relative to the config. Run in this order, from the repo:

| step | script | makes |
| --- | --- | --- |
| 0 | `flat.py "player map.json" --pdf scan.pdf -o DIR [--staves 4,4,2] [--gamma G] [--down N]` | only for pages that are bowed, tilted or of unequal size: `flat.pdf`, `flat map.json` |
| 1 | `measure.py "player map.json" --pdf scan.pdf -o layout.json [--beat 1.5] [--refine] [--shift]` | pages, systems, staves, barlines in points. Run it before columns.py: it overwrites what columns.py adds. Check that the first system starts at its own left edge |
| 2 | `columns.py engrave.json` | the x of every note and rest, into `layout.json` |
| 3 | `stems.py engrave.json` | which way each stem goes on the print and where it ends: `stems.json`; two parts on one staff: `split.json` |
| 4 | `against_scan.py engrave.json` | notes and accidentals where print and file differ. Look at each on the scan; what the print settles goes into `print_has` (and is a fault to report in the MusicXML) |
| 5 | `settext.py engrave.json --slack 10` | place and size of the page texts (long tracked lines miss: give them `"fixed": true` and measured numbers) |
| 6 | `engrave.py engrave.json`, then `opening.py engrave.json` | a first drawing; then the room round clef, key and time from the scan |
| 7 | `fit.py engrave.json` | a move for every dynamic, word, box, name, bar number, articulation, syllable, pedal mark and hairpin: `fit.json`. Run it again after any change to the config's sizes or the style. Lists what it didn't find |
| 8 | `engrave.py engrave.json` | `ly/score.pdf`, `.ly`, `.log`, `-readback.tsv` |
| 9 | `beams.py engrave.json --write`, `engrave.py` again | beams where the print has them: `beam_at.json`, until none is off. It can take the other voice's beam for this one: then write the key into the config's `beam_at` |
| 10 | `overlay.py engrave.json ly/score.pdf OUT --pages 1-4 --sheet 2 --dpi 150`, `residue.py engrave.json ly/score.pdf OUT` | scan red, engraving blue, black where they agree; and the ink only one of them has. Look at every page side by side with the scan |
| 11 | `check.py engrave.json --self-test` | the read-back against the MusicXML, page texts and numbers, marks on top of one another; the self-test must find every planted fault |
| 12 | `front.py engrave.json` | only with `front`: the pages without staves, `ly/full.pdf` |
| 13 | `map.py engrave.json`, look at the differences, then `--swap` | the player map, dark and word-free copies and lit_check, made aside; then live |
| | `zoom.py`, `sizes.py`, `type_sizes.py` | a place side by side; how far off a kind of text's size is; word sizes by OCR |

`musicxml.py` reads the file, `merge.py` puts two parts or voices on one staff, `style.ily` is the look, `readback.ily` writes down
what was engraved.

## Config keys (defaults in engrave.py's `DEFAULT`; the comment beside each key's use says the form of its value)
Places are written `staff|bar|position`, `part|staff|voice|bar|position`, or with a voice index (0 = the staff's first voice);
positions are quarters from the barline, as fractions ("3/2").

- files: `musicxml layout pdf out`; `beat` (quarters in a beat), `page_offset`, `first_page_unnumbered`, `staves`, `show`
- sizes: `space lyric_size lyric_base lyric_bold words_size word_sizes{regex: size} word_text small_word small_words barnum_size name_size dyn_scale fermata small small_size small_dyn pedal_words pedal_scale tuplet_size box{h,size,pad,line,also}`
- spacing at a line's start and end: `clef_x clef_key key_step clef_time key_time bar_key bar_time key_end time_end`
- `texts`: `{page | from+side, x, y, align, size, text ('#' = page number; `<b>`, `<i>` inside) or markup, bold, italic, font, file+index, shear, stretch, track, fixed, far, mark}`; `lines` (pts, th, wavy, wave, high, head), `front`
- names: `names{system: {staff: name}} names_plain name_left name_gap`
- bar numbers: `barnum_every barnum_below barnum_dx barnum_dy barnum_font barnum_upright barnum_box_only box_low box_high`
- chord symbols: `chord{size, y, gap, stack, small, rise, acc, acc_rise, sharp, sharp_rise, paren, track}`
- words over the music: `skip_words below add move place italic_words bold_words words_placed`
- sung words: `lyrics straight_apostrophes extend_held no_extender hold_to extender_restart verse_italic verse_gap hyphen_period hyphen_line hyphen_length one_row one_row_at above_base`.
  `hold_to` stops a word's line sooner, or, with a staff as third entry, runs it on to the note of that staff
- two parts on one staff: in `staves`, `merge words_of words_once words_from words_above` (a fourth entry ends it inside the last bar);
  in the config, `split joined both_rest one_rest keep_words one_stem stem_side to_second swap shared_dots tuplet_hide`
- where the print settles something: `print_has{"part|staff|voice|bar|position|pitch": {step, alter, octave, acc, paren, tie, tie_side, gone, add}}`,
  `add_notes rest_gone rest_at arts art_side marcato_up beams beam_links beam_at slurs slur_from slur_side slur_shape tie_side tie_by_stem tuplet_side tuplet_bracket hshift barlines octaves pedal_change grace plain_clef`
- by hand: `fit_by_hand` {the fit's key, or `line|first bar|staff+verse` for a whole row of words: [dx, dy down, 0]}, `by_hand` (things check.py must not look for because `lines` draws them), `like`
- `map`: staff, layout, names, times, xml, `from` (the flat map), `move` (heads go to the drawn notes; times stay), `shift`

## Faults met, and what they looked like
- Marks matched to the same mark one staff away: the fit's cost for distance was too low (articulations).
- Hairpins landing a couple of points off after being fitted: the moved drawing changed LilyPond's own placing. The skyline
  now stays that of the unmoved hairpin.
- Chord stems short by the chord's height: LilyPond counts a stem from the head farthest from its end.
- Two voices a second apart: LilyPond swaps the sides the print uses; `hshift` both voices.
- "infinity or nan" warnings: a bracket round a group whose staves are all hidden on that line.
- A slur whose last note is tied on takes in the whole tie.

- A voice that is away for some bars "held" its last word over the gap, and LilyPond collapsed the staves of a page: only notes that
  follow without a gap hold a word.
- A tied note's later lights went to the other voice's notes of the same pitch: the next head is the one that starts where the last ended.
- "insane spring distance": two rows of words in the wrong order; `one_row_at` or `above_base`.
- Moves in `fit_by_hand` are from LilyPond's own place, which changes with the words round it: look again after such a change.

Not drawn by itself: glissandos and voltas (draw them with `lines`), logos and barcodes (left out on purpose).
