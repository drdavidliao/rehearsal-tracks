# A piano part chosen from the recording's own instruments

Use this when an arrangement needs its own piano part, above all one meant for sale. The recording's band is written out
as staves, a palette. The arranger says which of those parts play in which bars, and why. Claude puts the notes on the
piano staves.

**Status, 2026-12-24: agreed as the way to work, not yet run from start to finish.** Tried so far, on the opening of one
pop song: separating the recording, and reading the bass and the riff over it. "Untried" below means exactly that.

## Who decides what

| The arranger | Claude |
|---|---|
| Which instruments, which bars, where they switch, what drops out, and the reason | Makes the palette, and says where it is unsure |
| What to do where two parts do not fit under two hands | Shows each such spot with its options (an octave up or down, thinner, one part out) and never settles it quietly |
| Rewrites until it is to their taste | Puts the chosen notes in the key and the bars of the arrangement |

An instruction sounds like this: "these two parts for five bars, then those others for six, because the second phrase
should feel lighter". Keep the instructions word for word, with bars, reasons and date, in the song's own `_build/` folder. That
is the record of whose choices the arrangement is made of. It never goes in this repository.

## What may be on the palette
- **Staves transcribed from the recording: yes.** Pick, cut, move and rework. One player's part copied from beginning to
  end leaves little that is the arranger's own.
- **The piano of a published book (piano/vocal/guitar): no.** Somebody at the publisher arranged it. The book is fine for
  the tune, the words and the chord symbols. If its piano is on the page, name it "for comparison only" and pick
  nothing from it. The page does not stop anybody: `published` in the picking file marks printed music, for the "missing" color
  and so that a staff is not drawn as a draft. The safest is a study score without that piano.
- **A piano filled in by a program from the chord symbols: a placeholder.** Useful for hearing the voices. Mark it as a
  draft, to be replaced.
- When the finished part happens to match the book (a bass line both took from the recording), say so, and keep the
  transcription that shows where it came from.

## Making the palette
1. **The recording.** The arranger's own copy, bought or from a CD. A bought `.m4a` is normally not locked: `ffprobe` shows
   codec `aac` and `ffmpeg -t 5 -i FILE -f null -` decodes it. Streaming downloads and old `.m4p` files are locked: do not break
   the lock, ask for another copy. The audio stays on this Mac and goes into no repository.
2. **One section first**, the opening and a verse or a chorus. The arranger judges it by ear before the rest is made.
3. **Separate.** Vocals from band: 9.0 in `../steps/09-stems-and-mix.md`. Into vocals, drums, bass and everything else:
   ```
   ~/Models/uvr/venv/bin/audio-separator in.wav -m htdemucs_ft.yaml --model_file_dir ~/Models/uvr/models --output_dir OUT
   ```
   Guitars, keyboards and the rest stay together in "Other". A model that splits those further is untried here.
4. **Find the bars.** The recording's tempo need not be the book's (136 against 132 in the song tried). Take the grid from the
   drums or the attacks, over the whole section, and check it at both ends and the middle (9.5 in `../steps/09-recorded-tracks.md`;
   timings are saved as in `../steps/10-video-timing.md`).
5. **Write the staves**, one for each instrument or each clear layer: bass, riff or lead line, sustained chords, strummed or
   picked rhythm, drums (rhythm only). Same bars as the study score, repeats written out, at the recording's sounding pitch, then
   moved to the arrangement's key together. What helped:
   - bass: pitch tracking on the bass stem, one median for each eighth;
   - the mixture: the strongest pitches of each eighth with their overtones taken down, a star where something is struck.
     It is an aid to reading and proves nothing.
   Expect the bass and a clear lead to come out best, and guitar and keyboard sounding together worst.
6. **Show doubt on the staff.** A doubtful note is grey or has a question mark. Never fill a gap from the published book.

## Checks before the arranger picks
- Every bar of every staff adds up and lines up with the tune's bars.
- Each staff played alone over its own stem, and all of them over the recording: attacks together, pitches agree. Say how many
  notes agree, how many do not, and how many could not be judged. Count the last kind; do not drop it.
- A planted wrong note, and a staff moved by a beat, are both found.
- The published piano is not on the page, or is named for comparison only and no pick comes from it.
- Each staff that is on is plainly heard (`check_audible.py`).

A machine check cannot say whether an inner guitar note is right. The arranger's ear does, on the first section.

## Picking
Add the staves to the study score, name them by instrument in the picking file, and put them under a heading of their own,
"TRANSCRIBED from the recording". `PICKING.md` tells how picking works; `show.py --pick=FILE` installs it. Spoken instructions
are carried out as picks, so the page keeps the colors and the history of where each stretch came from. Changing the instrumental
staves under an arrangement already begun: `picks.json` keeps its own list of staves, so earlier picks keep pointing right;
look at one afterwards all the same.

## Selling it: what the shop's terms say
Read at ArrangeMe's Terms of Use (updated 2026-11-25) on 2026-12-24. They change: read them again before an upload. This is a
reading, not legal advice.
- No clause about arrangements made with AI. Its clauses on AI are about training, scraping and showing its content. The upload
  form was not seen.
- 2.3(c): the seller warrants own, original work, except what comes from the song itself, infringing nobody. Only songs in its
  catalog.
- 2.3(d): the arrangement has the seller's own creative elements and copies no other "Arrangement", a word defined there as
  titles sold through that service. A published book's piano is therefore not plainly covered by (d); (c) still is a reason to
  leave it alone.
- 2.3(e): a seller who submits work that is not theirs can be suspended at once.
- The terms do not say how they see parts transcribed from a recording. For a sure answer, the seller asks the shop.
