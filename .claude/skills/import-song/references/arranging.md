# Arranging, levelling and the piece file

## The piece file

One YAML file per arrangement, in the batch folder (and later `content/pieces/`):

```yaml
# Header comment: what the piece is, where the notes came from, and what you changed
# (simplified bars, octave moves, cut sections, and why).
title: Minuet in G
composer: Christian Petzold
genre: classical           # folk, hymns, kids, classical, pop; studies = our own music for the map
level: Level 2             # your estimate, shown to people; the analysis decides unlocking
hands: RL                  # R, L or RL, as the student plays it
phraseBars: 4              # rewind phrases: 2 bars at Level 0, 4 from Level 1
song: minuet-in-g          # several arrangements of one song share this…
songTitle: Minuet in G
version: Intermediate      # …and each has its own version name
source: {site: …, url: …, id: …, file: …}
license: {composition: public-domain, edition: …, evidence: …}
tempoSource: "…"           # where the 100% tempo came from (below)
play: melody               # optional: the score has more voices (a hymn's four parts); the child plays the top line
media: {vocal: yue2, backing: kids}   # optional: the make-media skill's choices (default: from the genre)
abc: |
  X:1
  T:Minuet in G
  M:3/4
  L:1/8
  Q:1/4=100
  %%score {RH LH}
  K:G
  V:RH clef=treble
  V:LH clef=bass
  [V:RH] |: d2 GABc | …
  [V:LH] |: [G,B,D]4 A,2 | …
```

ABC features the build understands:

| Write | Means |
| --- | --- |
| `!1!C` … `!5!C` | A printed finger number (kept; the generator fills the rest) |
| `w: Twin-kle twin-kle` | Lyrics under the notes above, one syllable per note; `w:` lines for later verses go under the repeat. A tied-to note takes a syllable too: write `_` there to hold the one before (`G3- \| G3 \| c c c` is `stream,_ mer-ri-ly`), or every later word lands a note early (the build warns) |
| `"C" C2 "G7" G2` | Chord symbols (the chord pad plays them when there are no stems) |
| `{g}A` | A grace note, drawn, not scored |
| `(3ABc` | A triplet |
| `"_L"B` | This note is played by the left hand, though it's on the upper staff (`"_R"` the other way) |
| `[K:clef=treble]` | A clef change partway through a staff |
| `\|: … :\|`, `[1 … :\|[2` | Repeats and first and second endings |
| `Q:1/2=60` | Tempo in any beat unit |
| `%%score {RH LH}` | The grand staff: the first voice is the right hand, the second the left |
| `.C`, `!>!C`, `(C D E)` | Staccato, an accent, a slur (v0.58; read for songs above Level 0): drawn, and played by the app's piano |
| `!fermata!C` | A fermata |

Header fields for what ABC can't carry here (v0.58): `dynamics: {1: mp, "8:3": ff}` (from a bar, or
"bar:beat"), `pedal: [[1, 4], [5, 8]]` (the damper pedal down at the first bar's start, up at the
last bar's end; "bar:beat" for either end), `marks: {7: "rit."}` (words of expression above the
music). From Level 1 the staff shows only the finger numbers the file writes, so write a hand's
first finger and the finger after each new position, as printed music does.

## Tempo

The **100% preset is the natural performance tempo**: the speed the song is sung or played, which
the child works up to. The app's 90%, 75% and 50% presets are the practice speeds, so don't slow
the written tempo down for beginners.

- **Where to take it from:** the source's own metronome mark if it has one; otherwise published
  recordings (songbpm.com, tunebat.com and getsongbpm.com list them), taking the middle of several.
  A word like "Andante" or "Moderato" on a teaching sheet is not enough. Write the evidence in
  `tempoSource:`, which the parent sees in the review list.
- **Which note is the beat:** a BPM figure counts the beat you'd clap. Compare it with the written
  notes: in 6/8 it's the dotted quarter (`Q:3/8=…`); a song notated in quarter notes but sung two
  beats a bar (London Bridge, Five Little Ducks) is in cut time (`M:2/2`, `Q:1/2=…`). Getting this
  wrong halves the tempo: the first kids' batch came out at half speed that way.
- **Check by singing:** the words at 100% should sound like the song, not a practice run.
- **Leave room for the sung words:** YuE2 runs quick syllables together at a recording's full pace.
  In the first kids' batch the parent slowed three songs to 80–90% of it (Five Little Ducks, London
  Bridge, Row, Row). For a song with quick syllables (eighth notes with words), start at about 90%
  of the recordings, and say so in `tempoSource`.

## Levelling

Run `check`: its **map point** and **featured skills** come from the skill map's constraints (song
analysis, §6.8), and they decide when the piece unlocks. Your `level:` is the description people
see. Use the app's levels (Level 0, Level 1 … Level 10; Level 0 is our own name for the first level; there's no Prep B since v0.58). Never name a method book or syllabus in a
piece, its notes or the review. If the analysis says **beyond the map**, the piece waits for the map to grow. That's fine
for a library batch, but say so in the review.

Rough guide at the early levels:

| Level | Typical |
| --- | --- |
| Level 0 | One hand at a time, then hands taking turns; C position and Middle C position; quarter, half, dotted half, whole notes; hands together over a held note |
| Level 1 | Both hands moving together; the treble staff up to G above it and Bass G; 2nds to 5ths, together too; sharps and flats; the C and G chords (I and V7); C and G positions; staccato, slurs, the pedal; still no eighth notes or key signatures |
| Level 2 | Hands together throughout; one sharp or flat; 3/4 and 4/4; dotted quarters |
| Level 3–4 | Scales in the pieces, broken chords, two-voice textures, a few accidentals |

**The real Level 0 map (`content/skillmap/prep-a.yaml`) is strict.** A song fits Level 0
only with quarter, half, dotted half and whole notes (no eighths); the right hand in C to G and the
left hand in C to G or F to Middle C; steps and skips (a 4th or a wider leap is beyond the map,
except the jumps between Middle C, Treble G and Bass F); hands together only over a held note; and
rests, ties and 3/4 each unlock a unit later. **The Level 1 map (`content/skillmap/level-1.yaml`, v0.58)** adds both hands moving at once, notes from Bass G to the G above the treble staff, 4ths, three-note chords, sharps and flats, and crossing leaps; eighth notes, dotted quarters and key signatures are still beyond the map. Most kids' songs therefore need an **easy Level 0
arrangement** beside the full one (same `song:`, `version: Easy`). Beginner books' trick is to pass
the tune between the hands in Middle C position: put the words under both hands (`w:` after each
voice) and the left hand's turn is sung and shown as melody. Its Twinkle is in G with the low
notes in the left hand, so no F sharp and no leap (`content/pieces/twinkle-twinkle.yaml`).

## Arranging to a level

- **Keep the tune intact** and recognisable; simplify the accompaniment first (block chords to
  single notes, Alberti bass to held chords, octaves to single notes).
- **One idea per arrangement.** A beginner version of a famous piece is usually the theme only, one
  hand, in a comfortable key (C, G or F), 8–16 bars.
- **Stay on 61 keys (C2–C7).** Move low bass notes up an octave where it doesn't spoil the line,
  and say so in the header. `check` warns when a piece needs 88 keys.
- **Several levels of one song** (Beginner, Intermediate, Advanced) share `song:`, each with its
  own `version:`. Make each a real step up, not just longer.
- **Endings**: a cut arrangement should end on the tonic. Add the theme again or a closing bar,
  and say so.
- **Phrases**: `phraseBars: 2` at Prep levels, 4 from Level 1. Rewinds go back a phrase.
- **Fingering**: keep printed fingering from the edition (`!n!`); the generator fills the rest
  (fingeringSource `mixed` or `generated`). Add a finger where the generated one would be awkward:
  it's kept.
- **Chord symbols** in quotes above the melody for melody-only arrangements, so the chord pad has
  something to play. Two-hand pieces don't need them.
- **Lyrics** (songs): one syllable per note, merge melismas onto one note, verses under the repeats
  (or, for a strophic song without repeats, one `w:` line per verse under the same bars: it plays
  once per verse).
- **Hymns**: type all four parts (`%%score (S A) (T B)`, lyrics under the soprano) with
  `play: melody`. The child plays the melody; the media skill's backing plays the alto, tenor and bass.
