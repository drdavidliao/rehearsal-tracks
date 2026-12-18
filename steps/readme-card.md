**PDF → MusicXML.** Attach the PDF and write something like:

```
Convert the attached PDF into a MusicXML file.
```

If there is an OMR attempt (Newzik or similar), attach it too:

```
Convert the attached PDF into a MusicXML file. The attached MusicXML file is Newzik's attempt, in case that helps.
```

**Plan arranging / revoicing.** Attach the MusicXML and write something like:

```
Prepare a BENCH for the attached MusicXML so I can write arranging/voicing instructions.
```

Then click to select a run of beats and type what should happen there.

**Add kludges for Cantai.** Attach the MusicXML and write something like:

```
Make the attached MusicXML compatible with Cantai.
```

This changes the notation to suit Cantai (divided parts split, drum sounds
named). Never print from it.

Then open the MusicXML in Sibelius (sibelius.com) to play it with Cantai
(cantai.app).

**Make rehearsal tracks.** First wait for Cantai to finish rendering: an
export writes only what Cantai has rendered so far, and silence for the rest.
In the Mixer (Play > Mixer, or M), click the gear on each Cantai voice's
strip; the singer's picture on that panel has a spinning halo, and a pulsing
dot beside "Rendering..." sits at its top left, until that voice is rendered.
When every halo has stopped, export one audio file per staff
(solo each staff, File > Export > Audio), put them in one folder with the
MusicXML they were rendered from, connect or attach it, and write something
like:

```
Make rehearsal tracks from the audio files in the Shenandoah folder. The MusicXML there is what they were rendered from.
```

Include the MusicXML: optional, but strongly advised. Without it, a voice
Cantai stopped rendering looks exactly like a voice that is resting, and can
only be asked about; with it, every silence is checked against the score, bar
by bar. Without it, write:

```
Make rehearsal tracks from the audio files in the Shenandoah folder.
```

That is Step 9: check every stem, then per part one predominant-left mp3, plus Balanced, Balanced panned and Balanced 3D tracks, named for
the chorus's posting site. Claude first shows the section each part's files will be
filed under, for you to click and change: the posting site shows a file whose
section it does not recognise to everyone.

**Make follow-along videos.** Once the rehearsal tracks exist, write something
like:

```
Make follow-along videos for the Shenandoah folder.
```

If the MusicXML there is a Cantai learning file, include the print-faithful one
too (the closed score the singers hold is best) and say which is which; the
videos show the print file.
That is Step 10: one mp4 per mp3 used, the score lighting up note by note, rests
included, in each part's colour. The lyric sheet comes with them (10.1): a
PDF of everyone's words (the portrait page to print, then a landscape page), and
beside each video one more of that page, 16:9, with each
syllable lighting up as it is sung. The first time, Claude drafts how the
words fall into sections and rows, names the sections from the music, and picks
a bold key word and an emoji for each row, before rendering.

**Revoice recorded tracks.** With a publisher's practice set for other voices
separated into vocal stems (Ultimate Vocal Remover) in the song's folder, beside the
accompaniment track and the revoiced MusicXML, write something like:

```
Make TTB tracks from the SSA practice tracks in the Shenandoah folder: everything down an octave, formants down a minor third. Soprano 1 is Tenor 1, Soprano 2 is Tenor 2, Alto is Baritone and Bass.
```

That is Step 9.5: shifted, measured, spliced by bars, mixed and balanced by ear-weighted
measures; then the videos as usual.

**Use a human singer's practice set.** When a singer sends finished tracks (Balanced, an
accompaniment track, and a Predominant and Muted mix per part) for a song that already has
follow-along videos, write something like:

```
I got human-sung tracks for Shenandoah; they're in its folder. Make Tenor 1, Tenor 2, Baritone and Bass tracks from them, and the usual videos from the existing ones.
```

That is Steps 9.6 and 10.4: what each mix holds is checked against the score, parts are spliced
from the set's other mixes where needed, and the old videos are retimed onto the new audio
without redrawing a frame.

**Sync a dance video.** With the follow-along videos made and a choreography video in the
folder, write something like:

```
Sync the dance video in the Shenandoah folder to the Balanced follow-along video.
```

That is Step 10.3: the dance retimed to the tracks, stacked above the score, and the
score laid over it with its white see-through.

**Plan note-learning rehearsals.** Put the MusicXML and the score PDF in the
song's folder, connect or attach it, and write something like:

```
Make a note-learning lesson plan for the Shenandoah folder.
```

If the choir already knows the tune (a pop song they have in their ears), add:

```
They already know this one: take the tricky bits down tempo instead of drilling rhythms.
```

That is Step 11: a printable checklist (landscape, two columns) of every
lettered section, in the order to teach it: which part is played first, how
many times (P = play, S = sing), what is a repeat, what is almost a repeat and
why, and the bar to type into Logic for each start. And a copy of the score
PDF with the same steps stamped on it (circled A1, A2 … on the part's staff)
and the unison passages shaded, for forScore.

**Rehearse from the score with the player app.** With the stems, the score PDFs and the MusicXML in
the song's folder, write something like:

```
Set up the rehearsal player for the Shenandoah folder.
```

That is `player/README.md`: build the Mac app and write the folder's `player map.json`. The score
is clickable by the beat, with a choice of parts, tempo, a loop and single-note fixes (one head of a tie on its own, from
the heads' times in the map; a map made before 2026-11-30 gets them from `player/tie_times.py`). Where the folder
has a human-sung set sung natively in the correct octave, the map uses those tracks in preference to Cantai output. The track maker's name may not be in the filenames: look for `(Part) Predominant`, `Accompaniment Track` and `Balanced Voices`. A set may be renamed between copies (one set's "Bass 1 Predominant" is byte for byte its "(Baritone) Predominant"), so compare checksums before calling a part missing. Run `player/pitch_guide.py FOLDER XML check` on every map made from human-sung stems: they're sung freely, and an attack fit can be bars out on slow legato singing while every attack-based check looks fine; the README says how to time such a song by its pitches. Run `player/center_stems.py FOLDER --write` and then `player/balance_check.py` on every such map: separated stems keep their mix's stereo, and in some of the track maker's sets that is the part on the left with all the other voices on the right (a stem then plays the whole choir), in others the part at its seat, which the player's pan doubles. On Windows
or anything else:

```
Read player/PORTING.md and build me a version of the rehearsal player for Windows.
```

`BENCH` in the second command means the clickable beat-grid page: build it
with `python3 -m chorale.bench`, publish it, and read the spans back with
`python3 -m chorale.instructions`.
