# Lit scores in the player (rungs 1 to 3 built, 4 to 6 planned)

Notes light up on the score as the stems play, for whichever parts are being heard. Wanted for teaching a song to
someone with no paper, with the words off when they read the words and not the notes, and for a chorus whose entries cascade from part to
part. Many of those singers hold only their own part, not the full score.

## What is there already

- `player map.json` has each sung note's part, start, end and every notehead's page position, with a time for each head of a
  tie. `lights_probe.py` measures how many heads lie on ink.
- The overlay is redrawn 30 times a second while playing, and the player knows which voices are heard.
- The chyron server already gives the playhead to a page in OBS, 100 ms ahead.
- The maps do not have: rests, the piano's notes, stems and beams, or where the words are printed.

## Rungs

1. **Lights on the page shown.** A light on each sounding head, in its part's colour, for the voices heard: one, all, or any set
   under Other. A set is a filter on `part`, so it costs no more than one part. A head two parts share gets both colours.
   Parts with the same written beat light together (the map's starts follow each singer's attack, usually 10 to 50 ms apart);
   a cascade's entries are at different written beats and stay apart. A map that times a repeat's notes only once gets them lit each time. Rests don't light on this rung; the red line still passes them.
2. **The lit score in OBS.** A layer of the chyron page. Bars are cut from the score's print and set out again for the screen, a few
   to a line, so the staves are about 44 pixels high in a 720-pixel picture whatever the print's own lines are; how many bars make a
   line goes by which staves show. Only the staves of the parts heard, with the blank space between them taken up, the parts' names
   in their lights' colours, and one dimmer bar of what comes next, under the line or after it. At the end of a line that bar
   travels to where its own line starts, lit as it goes. The ink is lifted off the paper, onto a background that lets the camera through (62% solid), with the
   carol slides' shadow. It asks for the playhead 100 ms ahead, as the chyrons do (`lead=`), so lights and turns allow for OBS's delay.
   Where a line would turn in under six seconds and only one line fits, the page tries smaller staves (to 82%), narrower bars (to
   90%) and the coming bar underneath at down to about half size, and takes what makes the turns rarest for the least shrinking; a
   part heard alone keeps its full size unless it turns that fast too. The coming bar grows to the line's size as it travels.
   In dark mode a lit head keeps the print's light ink, on its part's colour deepened to one darkness, inside a bright rim (a dark
   head on a bright light looked inverted); in light mode the head is dark on a bright light.
   Words that hang over a barline, boxed letters and bar numbers go with their own bar; running titles and page numbers stay out.
3. **Words off.** In the carol slides, a switch that hides the words and keeps the title. In the player, for vector PDFs, a copy of the
   score without its lyric text, made by `no_words.py`. A scan needs rung 5.
4. **The printed part, lit.** A part's own PDF mapped as the full score is (one staff, same times). Shown when one part is heard.
5. **Any staves, redrawn.** From the MusicXML: only the checked parts' staves, stacked and lined up, with rests lit and words on
   or off. One part gives a part-only page. It needs the layout rules, a check against the print, and a way to draw any set without
   rendering every one beforehand (five parts make 31 sets).
6. **Each singer their own part.** One shared picture can't be everyone's part. A page on each singer's own device, where they choose
   theirs, has to follow the sound as that singer hears it over the call, and that delay differs for each person.

## Open

- Rungs 4 and 5 both give a part-only page: 4 is the page the singer holds, 5 works with no part PDF.
- In a closed score two parts share a staff, so hearing one still shows both; only its own notes light.

## What belongs to the paper
A page number over the clef, and a running title level with a mark, are struck out of the page's picture before anything is measured or drawn (`ink`, `folio` in chyron.html); the page always writes the bar number itself. Marks printed over a line's clef and key go with its first bar wherever that bar stands. `lit_numbers.py` pictures every page's top line start with what is left out boxed in red: look through it whenever a score is replaced, because `lit_shots.py`'s numbers don't see a wrong number or a cut mark.

A title page's credits can stand level with the first line's tempo mark, so no cut parts them. The map's `hide` lists boxes of
such text, `[page from 0, x0, y0, x1, y1]` in points from the page's top left (read them with `pdftotext -bbox`). The ink inside
a box goes, except for the columns where a mark reaches out across the box's edge, such as a tempo mark's stem (`hide` in
chyron.html). `lit_check.py` doesn't see such scraps: look at each song's first line.

## Where a cut goes
Between two staves a cut takes the emptiest rows near the middle (`gap` in LitScore.swift). On a scan, rows with a few specks
still count as empty, so on a clean print the tails of a line of words (g, j, p, q, y) looked empty too and a cut could fall on
them. A cut that lands on any ink now moves to the nearest row with none, but only if that row is within 3.5 pt and the rows it
crosses only thin out. A box round a bar number has a solid edge, so a cut through the box stays where it is. `cut_view.py`
draws a page's cuts and `cut_moves.py` shows the cuts that moved between two `--lit-json` runs.

Words go with the notes over them. The emptiest rows were sometimes above the words, which left them on the staff below: showing one
part then lost its words on some lines (23 Dec 2026; 45 of 142 lines in one song). The copy without words (`no_words.py`) tells which ink
is words, so a cut now stays under the first line of words below a staff and never goes through one. It lands just under that line, as
a dynamic there is the lower staff's. Where notes of the lower staff reach up beside the words, the words stay whole and the tops of
those notes or their slurs are cut. A scan has no such copy and is cut as before. `lit_words_check.py` counts words lost or cut.

## Ready before it's asked for

From a cold start the score needs some seconds: the player draws and packs every page (about 0.13 s each, nearly all of it PNG), and the chyron
page measures them. So the chyron page starts on it six seconds after a song is opened, score showing or not, with a pause between pages; ticked earlier, it
starts then. It shows within about 0.2 s once ready. What it measured is kept, so a song seen before with the same score takes no measuring.
`lit_wait.py` times it (20 Dec 2026, page's own part: 17 pages 2.6 s before, 0.17 s after).
