# Carol slides

Score slides with chord symbols for singing carols over a video call, turned by the person playing the chords and sent
out through OBS. `DESIGN.md` is the design and walkthrough, with what was built at its end.

## A song

A song folder holds `carol.txt`, the transcription (every staff and verse; `carol.py` says the format). Then:

    python3 carols/check_heads.py SONG-FOLDER     # every pitch against the PDF's noteheads (a vector PDF)
    python3 carols/check_words.py SONG-FOLDER     # every verse's words against the PDF's text
    python3 carols/build.py SONG-FOLDER           # chords, lines, drawings, and the fit and order checks

`build.py` writes its guesses (line breaks, chords, order, intro) to `carol.json` the first time; edit them there, never in
code, and build again. Delete a key to have it worked out afresh.

## A set

A song from a licensed score is the same: its folder sits with the others, outside this public repository. `carol.py`
says the format's optional parts for one (staves, two voices on one staff, key changes, printed chords, directions).

A set folder holds `set.txt`, one song folder per line, and optionally `set.json` (`panel`, `space`). Song folders live
with the other song folders, not in this public repository.

## Running it

    carols/app/build.sh                    # makes carols/app/build/Carol Slides.app

Open the app and choose the set folder. In OBS, add a Browser Source the size of the canvas with the local file
`carols/slides-obs.html`. Without the app, `python3 carols/serve.py SET-FOLDER` and http://localhost:41937/control in a browser.

## Files

- `DESIGN.md`: the design, the walkthrough, two fresh-agent critiques folded in, and what was built.
- `carol.py`: reads `carol.txt` into a model and checks it against itself (bar lengths, words against notes).
- `pdf_heads.py`: the noteheads of a vector PDF page (Sonata-layout fonts), with pitches, staff by staff and bar by bar.
- `check_heads.py`, `check_words.py`: a transcription against its PDF, notes and words.
- `chords.py`: chord symbols worked out from the four-part harmony, and the beats a person should look at.
- `render.py`: a line as MusicXML and as SVG through Verovio, in each view (tune; tune with roots).
- `build.py`: a song's slides, with the checks.
- `serve.py`: the server the app runs: slides, control page, songs, state.
- `slides.html`: what the singer sees. `slides-obs.html`: the OBS loader for it. `control.html`: the control page.
- `app/`: the Mac app (floating control window, Page Down / Page Up hot keys); `app/make_icon.py` draws its icon,
  `AppIcon.icns`, kin to the Rehearsal Player's.
