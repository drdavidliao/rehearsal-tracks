# Carol slides: design and walkthrough (draft, not yet agreed)

Score slides for singing carols over a video call, with someone playing the chords live. The pianist turns the slides; the
singer reads them in the pianist's video, which OBS makes from the camera with the slides over it, the same way the
rehearsal player's chyron goes out. Nobody handles paper or hunts for a page.

## What is made

For each carol in the set:

1. **MusicXML**: every staff, every verse, read from the engraving the singer already knows (a free hymnal-style
   carol book), through SKILL.md step 2 for a vector PDF or step 1 for a scan, and checked by step 5.
2. **Chords**: worked out from the four-part harmony, one symbol each time the harmony changes and at least one per bar,
   triads and sevenths, a slash bass only where the bass is not the root on a strong beat. Each span's chord must account for
   every strong-beat note sounding in it; any span where it doesn't is listed for review as a scan crop above the render.
3. **Systems**: the song unrolled in singing order (verse 1, refrain, verse 2, refrain, ...), each system one phrase, ending
   where a line of text ends (punctuation at a long note or rest), never inside a word. Each system carries one verse's
   words only.
4. **Renders**: each system drawn by Verovio to SVG at one fixed size, in dark and light colours, and each line's
   first bar drawn again on its own, without clef or time signature, as the courtesy bar any other line can end with.
   Checks on every build: the system with the widest courtesy bar it can be given fits 690 px wide at a 720 px picture (staff space 9 px; 16 px at 1280), no two lyric syllables collide
   (`lyric_collisions.py`), no chord symbol collides with another or with a note, and every bar of the MusicXML appears in
   the unrolled systems as often as the song is sung, and a courtesy bar's staff lines lie on its system's to within
   half a pixel.

Colours: dark is the player's dark score (`player/dark_score.py`): notes, stems, beams, flags, dots and accidentals the
golden white `NOTE`, staff lines, barlines, clefs and words the blue-grey `OTHER`, on its `BACKGROUND`. Lyrics are near white for
contrast. Chord symbols are the chyron's accent amber in DIN Condensed. Light is black notes and dark grey staff on white,
chords a dark amber.

## Songs are data, never code

Everything about a song lives in its own folder; the code knows nothing about any song.

- **A song folder** (any folder with a `carol.json`): the MusicXML, and `carol.json` with what the MusicXML can't say,
  written by the build and edited by hand where a decision was made: title, the source PDF and its pages with their MD5,
  the singing order (`["1", "R", "2", "R", "3", "R"]`), any line break the automatic phrasing got wrong (`"breaks": [4, 8, 13]`),
  any chord changed after review, and the suggested intro. The rendered systems go in the folder's `_build/`, made again
  from those two files whenever either changes.
- **A set** is a folder holding `set.txt`: one song folder per line, in order, paths relative to the set. Adding a song is
  adding a line (or dragging the folder into the control window's list); removing it is deleting the line. The control
  window edits `set.txt` the same way: + (pick a song folder), −, drag to reorder.
- **A new song**: `python3 carols/build.py SONG-FOLDER` reads the MusicXML, writes `carol.json` with its guesses, renders, and
  runs the checks. A failing check names the song and the bar, and it's fixed in that song's `carol.json`, never in code.
- **The rule as a check**: `carols/check_generic.py` fails if any title, lyric line or bar number from the songs in a set
  appears in the code, so a song-specific patch can't slip in.

Song data stays out of the repository, which is public: the sets and songs live outside it (with the other song
folders), and the repository holds only code and a made-up example song for its tests.

## The windows

One Mac app, `Carol Slides`, opens a set folder; it serves the slides and is the control window, so they start and stop
together. The build (`carols/build.py`) is Python and runs before the call, never during it.

- **The slides** (`carols/slides-obs.html`, an OBS Browser Source the size of the canvas, opened as a file like
  `player/chyron-obs.html`, asking the app every half second and loading afresh when it restarts): a panel taking the
  left 82% of the picture, the camera showing to its right. It shows **two systems**, each one phrase. The tag at top left,
  in the chyron's broadcast style, gives the song's name only. Each system carries its place at its left margin, small and
  in the accent: `1`, `2`, `3` for a verse, `Ref.` for the refrain. When the app isn't running the source shows nothing and
  the camera is the whole picture. It goes out by OBS Virtual Camera, chosen as the camera in the call app, as for the
  choir rehearsals.
- **The control window** floats over the call app.
  - **The two systems** are drawn as the slides draw them, each labelled beside it (`Top: Verse 2, line 3 · bars 9–12`,
    `Bottom: Verse 2, line 4 · bars 13–16`), and the line a press would bring is greyed under them.
  - **The Next button** is large and always says what it will do: `Next line`, `End song`, `Clear`, `Start: Second
    Carol`. **◀ Back** undoes the last press.
  - **Two-way switches** show both settings with the current one lit: `Dark | Light`, `Tune | Melody + root`,
    and the three-way `Words | No words | Game`. **Blank** goes with them.
- **Keys.** A click on any button works without taking the keyboard from the call app. The only keys that reach the
  app from anywhere are **Page Down** (Next) and **Page Up** (Back), fn+↓ and fn+↑ on a laptop keyboard, which nobody types in
  a chat; another pair can be chosen in the app's settings. Every other key (Space for Next, ← →, `d`, `p`, `b`, `w`, `g`, ⌘Z, the Find box) works only after a click on the control
  window's frame or Find box makes it the key window. A border round the window shows when it is, `Keys here` in it;
  a click back in the call app returns the keyboard there.
- **What it can't see**: whether OBS is actually sending the slides. The pianist's check is the call app's own picture of
  their video (mirrored there, so the words read backwards; the singer's copy reads the right way).

## How a press turns

The singer reads two lines, as on a page, always top then bottom. Once he's into the bottom line, a press slides it up to
the top (0.4 s, the chyron's easing) and the next line comes in under it, so the line he is singing moves up under his
eyes at each press and he follows it. A press can land any time in the bottom line, which gives a whole phrase of slack. A
carol's line usually ends on a long note, which is a good moment for a hand to leave the piano for the Mac's keyboard.

**A courtesy bar.** The bottom line ends with a copy of the first bar of the line the next press brings, after a gap and
a dashed barline, drawn at the same size and dimmed to half strength, with its words (and its place number, at a verse or
refrain change). So when the singer reaches the end of the bottom line before the press, he can sing on into the next bar
from the screen. When the press comes, the line slides up without its courtesy bar (the real one is now under it) and the
new bottom line brings its own. The last line of a song has none. A queued jump changes the courtesy bar to the first bar
of the line it will bring, so the pianist and the singer both see where it goes. In Game, its words are hidden like the rest.

## Walkthrough

**Before the first call: a readability test.** The app shows one carol's first two lines through OBS and the call in
three looks: Tune in dark, Tune in light, Melody + root in dark. The singer says which he can read, at the size his screen
shows the pianist's video. This settles the staff size and the panel's share of the picture before 22 carols are made.

**Before each call.** The pianist opens the set folder in Carol Slides. It opens at the top of the set, between songs,
with Words on (whatever was left on last time): the window lists the songs from the folder's `set.txt` under its name
and count (`Christmas · 22 songs`), and Next says `Start: First Carol`. OBS shows the camera with a
small tag at bottom left: `UP NEXT · FIRST CAROL`. They chat. A song can be started elsewhere in the
set with a double-click in the list.

**Starting a song.** Next (`Start: …`) plays the NEXT SONG sweep from the chyron for about 2 s, then the panel shows the
title and the first two lines, the top one marked `1`. The control window gives the pianist an introduction
(`Intro: bars 13–16, end of the verse`); the singer hears it as the cue, with the first line already in front of him.

**Singing.** The singer sings the top line and on into the bottom one; somewhere in the bottom line the pianist presses
Next (`Next line`). Verse changes show at the margin (`1` becomes `2`), and the refrain's lines are marked `Ref.`. Verses
and the refrain are written out in singing order, one verse's words under each line, so nothing sends him back.

**The end of the song.** When the last line is on the panel, Next says `End song`. Pressed anywhere in the last line,
it changes nothing the singer reads: the last two lines stay, with the final barline, and the tag `UP NEXT · SECOND CAROL` appears at bottom left. Next now says `Clear`; that press empties the panel to the camera, and Next says
`Start: Second Carol`. So no press of the pianist's habit takes a line away while it's being sung. Back steps
through these the other way, up to starting the next song; once that has started, ⌘Z returns to the song before.

**Jumping.** "Just verses 1 and 3": the buttons over the song (`1 Ref. 2 Ref. 3 Ref.`) choose the line the next press
brings. Clicking `3` in the refrain after verse 1 greys verse 3's first line in as the next, and Next shows `Next line:
Verse 3`; the press then lands with the usual phrase of slack. A double-click jumps at once, both lines. "From
'Gloria'": the Find box lists lines starting with the words typed, verse by verse; Return makes the first one next, ⇧Return
jumps to it at once. ⌘Z goes back to where the slides were before any jump.

**Changing the look.** `Dark | Light` swaps the colours at once, for every song, and is remembered. `Tune | Melody + root`
redraws the same lines with the tune alone, or with the root of each chord under it on the same staff (stems down, as long
as the chord lasts, struck again at each barline, at least a third under the tune); the words still go under the staff. The lines stay one phrase each, so where they are doesn't change.

**No words.** `No words` (key `w`) hides the sung words and keeps the title and everything else, for a singer who falls back
on the words when they're there and follows the notes when they aren't. It stays until it's switched back.

**Guess the carol.** The same switch set to Game (key `g`) makes every song a guessing round until it's switched back. Each
song then starts with the newsflash slamming in `GUESS THE TUNE` where its name would be, and the tag reads `GUESS THE
TUNE`; the words and the title are hidden, and between songs the tag reads `UP NEXT · GUESS THE TUNE`. The tune, the
chords and the place numbers stay. Use it with Tune, since the lower parts give little away. The
control window still shows the pianist the title. **Reveal** (shown only in Game) slams the title in, as for a new song,
and brings the words back for this song; the next song is a guessing round again.

## Slips

- **Pressed too early** (still in the top line): the line he's singing slides away. He
  sees it go. Back (Page Up, or the button) restores it at once, and the control window shows the pianist the same.
- **Pressed twice**: two lines change; Back once.
- **Not pressed**: at the end of the bottom line he sings on into the courtesy bar; past that there's nothing. He stops
  or calls out; one press shows the line.
- **A stray click on the song list**: a single click only selects; a song starts by double-click or Next. ⌘Z returns.
- **A jump clicked at the wrong moment**: a single click only chooses the next line, which appears at the next press,
  so it can't take away the line being sung.
- **Typing in the call's chat**: only Page Down and Page Up reach the app, so nothing else turns.
- **Wanting to stop mid-song**: Blank empties the panel to the camera, and Next says `Back to Verse 2, line 3`; Blank
  again, or Next, brings back the same two lines. UP NEXT isn't shown while Blank, as the song isn't over.
- **The pianist is lost**: the control window labels the two lines the singer sees.
- **The app quits or crashes**: the slides empty to the camera. Reopened within 10 minutes it comes back on the same song,
  line, Blank and the words switch; later, it opens at the top of the set as on a new call.
- **The hot keys can't be registered** (another app has them): the control window says so in red under Next, and its
  buttons still work.

## Assumptions only data settles

- That notation is readable in the singer's view of a 720p call picture: the readability test, before anything else.
- That the hot keys need no Accessibility permission on this Mac (registered hot keys shouldn't, an event tap would):
  tried in the first build.
- That a floating window's buttons can take clicks without taking the keyboard from the call app: tried in the first build.
- That every carol's lines break at text-line ends into systems of four bars or so that fit 690 px with a courtesy bar: the fit check
  prints any that don't, for a decision in that song's `carol.json`.

## Not decided

- Transposition, and a capo note for a guitar.
- Which side the camera shows on, and how much of it.

## As built (2026-12-14)

- **Views**: the four-part hymnal is shown as two parts, the tune and the chords' roots (decided in review); Sop + Alto and
  All four were dropped.
- **Lines** are packed by least cost over the whole song (`build.py pack`): every line must fit the panel in every view
  and verse with the courtesy bar the song as sung puts after it; among those, fewest lines, ending at punctuation in most
  verses or a rest, then at a long note ending a word. A courtesy bar brought by a jump that doesn't fit the room the line
  leaves is clipped with a fade.
- **The panel** spans the whole picture (decided in review: a strip of camera at the side wasted space); its background lets
  the camera through (`set.json` `opacity`, default 0.62), the music has a soft dark edge to hold against it, and the two
  lines sit in the middle of the height under the tag.
- **Size**: build.py checks the lines at the set's staff space (`set.json` `space`, default 9.2 px of a 720-px picture);
  the page then draws each song as large as its widest line and two slots allow, never smaller.
- **The app** is a Swift window (`app/`) that runs `serve.py` and shows `control.html`; the state machine is in
  `control.html`, which posts the state; `slides.html` draws it; OBS loads `slides-obs.html`, which finds the server on
  41937, 52613 or 36281.
- **Not yet tried by hand**: that clicks in the floating window leave the keyboard with the call app, and that Page Down /
  Page Up reach the app from any app (both are in "Assumptions only data settles").
- **The courtesy bar** moved to a third row of its own under the two lines, where the next line's first bar will be
  (decided in review), so each line has the full width for its own bars. `max_bars` in `set.json` caps a line (4 for the
  Christmas set); staff lines and barlines are drawn a touch heavier than Verovio's defaults.
- **Pages reload themselves** when `slides.html` or `control.html` changes (`/state` carries `pages`), and re-read a song
  when it's rebuilt (`built`), keeping the singer on the same verse and bars.
- **Bar numbers** on every bar, small and above the barline, with the chord symbols lifted a row above them; a verse's
  number sits just before its first word, on the line that starts the verse (decided in review: bars are how they say
  where). All the ink shares one drop shadow, a tight halo and a wider soft one, for the camera showing through.
- **A press turns the page** (decided in review): the line the courtesy bar began moves to the top and the line after
  it fills the second row, with the next courtesy bar under them; what was showing slides up and away. So a press comes
  near the end of the bottom line, with the courtesy bar to sing on into while the page turns.
- **The page turn is animated around the courtesy bar** (decided in review): the old lines clear away in 0.3 s, the
  courtesy bar rises to the top row in 0.6 s turning fully opaque, and once it has landed its line takes over from it
  and the rest of the new page fades in within 0.2 s. The time signature prints once, where the song starts, and each
  courtesy bar is drawn as its line is, so it lands exactly on its line's notes; build.py checks that (LANDING).
- **The courtesy bar is the next line's own first bar** (decided in review: it must look as it will once opaque): the
  slides show the next line's drawing through a window from its first note to its first barline, dimmed, so the bar
  that rises to the top is the same drawing as the line that takes over. The separately drawn courtesy bars, and the
  checks that kept them in step, are gone; build.py checks every line has a first bar to frame.
- **Page Up is the same scroll the other way** (decided in review: as easy to read as paper scrolling back): the page
  before slides down into place from above, the top line slides down into the courtesy row, dimming and narrowing to its
  opening bars, and what was below slides off the bottom. Page Up and Page Down move by the music, a page at a time,
  never by retracing presses. The courtesy window shows up to the next line's first two bars.
- **A page of two rows** (decided in review, for a song on two staves whose notes came out too small): `"rows": 2` in a
  song's carol.json drops the courtesy row. The courtesy bar (one bar) moves to the end of the bottom line, after the
  courtesy gap and a dashed barline, so each line is packed with room for it and the next line's first bar (a section's
  last line: the widest section start). Each page is drawn as big as its own two lines and courtesy bar let it be, the
  two lines stacked a row gap apart: no room is kept for the song's tallest line on every page, and the size changes
  from page to page. build.py checks each line as sung with its courtesy bar for width, and with the next line for
  height. The courtesy bar is cut between its staves into bands, each set level with the bottom line's staff it
  continues (the next line's staves may lie further apart). A press moves the bands diagonally, up and left from the
  end of the bottom line to the start of the top one, growing or shrinking to the new page's size, while the old lines
  slide up one row. Page Up moves the top line down and right into the courtesy window, band by band. `"size"` in
  carol.json packs a song's lines for notes that much bigger than the set's.
- **Tutti** (decided in review): a line where every voice shown sings the same notes at the same pitch is drawn on the
  melody's staff alone, marked Tutti (in the chords' colour, kept in Game) at the line where the unison starts; a
  unison passage starting or ending is a strong place to end a line.
- **Extender lines** (found in review: they were missing): a syllable held over the notes after it (`_` in the words)
  gets an extender line, as chorale.events draws it; a syllable inside a word held only by a tie keeps its hyphen.
  It ends on the last note held, even where the next words aren't drawn (a second part singing the melody's words).
- **Ties in the notes' colour, over the staff lines; barlines stop at each staff** (decided in review): build.py moves
  the ties to the end of each drawing, so a tie over a barline lies over the next bar's staff, and takes out the
  stretches of barline between staves, clear of the words there; the line joining the staves at a system's start
  stays. The courtesy bar's dashed barline is drawn staff by staff too.
- **Every rule the repository holds** (decided in review, after a run of rules found missing one by one): the slides were
  checked against every engraving rule in SKILL.md, chorale/, the handoff notes and the other projects
  (`carols/_build/rules_audit.md`). From it: through a passage where two parts on a staff sing different words, the
  upper part's words go above the staff next to its notes, the lower's below, a chord both sing there carrying its
  syllable above, and the two lines hold through the whole passage (SKILL.md 7.4, 7.7); words placed above reach
  Verovio as MEI verses (`lyric_collisions.load_xml`) and sit nearer the notes than the chord symbols; parts' words
  that differ only in how an apostrophe is typed are one line; an extender shorter than 0.6 space is left out; where a
  chord symbol meets a bar number, the line's chords are lifted a row above the numbers. Still open: extender lines
  as each page prints them (SKILL.md 2.5) and the printed marks (tempo, dynamics, rehearsal marks, staff text,
  fermatas), which carol.txt recorded only as comments.
- **Everything printed is drawn** (decided in review): `@mark` lines carry tempo, rehearsal marks, dynamics, hairpins
  and staff text, on the staff of the voices they name (none: the top staff; a part not shown: left off), above unless
  printed below; note flags carry fermatas, accents, staccato, tenuto, marcato and cautionary accidentals (in
  parentheses); slurs as printed. Tempo sits on a row of its own over the chords; a bar number a mark runs into is left
  out (the numbers are the slides', the marks the page's); a hairpin begun on an earlier line starts at the line's
  first bar and one running past the line stops at its end. Marks are in the words' colour, fermatas and
  articulations in the notes'; none is hidden in the game. Extender lines follow the page: a word end held only by a
  tie gets one where printed (`seen_` in the words) or where most of the same word on the same figure prints one;
  held over moving notes always. check_words reads each vector page's extender lines and staff text against these.
- **Across a line break, as across a system break** (SKILL.md 2.5; found in the marks pass): a slur is two arcs, to
  the line's last note and from the next line's first; a tie is two halves, from the note to the staff's end and from
  the staff's start (after clef and key) into the note; an extender runs to the staff's end and carries on under the
  notes still held at the next line's start. Slurs are numbered by voice, so overlapping slurs in two voices aren't
  joined end to wrong end, and one the merge ends on the other voice's chord keeps its own number. A cautionary
  accidental belongs to its note, not to the chord the merge makes; a dashed slur is `{dslur}`. Tempo marks go on
  a row of their own over the chords; a rehearsal box just over what is under it, never lower than the chord row
  (decided in review: one at the line's start stood high over a chord at its other end); a mark printed for a part drawn inside the tune (M) is drawn on
  the tune's staff; a dynamic and words at one spot ("fp cresc.") are one mark. Every drawing's top holds its highest
  text, so nothing is cropped in the courtesy window.
- **A part's words keep their row through its phrase** (decided in review, "lyrics close as can be to the notes of
  the parts that sing them"; SKILL.md 7.4, 7.7): where the upper part's words are above the staff, the lower part's
  are the first row below it, so they stay there where the upper part rests or only holds; a held line carried over
  from above the staff stays above; and two rows hold through a phrase's end that both parts sing alike ("...all
  night long.") when it comes within two bars of the divergent passage, not past a phrase that has already ended.
- **A line can be spaced wider by hand** (`"spacing": {"86": 0.33}` in carol.json: the line starting at bar 86 at
  that Verovio spacingLinear, 0.25 by default; decided in review, where a line with room to spare was moved bars and
  asked to fill more of the width).
- **Three-row pages are stacked for their own lines too**: no room is kept on every page for the song's tallest line
  (a tempo row, a passage with words above). The width still scales to the song's widest line, so most pages keep
  the song's size and only a crowded page is drawn smaller.
- **More bars per line** (decided in review: the right side was often empty): the note size is set by the height (two
  lines and the courtesy row), so build.py packs each carol twice. Once as wide as the picture allows at that size, and
  once at four bars at most. It keeps whichever has fewer lines, unless its notes would be more than 8% smaller. Lines
  still end at phrase ends where they can. Over the 22 carols the lines fill 83% of the width on average (was about 74%).
- **Licensed arrangements** (decided in review: a two-part arrangement the chorus bought, the parts on one staff, its
  printed chords, no piano): the transcription lives in the song folder with the other songs, never in this repository,
  and nothing in the code knows it. What the format gained, all optional and generic:
  - `@staves G:S G:A G F` says which staff of the page holds which voice (a piano's staves hold none and are skipped by
    the checks); `@show S A` draws two voices on the slides' staff through `chorale.collapse.merge_staff`: one voice where
    they sing the same, chords on one stem where they move together, stems up and down where they part. A bar where one
    part only rests is drawn as the other alone. The second part's words take a second line only in bars where they
    differ (`collapse.lyric_split`), from a `[V1 A]` block that holds only the bars where it sings other words.
  - `@key BAR FIFTHS` for a key change; `@direction BAR[+Q] TEXT` for words printed in the music ("(Spoken)"), shown in
    italics under the staff and hidden with the lyrics in the game; `[CHORDS]` for chords the score prints, which are then
    used as printed, never worked out.
  - The note reader reads Finale fonts whose glyphs come through as Mac Roman text, and barlines drawn staff by staff;
    the checks give each page its key and leave x-noteheads out; a note tied over a barline is spelled by the key, as
    printed. `@words-differ BAR why` marks a word misprint written as meant, reported apart.
- **Chord symbols kept apart** (found while building the arrangement): the chord check measured every symbol as zero
  wide, so it had never caught a collision. Symbols are now measured in the face the slides draw them in (DIN Condensed,
  sharps and flats an em each, as the browser borrows them). Where symbols come within 0.6 staff space of each other, a
  line is spaced a little wider (to Verovio's spacingLinear 0.4), and past that the crowded symbols are drawn smaller, to
  70% at least: Verovio keeps short notes at a fixed distance however wide it spaces, so changes an eighth apart can't
  be spread. Three carols were repacked for it; one went from 4 lines to 5.
- **A rest opening the next bar is a phrase end** for the line packer, as a rest ending the bar was: songs whose phrases
  end on a note and pause after the barline broke lines short without it. A song of one verse shows no verse number.

## Audio (draft, not yet agreed)

A song can have a recording the pianist plays from the control window: play/pause, back 10 s, forward 10 s, volume, and
tempo with the pitch kept, out of a chosen audio device. The slides and the track don't follow each other: the pianist
still turns the pages.

**Which track.** A song's `carol.json` may name one: `"track": "~/…/Song TTBB - full mix.mp3"` (a path,
`~` allowed, or relative to the song folder). `build.py` keeps keys it doesn't know, so the name survives a rebuild.
`serve.py` resolves it and gives each song in `/set` its `track` (a full path) and whether the file is there. A song
without the key has no track. Nothing in the code knows any song or file. `find_tracks.py SET-FOLDER ROOT…` lists the
candidates for each song (a fuzzy search of audio file names, Balanced first, then SSA/SATB/TTBB and the like, then single
parts); the choice is made by hand and goes in `carol.json` by hand. A chosen file must be kept on this Mac by the sync app
(not online-only), or loading it waits on a download; `find_tracks.py` marks files that aren't.

**The engine is the Rehearsal Player's.** The app links `player/Sources/CEngine` (the same C++ engine, through a symlink,
not a copy) and loads the track as a one-voice song. So, as in the player:
- **Output**: the Mac's audio outputs (Core Audio), `System output` first, remembered by the device's UID, not its name.
  If that device is unplugged, sound goes to the system output until it is chosen again; the list is read again every
  few seconds. The first time, before anything is chosen here, it starts on the device the Rehearsal Player last chose,
  if that one is plugged in.
- **Tempo** keeps the pitch (Rubber Band R3). 100% plays the file itself; another tempo is rendered from a second ahead of
  the playhead and playback moves over to it, so nothing waits. Renders are cached in `~/Library/Caches/Carol Slides`.
- **Volume** is the master gain in dB, -40 to +6 by 0.5, starting at -3 dB, remembered; peaks round off above 0.9.

**Only the chosen device sounds.** The track plays in the app's own process, straight to the device. Nothing about it goes
into `/state`, so the singer's slides page (OBS) has no audio element and never plays a sound; neither does the control
window's preview.

**Never on the main thread.** Every engine call (load, play, seek, tempo, device, and the four-a-second status) runs on one
serial audio queue in the app; the window and the Page Up / Page Down hot keys run on the main thread and never wait for
it. A load can take a few seconds (it decodes the whole file, and first waits for any tempo render to finish); meanwhile
the Track line reads `Loading NAME…` and the buttons are greyed, and the slides turn as ever.

**The controls**, a block of fixed height between the Find results and the Set. It is always there and every label in it has
a fixed width or is cut short with …, so nothing in the window moves:

    Track  Song TTBB - Balanced Voices.mp3
    [ −10 s ] [ ▶ Play  ] [ +10 s ]   0:42 / 3:10   ━━━━━━━━━━━━━──────   (a progress bar, not clickable)
    Volume ─────●───── -3 dB      Tempo ─────●───── 100%  [−] [+]
    Output [ Yamaha AG03MK2 ▾ ]

- `▶ Play` becomes `❚❚ Pause` while it plays (the button keeps one width). When the track has played to its end it stops,
  and Play starts it from the top.
- −10 s stops at the start. +10 s past the end goes to the end, stopped. Presses add up, playing or paused.
- Tempo goes from 40% to 150% by 1% (the slider, or − and + by 5%), applied 0.3 s after the last change, so a drag renders
  once. Until playback has moved to the new tempo (1 to 5 s) the value reads `90% …`.
- **Output** is a button showing the device; a click opens a list of the outputs drawn in the page over the Set (no
  native pop-up menu, which would hold the hot keys while open); a click on one chooses it and closes the list, a click
  anywhere else closes it. The sound moves at once, playing or not.
- No track for the song: `No track for this song`, buttons greyed; Output can still be chosen. A file that's gone or can't
  be read: `Can't play NAME`.
- `serve.py` alone in a browser: `Audio plays only in the Carol Slides app`, all greyed.

**Keys.** Page Up and Page Down stay the only hot keys taken from any app. While the control window has the keyboard
(`Keys here`): `k` play/pause, `j` back 10 s, `l` forward 10 s (the usual video keys); none clashes with the window's own
keys (Space, ← →, `b`, `d`, `p`, `g`, `r`, `f`, ⌘Z). The keyboard's media keys (⏯ on F8) are left alone: if Carol
Slides doesn't hold "Now Playing" when one is pressed, macOS may hand it to another app or start Music mid-call.

**Song change.** The track's song is the one Next would start or has started: between songs, the one UP NEXT; in a song or
at its end, that song. A track that is playing is never stopped or swapped by a move of the slides (Start, Clear, Back,
⌘Z, a double-click in the list): it plays on, and the Track line shows `Next: NAME` under it. The new song's track loads,
at 0:00, paused, at 100%, as soon as the old one is paused or has ended. So the pianist can start a track's introduction
between songs and press Start on the right beat, and Clear doesn't cut a last chord. Volume and Output stay as they are.

**The app and the page.** The track, its position and the device live in the app (Swift), not the page: the page sends
`load PATH`, `play`, `pause`, `seek ±10`, `volume`, `tempo`, `device`; the app reports file, position, length, playing,
loading, tempo heard and the device list four times a second. Asking to load the path already loaded does nothing, so a
reloaded control page (a newer `control.html`, or its process dying) doesn't touch the sound; it asks the app where things
are. Quitting the app stops it.

**Engine details the app must handle** (the player does the same): stop playing before a load; restart the output after a
load whose sample rate differs from the last, or it plays fast or slow; at the end, seek to 0 on Play; while the engine
says it's waiting for audio not rendered yet (a seek ahead at another tempo), ask it to render there.

### Walkthrough

**Before the call.** Pick a track for a song from `find_tracks.py`'s list and write `"track"` into that song's
`carol.json`. Opening the app, the Track block shows the UP NEXT song's file name, `0:00 / 2:58`, Output on the device
last used.

**Between songs, with a track.** UP NEXT is that song. The pianist clicks `▶ Play`; the track sounds from the chosen
device only. The button reads `❚❚ Pause`, the time runs. On the introduction's last bar they press Page Down: the slides
start the song as before; the track plays on.

**Singing to a track.** Page Down turns pages as always. The singer wants it slower: the pianist drags Tempo to 90%; for
a second or few the track goes on at 100% with `90% …`, then moves to 90% without a gap and at the same pitch. A missed
entry: `−10 s` twice (or `j j` with the window keyed).

**The end.** The track stops at its end. Page Down (`End song`, then `Clear`): the next song is UP NEXT; its track loads
(`Loading…`, then its name), paused, at 100%. If the old track was still playing at Clear, it plays to its end (or a Pause)
with `Next: NAME` showing, then the next one loads.

**Output.** A click on Output lists the Mac's outputs; a click on one moves the sound there. If the interface is
unplugged mid-song, sound comes from the Mac's own output within a few seconds and Output reads `System output`;
plugging it back in doesn't move it back until it's chosen.

### Slips

- **Play pressed by mistake**: sound from the pianist's device only; Pause stops it. The slides never change for it.
- **Page Up or ⌘Z while a track plays**: the slides move; the track doesn't.
- **The wrong file named**: its name is on the Track line; a missing one reads `Can't play NAME`.
- **The Output list left open**: it covers part of the Set; a click anywhere closes it. Page Up / Page Down still work.
- **A tempo render during the call**: Rubber Band works in the background; whether that costs FarPlay dropouts is to be
  heard in the first build (below).

### Assumptions only data settles (audio)

- That a background tempo render doesn't make FarPlay's audio drop out on this Mac.
- That the symlinked engine builds in the app as it did in a scratch package (tried: it builds and lists the outputs).
- **More voices and staves** (for arrangements in SSA, TB, TTBB and with a descant): a voice is named by a capital and
  any digits (`S1`, `T2`, `D`). `@show` takes several staves, top down, with `|` and a clef each (`@show D | S A`,
  `@show G8:T1 T2 | F:B1 B2`); each staff draws its one or two voices as above. `@melody` names the voice that carries
  the tune and the [V1] words, which may be a voice of its own made of other voices' bars (`[M]` with `5: &S1`), for
  "the tune plus the lowest part" of an SSA. A voice off the melody shows its words only in bars where they differ from
  the melody's. A song whose lines are too tall for a slot at the set's note size (two staves) is built again with
  smaller notes, as small as fits. The note reader also reads SMuFL fonts (MuseScore's).
- **The checkers read more engravings** (found by the agents transcribing the arrangements; each fix replaced a
  per-song workaround):
  - Pitches (pdf_heads.py, check_heads.py):
    - a system without its top staves (a piano-only first page) reads as those voices resting;
    - systems are found by the line joining staves at their left edge, drawn whole or a piece per gap (MuseScore);
    - a page with no key signature is calibrated on its clef;
    - onsets are grouped by each page's own staff space;
    - a repeated note in tight engraving stays two onsets: only heads of different shapes up to 2.4 spaces apart count
      as a unison drawn side by side.
  - Words (check_words.py):
    - text a PDF draws twice is read once;
    - an all-italic line that is none of ours is staff text, reported and not compared;
    - every music font's glyphs are left out (Sibelius's Opus too);
    - the lyrics' face is the commonest one just under the voice staves, so bold lyrics and Times chord rows both work;
    - a lower staff with no words printed passes when it sings the words printed above it;
    - a direction may stand anywhere in its system ("(echo)" above the staff).
  - What MuseScore's staff lines, drawn a piece per bar, still defeat is the staff finder in `verify.py`, shared with
    other tools. Songs engraved that way are checked by their own scripts.
- **N.C.** (no chord) is a chord symbol. A staff whose voices rest through a whole line is left off that line, so a
  descant's staff shows only where it sings. Each time through a repeat keeps its own words on a two-voice staff.
