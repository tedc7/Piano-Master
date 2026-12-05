---
name: make-media
description: Make the sung vocal and backing tracks for Piano-Master songs and pieces (arch §10.5, M8) - a YuE2 vocal for songs with words, a FluidSynth backing (MuseScore General) from the piece's own chords or parts, aligned to the beat at all four tempo presets and checked - then submit them to the app's review list for the parent. Use for any request to add, redo or restyle vocals, backing, accompaniment or media for Piano-Master pieces or an import batch.
---

# Make media (Piano-Master, arch §10.5)

You make and check; the parent listens and approves in the app's review list. Media for a batch
waits with the batch in `content/incoming/<batch>/media/` until it's submitted with the pieces
(the import skill's `submit`). Nothing reaches a child before the parent's approval.

**First, check this is the dev box that makes songs** (v0.51, `docs/install-guide.md`): this skill
needs the maintainers' dev box, with its GPU pipeline and a piano server whose song tools are on.
Run `grep -q '^PIANO_SONG_TOOLS=on' ~/.config/piano-master/server.env && echo song tools on`. If it
doesn't print `song tools on`, stop: say that this install gets its songs, fixes and lesson recordings
from the app's updates (`git pull`, then `tools/deploy.sh`, then the Review list's Songs from the
app), and that a request for a new song or a fix goes to the app's maintainers. Change nothing.

All commands run from the repo root with `tools/.venv/bin/python tools/media/media.py …`.

## 1. Before you start

- Tools: `tools/media/setup.sh` (FluidSynth, Rubber Band, MuseScore General, the lyric aligner, all in
  `tools/.media/`). YuE2 is the `generate-music` skill's engine (`~/engines/yue2`); check it's ready
  as that skill says. The GPU renders one take at a time: don't run two `make`s at once.
- The pieces must already pass the import skill's `check` (`.claude/skills/import-song/`).

## 2. See what each piece will get

```bash
tools/.venv/bin/python tools/media/media.py plan content/incoming/BATCH
```

The v0.22 decision decides it:

| The piece has | Vocal | Backing |
| --- | --- | --- |
| No words | none | FluidSynth from its backing notes; none for a solo piano piece (the app plays the other hand) |
| Words and backing notes (chord symbols, a hymn's other voices, a round) | YuE2 | FluidSynth, in the genre's style |
| Words and no backing notes | YuE2 | YuE2's own, aligned with the vocal |

Styles (`tools/media/backing.py`): `kids` (soft strings, pizzicato bass, glockenspiel chimes, from the
chords), `hymn-strings` (strings on the alto and tenor, cello on the bass: chosen for Amazing Grace),
`hymn-organ`, `pad` (strings and cello from the chords), `waltz`, `round` (the melody again on flute
and clarinet, entering bars behind), `holiday` (warm strings, harp arpeggios, cello and light sleigh
bells from the chords, the Christmas genre's default; `{style: holiday, bells: false}` without the bells), and `yue2` (keep YuE2's
backing). The genre sets the default; a
piece can choose, in its file:

```yaml
play: melody                 # a full score (a hymn's four parts): the child plays the top line, the rest is backing
media:
  vocal: yue2                # or none
  backing: {style: round, entryBars: [2, 4]}   # or just `backing: kids`
  vocal_style: warm clear solo voice            # optional: a parent's style change for this song
  accompaniment_style: a very soft sustained string pad, sparse and quiet   # YuE2's own (thrown away): sparser can help the vocal
  vocal_line: as-written     # sing the hands where they're written against each other (a tune shared
                             # between the hands; an echo an octave below), not each moved into range alone
  vocal_octave: -1           # the whole vocal an octave lower (or higher), leaps kept
  melisma: hold              # keep the pitch YuE2 holds over a melisma (the default, bend, sings the written notes)
```

**A woman's or a man's voice (v0.58).** Name it in `vocal_style`, and for a woman's voice also
write the line an octave up, since YuE2 sings an octave below the ABC it's given; without the
octave a woman's style is still sung by a man. **But not for a tune already high in the treble**
(around A4 and up): YuE2 can't follow a line written that high, and sung as written it's a
woman's voice anyway:

```yaml
media:                       # a woman's voice
  vocal_style: warm female vocal, a young woman singing with very clear words
  vocal_octave: 1
media:                       # a man's voice
  vocal_style: bright friendly male solo voice with very clear words
```

**Two voices (v0.58):** where the tune passes between a low part in the bass clef and a high part
in the treble, two bars or more each, a man can sing the low bars and a woman the high ones:

```yaml
media:
  vocal_style: bright friendly male solo voice with very clear words      # the first voice
  duet:
    vocal_style: warm female vocal, a young woman singing with very clear words
    vocal_octave: 1          # as for a woman's voice alone (not for a high part)
    beats: [[0, 8], [16, 24]]   # the song beats the second voice sings
```

`make` renders takes of both voices (the second's numbered 101, 102…), joins the best pairs where the
voices change, and judges the joined vocal; listen at each join.

The **voice check** then runs on every take whose style names one (`tools/media/voice.py`, a
classifier in the YuE2 engine's environment, model in `tools/.media/hf`): a take sung in the other
voice fails. **Choose the voice by the notes sung** (the parent, Dec 3, 2026): a man's voice for a song whose
tune lies low, in the bass clef or passing to the left hand below Middle C; a woman's for one that sits
high in the treble (around A4 and up); either for the middle. Balance the batch with the middle songs,
but the register comes first: an even split isn't required. A man's style is sung a few notes lower
than other voices (G3–C5 written, so about G2–C4 heard): a man's tune lifted to sing near Middle C
was classed as a woman's (Dec 4, 2026). A man's take that still fails the voice check: check the
export's `changes` for an octave lift before rendering more takes.

A word the singer says wrong (the parent hears a syllable off): spell it for the singer only, keeping
its syllables, `media: {sing: {centipede: cen-ti-peed}}`; spaces keep syllables apart where hyphens
would join them (`{E-I-E-I-O: ee eye ee eye oh}`). YuE2 reads whole words from the lyrics, with a
word's syllables joined ("Chug-a" reads "Chuga", sung with a long u), so
its pronunciation follows the spelling; the song's words, the screen and the checks keep the real one.

For a hymn, type all four parts (`%%score (S A) (T B)`) and set `play: melody`: the backing then
plays the real harmony.

## 3. Make it

```bash
tools/.venv/bin/python -u tools/media/media.py make content/incoming/BATCH     # run it in the background
```

For each piece: YuE2 inputs (one note per syllable, chords kept, the sung "Oh" lead-in), two takes
(a third if neither passes), each aligned in two ways, heard by Whisper and checked, the best kept;
the FluidSynth backing at each tempo; then levels, the vocal ended with the song (YuE2 often sings
on after it), MP3s and `media.json`. About a minute of GPU and five minutes of alignment per take. Steps can be run alone (`vocal`, `backing`, `package`); finished renders and
alignments are reused.

**The checks** (a take must pass all of them; the best passing take is kept, else the best one,
flagged: a take the parent couldn't use comes last, then the fewest failed checks. Couldn't use: a
quarter or more of its words off (half, when Whisper hears 95% of them), or its notes off pitch. Among
takes the parent couldn't use, the score decides):
- timing: no phrase more than 50 ms off the beat;
- pitch: 90% of notes on the right pitch;
- words: the first word sung; words more than 0.3 s off their notes, or that the aligner can't
  place, under 10%, no stretch of them lasting 1.5 s or more in the first 15 s, and none on the
  song's last word, however short: the ending is heard last (anything else shorter, or later, is a
  *flag*: point the parent to it). The aligner misses short
  words ("a", "the") and same-note neighbours in takes that sing them clearly, so a take whose
  words Whisper hears (92% or more) passes with scattered misses, as long as no stretch lasts
  1.5 s anywhere: a stretch is a real drift (a syllable behind for seconds), which Whisper can't
  hear because every word is still sung;
- heard: Whisper (`hear.py`) hears 80% or more of the words' letters, in order (under 92% is a
  flag, with what it heard: read it, it's what a listener would hear), and no letter name sung as
  another ("E and G" for "C and G": in a song that teaches the notes, that's wrong, not unclear);
- melody: no run of 4+ notes sung on other pitches lasting 1.5 s or more (a shorter slip is a flag);
- octave: no held note (0.8 s or more) sung in another octave from the rest of the take;
- voice: a woman's or a man's voice, as the style asks (60% or more by the classifier);
- tuning: within 10 cents of A440 (the FluidSynth backing is exact);
- bleed: YuE2's backing left in the vocal under -25 dB (it would clash with a FluidSynth backing);
- backing: every part within 20 ms of the beat after starting slow instruments early.

A song whose takes all fail: package the best, say so, and let the parent decide (the Vocals
button turns a poor vocal off). Fast songs fail more often; `--max-takes 6` (up to 12) renders more
seeds, stopping at the first take that passes. Don't submit a take that fails the words check
with a quarter or more of its words off: the parent hears that every time (v0.30). A curriculum song (`genre: studies`) gets the
vocal alone, with no backing (style `none`).

**Melismas (v0.50, arch §10.5 "Melismas").** YuE2 still gets one note per syllable, so a take holds
one pitch over a melisma (one syllable over several notes). `package` bends it onto the written
notes in every preset's vocal (`tools/media/melisma.py`: Praat's overlap-add on the mono sum,
spliced in only where the melismas are, the rest of the take untouched) and prints, per preset,
how many melismas it bent and their notes on pitch before and after. They go in `media.json`
(`check.melismas`), the Review list and `MEDIA.md`. A melisma with no voice there, or where the take
sang something else, is left as sung; many of them in one song is worth a flag for the listen.
`media: {melisma: hold}` in a piece keeps the held pitch. Don't send YuE2 a syllable for each note
of a melisma to make it sing them: tried on Nov 10, 2026, it cost the words on every take. Running
`package` again on a song bends its aligned take again from the start (it never bends a bent one).

## 4. Hand the parent one review, in the app

```bash
tools/.venv/bin/python tools/media/media.py report content/incoming/BATCH     # MEDIA.md: the checks, for you and the notes
tools/.venv/bin/python tools/import_song.py submit content/incoming/BATCH     # to the piano server's review list
```

`submit` (the import skill's) sends each piece with its stems through the Skill API. The server's
intake checks them again and stages the ones that pass; the parent listens in the app, under
**Config › Review list**, where each song opens in the Play screen with its vocal and backing at
every tempo, and shows its checks and flags. Tell the parent what to listen for, especially flags
and anything that failed. Then stop: for each song they choose **Approve**, **Needs improvement**
(with a note) or **Never allow**. No app deploy is needed.

**Songs sent back:** `tools/.venv/bin/python tools/import_song.py feedback` lists the parent's notes.
A note about the vocal or backing ("too fast, the words run together"; "the backing is too loud")
is yours: change the piece (a tempo) or the media (`--max-takes`, a style), run `make` again, and
resubmit that song with `import_song.py submit content/incoming/BATCH ID`. A note about the take itself ("try another rendering", a garbled word the checks passed): render again with `--skip-take N` (the take in its media.json) so that take is never chosen again. It returns to the review
list with the note beside it.

**Words a note off in one verse, right in another take (v0.55).** When the words in a phrase are off
their notes but the melody is in time (the take sang the words on the wrong notes: no warp can fix
that), look at the takes phrase by phrase: one may sing that verse well and another the rest. Name
them in the piece, each from the song beat it takes over (at a verse's start, where there's a breath):

```yaml
media:
  vocal_takes:
    - take: 8
    - {take: 6, from: 76}     # song beat 76: verse 2's first word
```

`vocal` then joins those takes' aligned stems in the quietest spot near each beat (every preset),
checks the joined vocal like a take, and flags each join for the parent to listen to.

## Log problems as you go

Add each problem to `docs/media-pipeline-notes.md` as it comes up: what got in the way and what
fixed it or would (batch folders are never committed, so the notes live in `docs/`). Things to note:
a style that doesn't suit a song, a vocal the checks passed but that sounds wrong, bleed you can
hear. Stop and ask when something blocks the batch.
