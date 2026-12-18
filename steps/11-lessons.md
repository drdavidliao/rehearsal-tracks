Part of the method in `SKILL.md`: its rules for every job apply here too, and its index says which file holds each section number.
Every MP4 is written with `mp4out.py`: the first paragraph of `10-score-video.md`.

## Step 11 — Note-learning lesson plans

A different job from tracks and revoicing. A section leader teaches notes and
rhythms online (Jamulus for the singers, muted listeners on Zoom), playing each
part from existing tracks in Logic: "Tenors, listen once, then sing it twice." The
plan says, for every lettered section, who is played first, how many times, what
is a repeat and what is nearly one, and where to cue Logic. By hand that means working it
out by eye and scribbling circled labels on the PDF in forScore; this does both.

```
python3 -m lesson "Song.musicxml" --pdf "Song - Full score.pdf" --pages 1-13 --out .
python3 -m lesson "Song.musicxml" --pdf "Song - Full score.pdf" --rhythm slow
```

It writes `<title> - lesson plan.pdf` (a checklist to print: US Letter, landscape,
two columns) and, with `--pdf`, `<pdf name> (lesson marks).pdf`: the score with
the steps stamped on it. The MusicXML is what the plan is worked out from, one voice per staff (any piano
ignored): SATB, or any other sung parts, taken from the score's part names (Soprano, Alto 1,
Alto 2, Tenor, Bass). A numbered part keeps its name in the checklist ("Alto 1+Alto 2 in
unison"), since A1 is already a step label; a second part of the same voice is drawn in
reddish purple. The PDF must be the vector
engraving it was read from, since the marks are placed from that PDF's own staff
and bar positions (`dorico_reader.py`, 2.7); `--pages` picks the full-score pages
when parts follow. The director prepares the whole piece and may be asked to stop
anywhere, so the plan always covers every letter.

### 11.1 The rules, as the director teaches

- **The unit is the lettered section.** An intro whose only singing is the pickup
  into A is "piano only".
- **The same notes as an earlier letter** (at any transposition, words free to
  differ): everyone sings it once, **all S**. The plan names the most recent
  identical letter ("= L"); a key change adds "give the starting pitches".
- **A letter runs from phrase to phrase, not barline to barline.** Notes at the end
  of a letter's last bar that start the next phrase are the pickup to the next
  letter (its cue starts there): from beat 3 on, with words, after a rest, or
  straight after a word that ends a phrase with punctuation ("long." then the next
  phrase's first word, no rest between). The letter's last bar is compared only up to where that
  pickup starts, and the earlier bar it is compared with is cut at the same beat.
  A note held over into a letter's first bar from the phrase before, up to a rest,
  belongs to the letter before. Otherwise a letter that repeats an earlier one
  exactly, except that the earlier one's basses pick up into the letter after it,
  reads as a near repeat with a "new notes, rhythm and words" bar to drill; and on
  an SAATB, L's last bar was drilled for every part because three of them began
  M's first word on its beat 3, straight after L's "long.". A bar that is only a beat's
  rest and then words running over the barline leads in too, from beat 2: in a swung
  SATB the chorus's three-note entry was cued without its lead-in, and its last bar
  was drilled as all new though every part had sung it.
- **A note held for another length before a rest is not drilled.** Where a bar
  has the same attacks, pitches and words as the earlier letter's and only a
  note's length before a rest differs, it is a **say** step at that bar,
  "m99: '<syllable>' is a crotchet, then a crotchet rest (m51: a minim)", for the
  director to announce. A note's length follows its ties ("a quaver tied to a
  minim, then a crotchet rest"), and each rest is measured, not inferred. Every
  sung bar is checked against its parallel bar in the earlier letter, also one
  that matches some other earlier bar. That holds at the letter's last note too:
  a brief announcement belongs there as well. In a letter that also
  has drilled bars, the announcements come first, each part's together (the
  second "And in bar 105 …"), not in bar order: the singers see only their own
  part, so the director turns to each part once. Without this, on
  an SAATB the basses had been given P+SS for one shortened note. A letter's last
  bar holding only the next letter's lead-in, where the parallel bar still had the
  part singing, is a say step as well: the held note stops at the barline, or one
  note less comes (`Planner.ended_early`).
- **Nearly the same:** at most a third of the sung bars differ (and under half).
  Only the parts that changed, only the bars that changed, from one bar earlier
  for a run-in; then everyone from the top of the letter. A "why" note says which
  bars differ from which bars of the earlier letter ("m62–63 differs from m30–31
  (in C)"), and for each part whether the
  notes, the rhythm or the words are new. Bars sung to other words on the same
  notes (punctuation aside; a vocalise spelt "a" or "aa" is one sound) are
  drilled with them, though they don't count towards how much of the letter
  is new: on an SAATB, F's two-syllable line (a word, then one slurred "oo") came back in L as a
  full line of new words, and the sopranos' block had started only
  where their notes changed, three bars later, with the altos left out. A part
  whose bars there differ only in their words gets P+S ("new words only"), never
  P+SS. A bar sung as some other earlier bar, words and all, is known and not
  drilled. The
  spoken line names each run of bars ("Only bar 67 and bar 72"). On the score
  the why tag is laid out after every badge: within the block's bars, short of
  the next badge on its row, in short form ("m101–105 vs m53–57 (F): S new
  notes…") or a row up where the long one doesn't fit.
- **Otherwise it is taught part by part:** **P** (play, they listen), then **SS**
  (play twice, they sing), or **S** once when the part is easy, or has the same
  rhythm and words as a part already taught. Parts in unison for most of the
  letter are taught together.
- **Who goes first rotates:** never the part that led the previous letter, the
  part that has led least otherwise. Nobody wants the same part first yet again.
- **Long or hard letters are taught in halves** (10+ bars and not easy, or 8+ bars
  and hard): the part whole once (P), then each half P+SS; a half the part has
  already sung elsewhere is sung once, S(known); a half the part rests through is
  left out (not "S(known)" for bars it never sings). A dashed line marks the split
  on the score.
- **Halves split the learning, not the bars.** The split is a bar line where most
  parts breathe that divides the effort evenly, with a pull towards the letter's
  four-bar phrases. Effort is each bar's difficulty, cut where the part has sung
  the bar before (earlier in the piece, or earlier in the letter) and cut less
  where only its rhythm is familiar. In an 11-bar letter of three bars of one
  motif, a cadence bar, two bars of a new and harder motif and five easy ones,
  the split goes after the cadence (4 + 7 bars), keeping the new motif with the
  easy tail rather than cutting at the middle bar.
- **A part that sings over the split has its own.** Its second half starts at the
  nearest new phrase of its own (after a beat's rest or more), scored by how long
  the breath before it is, whether it comes back in with another part's rhythm
  there, and how close it is. A countermelody that runs on over the others' split
  finishes its phrase; a pickup into the split bar starts the second half. The
  checklist gives that part's halves and cue ("altos: m78–83 and m84–88, in on
  beat 4 of m83"), and the dashed line runs through that part's staff alone, just
  before its pickup note.
- **Rhythm.** Bars a part finds tricky (attacks on 16ths, off-beat notes held over
  the beat, ties across it, dotted figures) are found by score. Two ways to treat
  them, chosen per piece with `--rhythm`:
  - `drill`: slow spoken rhythm work, **Rh m24**. Where several parts share the
    rhythm in those bars (flagged or not), it is one step for all of them, first
    in the letter, and it leaves their own turns.
  - `slow`: for a song the choir already has in its ears. No drills: a part with
    its own tricky bit gets **P↓+S↓+S** (listen and sing down tempo, then at
    tempo); shared tricky bars make the closing everyone step **S↓+S**.
- **Compound meter is counted in its own beats.** 6/8, 9/8 and 12/8 have
  dotted-quarter beats, counted `1 & a 2 & a` (16ths `ta` between, only in a
  beat with a note on one). 8ths on `&` and `a` are ordinary there, not
  off-beats; an 8th held over the next dotted-quarter beat, a tie across it, 16ths
  and dotted 8ths still count as tricky. The dashed beat lines fall on the dotted
  quarters, a lead-in starts in the bar's second half, and cues read "in on beat
  2a" (the a of 2). Counted in quarters, a 6/8 piece read `1 e & a 2 & 3`, put a
  beat line mid-beat, and flagged most bars. Simple meters are untouched.
- Difficulty is measured, not heard (`--easy`, `--hard`, `--rhythm-threshold`).
  Expect the director to overrule some of it; the plan is a draft for their pen.

### 11.2 What the plan prints, and why

- **One label per step, with the plays in shorthand** after it: `A1 Tenor P+SS`,
  not a box per play. `P`, `S`, `SS`, `Rh m24`, `↓`, `m26–29 P+SS`.
- **"Say" lines only where they earn their place:** a repeat ("Letter J is the same
  as letter F, so let's sing it together just once"), a near repeat, taking a
  letter in halves, parts in unison, and the closing "now everyone together". The
  arrangers this was built for write homorhythm as a matter of course: never
  remark on parts sharing rhythm and words, in a letter's opener or before a part.
  A letter taught in full gets no remarks about resembling earlier material.
- **Texture notes name each group once:** "S+Alto 1+Alto 2+T same rhythm and words; Alto 1+Alto 2 in unison",
  not every pair (ten pairs with five parts). Parts in unison count as sharing rhythm and
  words too, and a group inside a stronger one is not repeated.
- **Printable, and dense:** landscape, two columns, 7.5–8.5 pt. A part's step stays
  in one piece but a letter may break across columns; keeping whole letters
  together left half-empty columns.
- **Logic cues.** `/72` is what to type (Logic's Go to Position). Logic counts every
  bar in the project's first time signature, so a 2/4 bar or a meter change moves
  its bar numbers off the printed ones; `analyze.logic_positions` works out where
  each printed bar falls ("/32 3" for printed m34) and the checklist prints both.
  A phrase with a pickup is cued at the pickup bar's downbeat, "in on beat 4½",
  so the singers hear a lead-in. There is a blank for a track that does not start
  on bar 1.
- **The marks go on the PDF, not the MusicXML.** MusicXML can carry circled,
  coloured words as directions, but where and how they appear is up to the reader,
  and forScore reads only PDF. The engraving's own geometry places each mark:
  - A step's badge: a translucent circle in the part's colour (Okabe–Ito:
    soprano vermilion, alto gold, tenor green, bass blue; everyone purple) above
    that part's staff where its phrase starts (on a pickup note in the bar before
    the letter, lifted over a dynamic there, or left of it with the caption on
    the left where the words above leave no room; after a note held over into
    the letter; otherwise the letter's bar; a badge on a note, a say step's
    too, goes over a beam or stem there, or just after it where the words above
    leave no room; where just after it would cross the barline or sit on a
    dynamic, just before the note's head or accidental, caption left, or else past
    the barline and the dynamic), below the words of the staff
    above, stepped right of a dynamic under it and clear of the boxed rehearsal
    letter, with the shorthand beside it. Several on one staff and bar share one
    caption; a caption keeps off a boxed letter on the top staff; with no room on the right it goes left; with no room on
    either side it runs on to the right past the dynamic in its way, and only
    then above (where it lands on the words of the staff above).
  - "Everyone" steps sit a row higher, by the letter; a spoken drill for everyone
    shares that row.
  - Bars flagged as rhythmically tricky get dashed red beat lines through the
    staves of the parts they are tricky for, like bar lines just before the first
    note of each beat (interpolated where no note starts on it), so the beats can be
    seen in a bar full of 16ths and off-beat entries. They are drawn in both rhythm
    modes: slowing a bar down does not make its beats easier to find.
  - Over the same staves, the count to speak, each syllable over the moment it
    names: `1 & 2 &`, or `1 e & a` where the part's run of flagged bars has
    16ths (decided per run, so one passage reads one way). A beat with no note on
    its `e` or `a` shows only `2 &`. The count sits just above the staff, higher
    where notes climb over it; a badge's caption moves back into the bar before so
    the count can run on, and a count syllable under a badge's circle is left out.
    **A rhythm shared by counted parts on adjacent staves is counted once**, over
    the top one of them; the beat lines still run through them all. A count
    syllable that would land on printed words (the staff above's, where the
    engraving leaves no row: 3.5 pt between a staff's words and the next staff on
    a Dorico 5.0 SATB with piano, where 58 of 198 syllables sat on words) is left
    out, and the run prints which (`count syllables left out`); an extender line
    may run behind one. Nothing was free below the staff either: stems and beams
    came within 3.5 pt of the part's own words.
  - **Every run prints a collision report**: each badge circle, caption, why tag
    and count syllable on printed words, an extender line, a dynamic, or (a
    circle) a barline (`Stamper.collisions`). Read it before looking at the pages.
    Songs marked before the report still list a few collisions (a
    count's `1` on a dynamic printed above the staff, the most common; a few badges
    on extender lines or dynamics where no side was clear).
  - A small `Rh` circle marks a part's own rhythm spot; a pale yellow "why" tag sits
    on the highest staff a near-repeat's micro-work touches.
  - **Unison is shaded amber:** a solid box over the parts on the very same notes,
    bar by bar, and a dashed box of the same shade over a part doubling it at the
    octave, as though extending the first. Boxes run from the first sung note to
    the last, one per system and per run of adjacent staves. Two parts only an
    octave apart get dashed boxes if it lasts two bars or more; single bars of
    that are everywhere and are left alone.

### 11.2a Instructor scripts from a director's notes

When a director's emailed notes become a script to read aloud, the voice is a master class run to the
minute: terse, complete imperative sentences, every moment planned. "Fill in" means the missing verbs and words that
make shorthand into speech ("seat belt, tray table" becomes "Fasten your seat belt and lock your tray table"), not chat. No
warm-up lines ("Get a pencil out", "Let's go through..."): assume pencils are in hand. Each point is: who, page and
measure, the fix stated as an action on beats, then scripted "Listen." / "Sing." with the player setting under each. One
point per page, with a score excerpt and the notes in question highlighted, so the reader never looks away to the player.
Every command is a physical action at a place, never a state of mind: not "Expect each tempo change" but "Above the last
beat of measure 47, draw two arrowheads pointing right" (one measure early, where the eyes are before the change), with the
mark drawn into the excerpt.

### 11.2b A review list late in the term: the tricky spots, stated exactly

Near a concert, a review pass covers only what is hard to read even for choristers who read music, not whole songs.
Rank it by a published standard, not a home-made score: ABRSM's sight-singing parameters (Singing for Musical Theatre
syllabus, "Sight-singing parameters" table, grades 1–8; once a feature is introduced it holds for higher grades). Grade
every bar of every part; list the stretches with features the table never allows (semiquaver syncopations, semiquaver
rests, triplets tied over a beat, tritone and major-7th leaps), ranked by how densely they are packed. Say which of your
readings fill the table's silences. Almost-repeats are listed only where the expected note isn't there (a phrase that
stops at the barline this time, nothing on beat 1); "this letter is a bit different" is of mild interest only. Leave out
block-chord letters, exact repeats, easy entries and endings. Say exactly what changes in each spot ("basses 69: 'town' stops at the barline; in 53
it was held a semibreve into 54"), never "it's a bit different". Choristers want the exact answer even where pop rhythms
fall between the notation's cracks; "sing what you like, it won't matter" upsets them. Label each spot with its words so
singers can find it without counting bars.

### 11.3 Not done yet

- A part that divides on its staff (Alto 1 and Alto 2 on one alto staff, for a few bars) is planned as one part: the plan
  doesn't teach the two lines apart.
- A say step's caption with no room beside its badge, that would run on past the next dynamic onto the next bar's badges
  (or sit above, on the words of the staff above), is just "say"; the checklist has the words. Before, it ran into the next
  letter's badges and captions on three staves at once (an SATB with piano, say steps for m70 against J's badges in m71).
- Unisons shorter than most of a letter are shaded on the score but not yet taught
  together in the plan (a letter whose first four bars are S+A+T in unison still
  teaches them one at a time).
- One voice per staff; the marks need a PDF `dorico_reader.py` can read.
- A caption keeps off printed words at its own height (the staff above's words, a boxed letter at a system's start),
  running on past them to the right when neither side is clear. Below the top staff it never crosses the system's
  bracket and opening barline; on the top staff the badge circles also step past a tempo word or boxed letter, and a
  split label steps past a bar number (the Dorico 6.2.40 SATB with piano, 2026-11-16; swept over six other songs' marks, where the
  same rules moved badges off bar numbers and boxed letters and captions off brackets).
- Between the words under one staff and the next staff there can be too little room for a badge (10 pt against 12.6):
  a lower staff's badge then steps right past the word it touches, or left of it, never further than about a word
  (an SATB with piano, m73, G1 on "oh"). An extender line counts as part of its word there, as long as a place
  clear of both is within reach in the badge's bar; otherwise the badge keeps clear of the words alone. A caption
  keeps off extender lines the same way: it runs on past one only when that lands it within about a word of where it
  would go ignoring lines (a caption had run to the far end of a "Doo" line). The badge lifted over a pickup's
  dynamic now counts words that reach into it (the tenor's "Aa" ended 0.5 pt below the bass's badge, which sat on
  it). A part's own "2nd half" label, 12 pt over its line, goes just under the
  words of the staff above when it would sit on them, stepping past a dynamic or bar number there (m58).
- A marked PDF the user has loaded into forScore is not remade when the marks code improves: their hand markings there
  are drawn over the old placements, and a moved badge could end up half under one. Ask which songs are not loaded yet
  and remake only those, keeping the old PDFs in `_build/`. Captions can still collide where systems are tight, and counts crowd in a narrow bar
  of 16ths. With five staves the gap between systems is small: an "everyone" badge, a
  "why" tag and a split label are kept below the words of the system above, and an
  "everyone" badge with no room there joins the letter's row (after the part badges, or
  before the boxed letter at the page edge). Look at every page.

### 10.5 Narrated memorization lessons (`memorize/`)

A lesson video is a script of segments (narration phrases voiced one by one, and sung excerpts of the
song played with its lyric video's lights, `readlights.py`), laid end to end by `lesson.Lesson`, which
also mixes (narration matched to the music by integrated LUFS), writes chapters and an `.srt`, and
renders only the distinct frames. The page never moves: no camera, no zoom.

- **Over the lyric sheet** (`draw.py`): words fade or vanish block by block, key words pulse while named.
- **As a story map** (`flow.py`): a flowchart instead of the sheet. Everything about the song is in a spec
  file in the song's `_build/` (labels, items, links); `flow.py` has no song content. Items have fixed
  places from the first frame (laid out with everything shown): links draw along their curves, nodes grow
  out of the point their link lands on, leaves fade in. The one movement is a node the script shows away
  from its place (two cards side by side before the card that goes between them) sliding home; no link is
  drawn to it until it is home. A line can be sung on its own (`sing='leaf:ID'`) with its words faded. Leaves
  hold the lyric sheet's rows word for word with the sheet's bold key words, emoji, part tags and lights;
  the parts' colour legend stays on screen. A later chorus is lit on the first chorus's leaves through an
  alias, aligned **word by word**: one chorus sang "believe" on one syllable where another had "be-lieve".
  The alias answers *where* a sung syllable is drawn, never *who* sings it: the highlight's colours are the
  parts singing the later chorus's syllable (a line only baritones and basses sang the first time was sung by
  everyone the second time, and showed two colours). A line sung on its own runs to the end of its own last
  syllable and stops before the first other syllable that starts after that, or its tail plays the next
  line's opening words before the lesson has put them up; other parts' words sung over the line stay, lit
  where they sit.
- **Roman numerals over the words** need the chords analysed from the score (voices and accompaniment):
  count a pitch sung by several parts at once once (unison voices otherwise drown the chords), take the bass
  from the downbeat, and list every chord whose fit has a near rival of the other major/minor colour, then
  judge those from the score (a suspension over a pedal fitted as a minor iii7). A verse in the relative minor
  is analysed in that minor, or its numerals read wrong. A chroma check against the recording only catches
  gross errors: chords with the same notes (Gm7, B♭6) tie, and sung melody notes pull every span.
- **Section kinds live in the lyric sheet plan** (`"kind"` on each section), which the lyric videos also
  shade by; `draw.Sheet(plan)` reads them there. An older lesson's song file may still pass a dict (section
  key -> kind, a repeated heading keyed "Chorus 2", "Chorus 3"), which wins.
- **Plates before the audio** (`python3 -m memorize.plates PLAN.json`, into the song's `_build/plates/`): the
  lyric video's page unlit and with nominal lights (the lyrics file's tempo marks, all parts and one part's
  view), and the lesson's states over the sheet: the whole sheet; each section spotlit, the rest darkened;
  key words only (a key word's syllable copied plain into another row is not shown: only words set bold);
  pictures only (a placeholder chapter strip, equal shares). The header (title, centred label) is fitted once
  per song to every label its frames show, so nothing changes size between frames or chapters. Each build checks that every row
  of the plan is drawn, every section has a kind and shade, no section box overlaps another or leaves the
  screen, no word leaves the screen or its section's box, and that the lyric plate is the lesson's full sheet
  apart from the strip and scale (compared after scaling and a 2 px blur). On the first lesson's song the
  plates matched the delivered lesson's frames above the strip to a mean grey difference of 0.07–0.15.
- **Lights read from a lyric video** (`readlights.py`) are measured against each band's own unlit colour,
  the lightest it is in any frame: on a page shaded by kind, "differs from white" read every chorus as lit.
  On an older white-page video it gives the same lights as before, frame for frame.
- **Checks** (beside the first lesson's: excerpt places by cross-correlation, a frame at each light change,
  LUFS): every sung syllable has a place on the map; every taught row is in exactly one leaf; no box overlaps
  another; **no connector passes through a box it doesn't join** (an arc to a far column cut the corner of a
  taller leaf in between); every item is revealed before the first whole-song pass.
- **Check highlights against the source, not against the code that draws them.** For every light frame of
  every sing, rebuild what should be lit from the lights file and the score's parts (place through the alias,
  colours from the sung syllable) and compare it with the view, place and colours both; every lit word is on
  a leaf fully on screen (the one exception: the lead-in before a line, where the end of the line before may
  sound on a leaf not yet put up, which isn't drawn at all). Every narration pulse is a word the phrase says,
  on the map, on a leaf shown while it pulses (a phrase naming "somehow you will" pulsed "believe").
  A check that only asks "is the lit word somewhere on the map" passes all of these.

## Step 12 — Memorization cards for a repetitive part

For a part that is mostly one rhythm on "doot doo", memorizing by the words doesn't help. What works, after
trying tonic/subdominant/dominant "route maps" (a path bouncing between functions; useful for seeing
the harmony, too much to read in time), is one landscape US Letter page in simplified notation, read in time while
singing. The first one (a TTBB bass part) was built by a script in that song's `_build/` folder (song-specific row
lists; not general code yet). The rules it ended with:

- **Plain bars: stemless heads, one per new pitch, packed.** A bar is only as wide as its heads: no hidden filler
  reserving the width of the notes left out. A bar that repeats the previous bar's pitch still gets its head, so
  every bar is visible. Each bar gets its barline and its own small number.
- **Everything else is written out in rhythm**, with its syllables: words, any other rhythm, held notes, an extra
  note. Include a bar whose rhythm is easy to get wrong on autopilot even if it is "plain-ish" (a dotted figure in
  an intro of long notes). Also write out the plain bar that sits in the same column as a written-out variant: the
  matching rests make the variant's extra note obvious.
- **Extra notes** (a "doo" added on beat 4) are orange with a soft halo. **Optional printed octaves** are cue-size
  heads under the sung note, as the print has them (see 1.2 on reading sizes).
- **Bar order, no cross-references.** "26–33: same as 10–17" was unreadable in time; draw every bar where it
  comes. The only exception kept was an immediate repeat ("1 more time").
- **Verse passes stacked in shared columns.** Lay each pass of the same blocks out together (one part per pass in
  a single Verovio layout, so measures share widths), then print each staff as its own line in bar order. Looking
  straight down shows the same musical job in every pass. A pass that skips a block leaves blank space there (no
  staff lines, no barlines), not empty measures. Never join different passes with a brace or barline.
- **Narrow gaps between four-bar phrases**, the same columns on every line; a phrase after a gap opens with its
  own barline. A bridge starts a new line.
- **Shade the motifs**: each recurring motif and the bridge its own pale colour, exactly over the staff's height
  (a box that runs past the outer lines has edges that read as extra staff lines). Match motifs by
  pitch name, so a bar with only the low octave still counts.
- **Align excerpts on one line by their staff lines**, not their boxes (labels above push a box down). The intro
  goes alongside the title block, not under it.
- Chord symbols above the staff, from the score's `<harmony>`, each directly over the head where its chord starts. A
  new chord gets its own head even on the same pitch, so no symbol floats over empty space. In Verovio the heads'
  `<duration>` must match their `<type>` (a packed head of duration 1 at 2 divisions is an eighth, not a 16th), or
  harmony timestamps land beside the heads; and a long symbol needs hidden spacer rests after its head, or Verovio
  pushes the next symbol right, off its head. They widen packed bars, so scale the shared layout to the page width
  after adding them.
- Where the part's note differs from the piano's left hand by more than an octave, a faint grey cue-size copy of
  the piano's note beside it, marked "Piano differs".
- Page number, as always, and a version line at the foot ("Version: Mon 9 Nov 2026, 3:18 PM", the time it was
  built), so singers can tell which printout is current.

Verovio details that bit: its SVG is `overflow="visible"`, so cropping one staff out of a shared layout needs
`overflow="hidden"` and the inner `definition-scale` sized to the whole system; self-closing `<g .../>` must be
skipped when matching group nesting; `size="cue"` on `<type>` draws cue heads.
