# Picking notes for the arrangement on the player: walkthrough, version 2 (built 2026-12-22 in pick.js, pick.py, pick_sing.py)

## What the built page adds to, or does differently from, the walkthrough below
- Staves are numbered from top to bottom, and the numbers are part of their names. Every stretch carries the whole trip, "4 → 9", at both ends, the same words in both places: a lone "→ 9" or "4 →" was misread.
- Notes missing from the source are a cooler color. For a voice, missing means its pitch is not sounding in the source's voice parts as the note starts. For the piano, it means the exact pitch is not in the source's piano part at that moment.
  Which staves are the source comes from the staff list in the picking file. "Missing" speaks of that source only, never of a recording nobody has checked. `check_new.py` derives the marks again from the file.
- A draft note rounded to the chord stands with small ceiling or floor corners, and the unrounded note is drawn faint beside it.
- The staff names are the listen buttons: headphones when heard, headphones with a slash cut clear of them when not. Click switches one, double-click leaves only that one.
- A stretch where the tune sings and the arrangement is still empty has a dashed box with "?" (it was a small square, which two fresh readers could not read).
- A hand-moved note has a ring and its distance; a run moved together shares one tag.
- The legend shows each mark as a small before → after picture. Play, pause, stop, record, repeat, speed and size have pictures as well as words, so the page can be followed without reading English.
- The history keeps the name of whoever made each change ("you", "Claude", or a helper's name).
- Pages turn: ‹ › at the bottom right (Page Up, Page Down) move by as many whole lines as fit, and say which bars show. Playback turns the page too, at once, without sliding. The wheel still scrolls.
  A pick can start on one page and end on another: click the first note, turn, click the last.
- Playing on: after a change, playback stays where it was.
- Tested with fresh readers given only a screenshot, once with its words replaced by letters they could not read: both got the three groups, the colors and "4 → 9". The rest is what the picture legend is for; it has not been put to a fresh reader yet.

## The held chords
One more draft, a grand staff of every note of the current chord (G2 to B4), held until the chord changes (`chord_staff.py`, from the chord symbols). Its treble clef is the drop-octave one of the singers' parts, so a note stands at the same height in both.
- It sounds in a steady tone for as long as it is written. In piano it died away within two bars and seemed to be muted.
- It starts muted; "Everything" or its own headphones turn it on. It has no "missing from the source" color: it is a palette, not a proposal. A note picked from it gets the usual color in the part.
- With a singer's part pressed, pointing at a note rings it for the whole chord, shows a faint copy on the part's staff, and names it with its interval to the tune and the other part.
- A click gives the part that note on "ooh" for as long as the chord lasts, and plays it at once: first alone, then from the note before, held in a steady tone, over the tune and the other part in quiet piano (at most three bars; a part that copies the tune is heard once). All in piano, the moving tune buried the held note. Only that note of the block is striped.
- A click fills only beats that are empty or on an ooh, and says so. Dragging along the note takes just those beats and replaces words.
- Next chord, another pitch: the same ooh goes on, slurred. The same pitch: tied. After a rest: a new ooh. "New ooh" makes the note start afresh. The ooh/aah switch changes the line of oohs it is in, up to the next rests.
- Up and down arrows step the last pick through the chord. Another click on the chord replaces it, the same note again takes it off. White grips trim it. Erase leaves the rest of a held ooh.
- Piano pressed: a click takes the whole block.
- The score needs about 3 s to be drawn again, so a picked note is drawn over the old picture at once and the next click need not wait.
- An ooh is sung as a breath of its own: run together with words, DECtalk refused some phrases, and one on the same pitch had no audible start.
- `picks.json` keeps the list of staves, so a staff added later does not shift what earlier picks point at.

## Whatever is on is plainly heard
Nobody should have to wonder whether a switched-on staff is working. No sound here is set so low that it could pass for broken, neither a staff in a mix nor a note under a preview.
Nor is it loud: chords and pianos support the voices. Noticeable is enough.
The mixer lifts the pianos and held chords for this (`mixed` in `serve.py`); `check_audible.py` measures every staff against the rest in every preset. Run it after any change of a sound or a level.

## Saving copies
Every change is saved as it is made. "Save score + scratchwork" also writes two dated MusicXML files into `saved/` beside the heard folder, and never over an earlier one: the arrangement alone (parts named Part I, Part II, Piano, with chord symbols and tempo), and every staff as on the page. `check_saved.py` reads them back.

## The controls
A column at the left, so the music has the whole height; ‹ folds it to Play, the pressed tool and Undo. The hint has a fixed height, so no button moves while you work. Under 700 pixels of window width the controls go on top.

The page shows, line by line, the original staves, the draft staves, and the arrangement staves (Part I, Part II, Piano), which start empty.
You fill the arrangement by picking stretches of the staves above it, then move single notes. Version 2 answers a fresh reader's critique (end of file).

## The tools
A row under Play, one always pressed. Every color has a pattern too.

    Listen | Pick for: Part I (orange, solid) · Part II (blue, stripes) · Part I + II (both) · Piano (green, stripes leaning the other way) | Move notes | Copy to… | Erase | Undo: Part II, bars 10-11

- Listen is pressed when the page opens, and does what the page does today. Esc comes back to it.
- With any tool, the strip of bar numbers above each line still plays from a bar (click) or repeats bars (drag). Space plays and stops.
- Empty arrangement staves say, in the first line: "Press Part I above, then drag along any staff."
- Moving the pointer over a staff rings the note a click would take and names the staff.

## A stranger can read one screenshot
The page has to explain itself to someone who has been told nothing, in a single picture:
- A heading over each group of staves: "THE SONG as published", "DRAFTS filled in by a program following my written rules", "MY ARRANGEMENT each stretch chosen by hand from the staff with the same color".
- Every stretch has its color and pattern twice: on the staff it was chosen from, and on the same beats of the part it went to.
- A note moved by hand is ringed, with its distance: "+5".
- Nothing about the drafts is hidden: the heading says a program filled them in.
- The pointer is a pencil in the color of the pressed tool. In Listen it is the plain pointer.
- Test before it counts as done: a fresh reader gets only the screenshot and says who decided what.

## Picking a stretch
1. Press Part II. The line under the tools: "Drag along a staff, or click the first note and then the last. Those notes go to Part II."
2. Drag along a source staff. The stretch fills with Part II's stripes; a box by the pointer says "2 Thirds up to Part II, bar 22 beat 1 to bar 23 beat 1". Notes in Part II that would be replaced are outlined.
   The page scrolls by itself near the edges. Or: click the first note, scroll as far as you like, click the last note on that staff. A click alone changes nothing. Enter after one click picks that one note.
3. Let go. The notes stand on the Part II staff, with the words. They sound at once: that draft has already been sung. The stripes stay on the source, so the page shows where each stretch came from.
4. Wrong? The last pick keeps handles at both ends to drag, and a button "Same beats from another staff". Letting go outside the window ends at the last striped note. Esc during a drag cancels.
- Whole notes only, tied notes in full, rests too. Where a new pick cuts an older held note, that note ends there, and the message says so.
- Piano takes both hands; a small switch gives "right hand" or "left hand" only. Voices cannot go to the piano staff.
- The small dim head beside a bright note is not picked. An empty stretch: "2 Thirds up is empty in bar 3. Nothing changed."
- The arrangement staves are sources too: with Part II pressed, dragging along Part I copies from it.

## Moving notes
1. Press Move notes: "Click a note in Part I, Part II or Piano. Then the up and down arrows."
2. Click a note, or drag along several. A box says "Part II, bar 22 beat 1: F3, a major third below Original voice", with − semitone +, − octave +, As picked, Respell.
3. Up and down arrows: a semitone. Shift with them: an octave. Several notes move together, by semitones or by steps of the key (a switch in the box).
   Each move plays the selected notes in rhythm with Original voice, in a piano sound. "+4" Enter: "4 semitones up from here: A3 to C#4".
4. Keep as A, then try something else and Keep as B, up to four. Clicking a letter puts that version back, notes and sound. The letters stay with those beats, tomorrow too.
5. Left and right arrows: the note before or after. Esc lets go. If the selected note is off the screen, the first arrow press only scrolls back to it.
- The originals and drafts never change.
- The piano plays moved notes until Paul has sung them (about 5 s). "Piano for now" stands over those beats until then.

## Copy to…
Drag along Part I or Part II (or both), then type the bar it should start at: "Bars 21-36 to bar 59". The words come from the tune at the new place. If the tune's rhythm differs there, the page names the bars and copies the rest.

## Erase
Drag along an arrangement staff: those beats become rests, both hands on the piano unless switched to one. Held notes end at the edge. A click alone erases nothing.

## Hearing it
One press each: Arrangement, Sources, Everything. The separate part buttons stay.

## Undo, saving, tomorrow
- Undo names what it will take back and whose it was (yours or Claude's). Ctrl or Cmd Z too. The history is saved.
- Select any stretch of Part I, II or Piano: "Earlier versions" lists what stood there before, without undoing later work elsewhere.
- Every change is saved at once, also as MusicXML. Claude reads and can edit the same file. The page reopens at the last change. Bars where Part I or II is still empty while the tune sings have a small mark in the number strip.
- If a draft is made again after you picked from it, your picked notes stay as they were and its stripes turn dashed.

## Left out of the first version
Changing rhythms or words, adding a note where the source has a rest, three-part chords in one voice. Ask in the chat for those.

## The critique, and where it is answered
Second chorus: Copy to. Comparing: Keep as A, B. Changing your mind late: Earlier versions. Stray clicks: a click only marks. Arrow keys offscreen, undo with two writers, old sound after a move,
drafts doubling the parts, sound while moving, half-bar piano, the seam between two picks, scrolling during a drag, one note late, wrong staff, letting go outside, first opening, "Both", "Clear", "the tune", "+4", tomorrow: in place above.
