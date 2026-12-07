# Media pipeline notes (M8)

Notes from building the media skill (`.claude/skills/make-media/`, `tools/media/`) and running it on
the first batch, five kids' songs (`content/incoming/kids-songs/`, Sep 29, 2026). Each entry says
what got in the way and what fixed it, or what would. They are in the order they came up.

## The batch

| Song | Source (checked against) | Backing | Notes |
| --- | --- | --- | --- |
| Five Little Ducks | NancyMusic.com lead sheet, G major (moved to C) | `kids` | Public-domain status rests on "traditional": no printing before 1930 found. The parent decides |
| The Itsy Bitsy Spider | MakingMusicFun.net lead sheet, G major, 6/8 | `kids` | First printed 1910 |
| London Bridge | MakingMusicFun.net beginner piano, C | `kids` | Four traditional verses |
| Row, Row, Row Your Boat | MakingMusicFun.net guitar sheet (G, 3/4), written in C, 6/8 | `round` | Sung three times; the backing is the round |
| Jesus Loves Me | The Cyber Hymnal's four-part setting, C, marked public domain | `hymn-strings` | Verses 1, 2 and 4; the child plays the melody |

The lead sheets are free for instruction but not openly licensed, so the notes were retyped and the
sheets used only to check them (arch §10.2).

## Issues

1. **Reading the reference scores.** The free lead sheets are PDFs with the notes as graphics, so no
   text or MusicXML could be taken from them. They were read as images, the Cyber Hymnal's at 220 dpi
   to tell the four voices apart. Fine for 8–16 bar songs; a longer piece needs a MusicXML source.
   Hymnary.org's own pages refused scripted fetches (as in the sync probe), but its media links for
   the Cyber Hymnal PDFs worked.
2. **Five Little Ducks' public-domain status.** It's traditional with no known author, but no
   printing before 1930 was found (its fame dates from Raffi's 1982 recording). It's flagged in the
   piece file for the parent.
3. **A hymn needs its four parts for the backing, and the child plays one.** The piece file had no way
   to say "the score has more voices than the child plays". Fixed: `play: melody` builds the child's
   melody-only notation from the full score, and the media skill reads the other voices from the
   full score (`bc.full_notation`).
4. **Rubber Band output 90 ms late.** The words-mode map began with an anchor at 0.05 s (the "Oh").
   After the held-offset trim that became a time-map point at sample 0, and Rubber Band's whole output
   came out about 90 ms late. Fixed: points in the first half second are dropped.
5. **The correcting pass can make things worse.** Fixed: the second pass is kept only when it
   measures better than the first.
6. **The planned bleed check measured the wrong thing.** Measuring the vocal stem in the score's
   rests fails on children's songs, which have almost no rests; the only "rest" was the lead-in,
   where it measured YuE2's timing, not bleed. Replaced by a least-squares estimate of YuE2's
   accompaniment in the vocal's spectrogram, away from the voice's harmonics. It's calibrated by
   mixing known amounts back in (−32 dB as rendered, −22 dB with 10% added). The −25 dB threshold is
   a first guess: tune it from what the parent hears.
7. **The word check was too strict as a pass rule.** A single two-word stretch failed a take that
   was 98% on pitch and 14 ms from the beat, and every song would have rendered a third take.
   Changed: words off the staff fail above 10% or in the first 15 s; a stretch elsewhere is a flag
   for the listen.
8. **Repeated lyrics fool the word map.** The Itsy Bitsy Spider's first and last lines share their
   words, and the lyric aligner put a whole line in the wrong place (1.6 s off). The pitch-DTW map
   was right. Running both maps per take and keeping the better one handles it; the words map alone
   would fail this song.
9. **YuE2 skips the rests after the "Oh".** With a half-beat pickup there are 4 beats of rest between
   the "Oh" and the first word, and YuE2 sang through them, starting about 2 s early. Alignment
   corrects it (the offset is held before the first anchor). A shorter lead-in bar for short
   pickups would give YuE2 less to skip.
10. **Alignment is slow:** about 2.5 minutes per take and map, most of it pitch tracking (pYIN)
    repeated on the same audio. Caching each stem's pitch track would roughly halve it. It runs in
    the background, so it's not urgent.
11. **Short, fast songs are harder for YuE2.** The Itsy Bitsy Spider (36 s, 6/8) needed a third take;
    its first two sang words off the staff early in the song. At its real tempo (issue 12) it passed on the first take.
12. **The first run's tempos were half the sung speed.** The parent heard it at once: "the 100% setting
    sounds like 50%". The tempos had been guessed from the teaching sheets ("Andante",
    "Moderato"), which write these songs in note values twice as long as the sung beat. Published
    recordings put London Bridge and Five Little Ducks at about 100–118 half notes a minute, Row,
    Row at 106–112 dotted quarters, and Itsy Bitsy at 86 dotted quarters. Fixed: new tempos with
    their evidence in `tempoSource:`; London Bridge and Five Little Ducks written in cut time, as
    sung; the import skill's tempo rule (100% is the performance tempo, from a metronome mark or
    recordings) and a `check` warning for a song without a `tempoSource`.
13. **YuE2 is told the felt beat.** It only takes quarter-note tempos. A song in cut time at half =
    100 went to it as 2/4 at quarter = 100 (every length halved), so its style says "100 BPM"
    like the songs it learned from, not 200.
14. **Stale renders and stale media.** Changing a tempo didn't make the old YuE2 renders stale, and
    the content build's media guard compared only the playback length, which a tempo change keeps.
    Fixed: a render made from another score or other lyrics is redone, and the build refuses media
    made at another tempo.
15. **At the real tempos, YuE2 misses more often.** Only Itsy Bitsy and Row, Row passed in the first
    three takes. The others kept the melody but put words on other notes. Jesus Loves Me's first
    take was 96% on pitch and 10 ms from the beat, with 60% of its words off the notes. The
    whole-song word alignment had also drifted on its nine repeats of "Yes, Jesus loves me" (21
    words forced, some placed 4.8 s off). Fixed: words are aligned phrase by phrase in the aligned
    vocal, which can't drift. The take still had most words off, so the check was right. Added
    `--max-takes` to render up to three more seeds for the songs that still fail.
16. **Slip rules counted notes, not time.** The pass rules from the sync probe (a run of 4 notes on
    other pitches; any stretch of words off the notes in the first 15 s) were tuned on slow hymns.
    At a children's song's real tempo 4 notes last under a second, and Five Little Ducks failed six
    takes for slips like that while 93% on pitch and 22 ms from the beat. Changed: a slip fails only
    when it lasts 1.5 s or more; shorter ones are flags for the listen.
17. **The side review page went away.** The parent's review now happens in the app itself (M7:
    Config › Review list), so the separate listening page and test app (`/review/`) were removed.
18. **Batch-wide approval lost songs the parent hadn't heard.** The first review list approved the
    ticked songs of a batch and discarded the rest, deleting their staged files. The parent listened
    to two songs, unticked the others to approve just the good one, and the four unheard songs were
    gone (still on the dev box, so they were resubmitted). Fixed: one list of waiting songs, each
    with Approve, Needs improvement (a note stored for the skills: `import_song.py feedback`) and
    Never allow. A song stays until decided, and a fixed song replaces the one sent back.
19. **The recording's tempo was too fast for YuE2's words (the first parent note).** Five Little Ducks at
    Raffi's pace (half = 100) passed every check, but the parent heard words running together and
    sent it back: "probably 80% of this current tempo". Its eighth-note pairs ("lit-tle", "duck-ies")
    come at about 6.7 syllables a second there. Fixed: half = 80, re-made, resubmitted with the note
    beside it (it passed on the first take). The parent sent London Bridge and Row, Row back the same
    way ("90% of current"): half = 97 and dotted quarter = 94. So for YuE2 to sing the words clearly,
    a song's 100% sits about 80–90% of the recordings' pace. The import skill's tempo rule should say
    so, and the word check doesn't hear slurred words that land on time.
20. **Deleted songs moved into the review area.** The first version kept a separate deleted list, and
    the files in `removed/`. Now "Never allow" and "Delete" both make a song deleted in staging (the
    library holds only approved songs). Under Deleted songs in the Review list it can go back to
    review, be sent for improvement (to be corrected), or be forgotten.

21. **Row, Row still garbled at 90% (the second parent note, Oct 1).** At dotted quarter = 94 the
    kept take passed (6% of words off), but the parent still heard garbled words and asked for
    another 10%: dotted quarter = 85, about 82% of the recordings' pace, the bottom of the range in
    19. Four takes this time (`--takes 4`): one failed on bleed (-15 dB), one on pitch, and the kept
    one (take 2) sang every note on pitch with no words off the staff and 3 ms from the beat. The
    take-to-take spread is wide, so for a song sent back for its words, render four takes, not two.

22. **Vocals for the curriculum songs (the parent's notes, Oct 1).** The parent sent back 43 live
    Prep A songs, asking for vocals (and for Two-Key Hops, words too). The media tool would have
    given 22 of them a strings pad and cello built from the song's own hands (the `pad` default for
    any genre it doesn't know), and By the Moonlight YuE2's own backing (folk). Whether curriculum
    songs get backings is still undecided (Next steps), so they get the vocal alone: a new backing
    style `none`, the default for `genre: studies`, and set on By the Moonlight in its file. The app
    already plays its own piano with stems, so a vocal-only song still has its music; the client
    needed one change to load stems without a backing (v0.30), deployed before the songs went back
    to the review list.

23. **The curriculum songs sang badly at first: 1 of 13 passed.** Three causes, fixed in the tools:
    - *Key:* `tonal_key` chose only between the written signature's major and minor. The black-key
      songs are written in C with sharps, so YuE2 got K:C and a C-major "Oh" a semitone from a song on
      C♯ and D♯. Now, when the signature names neither, the key comes from the notes: the key on the
      last note that holds most of them, sharps for a song spelled in sharps (C♯ major, D♯ minor).
    - *Range:* the vocal sang the left hand where it's written, down to C♯2 (Steady Steps). Each
      phrase now moves by whole octaves into A3–F5 (`yue2.singable`); the checks compare pitch
      classes, so the vocal still matches the staff.
    - *Repeated notes:* Steady Steps ("walk, walk, walk, walk" on one key) has too few pitch changes
      for any 3 s alignment window, so no take could be aligned at all. In the word mode its words
      now place it, and the take is flagged "timed by its words only" for the listen.
    Also: one song with no usable take no longer stops the batch. After the fixes, Ready to Play went
    from 75% to 94% of notes on pitch and The Finger Number Song from 69% to 100%; the two-note songs
    of four bars (Two-Key Hops) are still poor, which suggests YuE2 needs more song to settle into.

24. **The parent's listen to the first 22 (Oct 3): 18 approved, 4 sent back.** What the checks missed:
    - *Tap and Stretch, Shout and Whisper:* the word check had failed them (33–35% of words off) and
      they went to the review list anyway, as "words drift, the check is least reliable on slow
      songs". The parent heard the drift. Above about 25%, the check is right: don't submit them.
    - *Steady Steps, "garbled the last few words":* the last three "stomp"s were 0.3–0.7 s early and
      two of them were placed with low confidence. The word check left out low-confidence ("forced")
      words, so a garbled word counted for nothing; it reported 6%. Now a word the aligner can't place
      counts as off.
    - *Sleepy Owl, the first "whoo" way too high:* the singer sang the song an octave below what it
      was asked, except that one held note, sung where asked: two octaves above the rest. The pitch
      check compares pitch classes, so it passed. The cause was ours: the range fix of item 23 moved
      whole phrases, and that phrase held the right hand's "whoo" and the left hand's next bar, so
      lifting the left hand lifted the "whoo" to C♯5. Now each run of one hand's notes moves on its
      own, and a new check fails a take with a held note (0.8 s or more) sung in another octave from
      the rest (shorter ones are flagged). The second "whoo" sung as "woaaaa" is YuE2's own vowel on a
      long held word: new takes, and the word check now counts such a word.
    Also: twelve seeds instead of six, so a song can be given up to 12 takes (`--max-takes 12`).
    Re-rendered with up to 12 takes: Shout and Whisper passes; Steady Steps (94% on pitch, 6% of words
    off) and Two-Key Hops (62% → 100% on pitch, with the hand-run fix) fail only on bleed, which the
    parent accepted on four songs; Sleepy Owl has every note on pitch and its two held "whoo"s are the
    20% of words off. Those four went back to the review list. Still held: Tap and Stretch (81% on
    pitch at best) and Pointer and Middle (47% of words off). Both are short songs of identical words
    on the same two keys, repeated, which YuE2 keeps blurring; they likely need different words.

25. **The second listen (Oct 4): octaves, and words that stutter.**
    - *Pattern Up, Pattern Down, "down an octave" sung going up:* our range fix again. Moving
      phrase by phrase put the left hand's two phrases (E3, then E2 "down an octave") onto the same
      pitch, so the leap the words describe vanished. Now each hand's whole passage moves together
      when it fits the range (A3–F5), so a song's own leaps stay leaps; only a passage wider than the
      range is moved phrase by phrase. Two-Key Hops' "hop up high" and "hop down low" now go where
      they say too.
    - *Bouncing Ball, an octave switch on the first "home":* the input was right; YuE2 jumped on the
      held note by itself. That take predates the octave check (item 24), which now fails it.
    - *Steady Steps, "a long stuttering 3/4 through":* the left hand's four "stomp"s in a row, the
      same place as the earlier "garbled". Four identical words on repeated notes are where YuE2
      stumbles (Tap and Stretch and Pointer and Middle too), so the words changed: "Big bear
      march-es, stomp-ing feet, boom!".
    - *Tap and Stretch, Pointer and Middle:* new words at the parent's request, a rainy day and a
      rabbit, with no word repeated four times.
    - *A false failure from item 24's word rule:* counting unplaced words as off failed every take of
      Pattern Up, Pattern Down (73%+), because its words are letter names ("E, D, C"), which the
      aligner can't place however they're sung (16 of 22). Letter names are now left out of the share
      and flagged for the listen; take 1 then passed (every note on pitch, 7 ms from the beat).
    - *A take the parent rejected that the checks passed* (Pointer and Middle, "first word gets mixed
      up"): `--skip-take N` keeps it from being chosen again.

26. **Pattern Up, Pattern Down: YuE2 doesn't follow octave leaps, and our tracker couldn't tell.**
    With the eagle and gopher words (the parent's idea), every take sang the words well, but the
    octave check flagged the same held notes in all 24 takes, in both registers (with
    `media: {vocal_octave: -1}`, a new per-song setting, too). A look at the voice's spectrum
    showed why: the pitch tracker read most notes at C2-E2, an octave or two below any real voice,
    so its octaves meant nothing; the spectrum (energy an octave below, at, and above each note)
    showed the singer taking the right hand's climb *down* ("soaring to the sky" an octave below
    "eagle spreads") while getting the left hand's drop right. The octave check now uses the
    spectrum (`align.sung_octave`): on the takes the parent approved (Bouncing Ball, Sleepy Owl,
    Canyon Echo, Row, Row) it finds no octave errors, and on this one 11. The pitch check itself
    compares pitch classes, so the tracker's octave errors never affected it. Up to 24 seeds now.

27. **The Christmas batch (Oct 5): 4 of 15 pass, and fast repeated-note songs defeat both
    alignments.** Ten hymnal carols (backing: their own alto, tenor and bass) and five songs with the
    new `holiday` style. Every backing was on the beat (worst part 6 ms). With up to 6 takes, Silent
    Night, Hark! The Herald Angels Sing, O Little Town of Bethlehem and Joy to the World passed; seven
    more missed only the word check, by a little (11-20% of words off, the limit is 10%), all on pitch.
    Jingle Bells and Up on the Housetop failed in a new way: aligned by pitch, every take was 89-98% on
    pitch and on the beat with 60-80% of words "off"; aligned by the words, the other way round. Both
    are long runs of one repeated note ("jin-gle bells, jin-gle bells"), which the pitch windows can't
    place (note 23's repeated-note case, at speed). Slowing them (half 100 to 88, quarter 120 to 104)
    didn't change it, so the parent's listen decides. For Up on the Housetop the tool had picked a
    words-aligned take 54% on pitch and a third of a second off the beat; `--skip-take 6` chose the
    pitch-aligned one, on the beat. The Gloria run, sung with an "o" on each note, keeps its melody
    (96% on pitch) and fails the word check, as expected.

28. **The Gloria run, sent back (Oct 6): YuE2 had been given one word.** The parent heard the vocal
    stop singing the "o" run too early, with many words off after it. The export joins a word's
    syllables for YuE2's lyrics ("it-sy" -> "itsy"), so the 16 notes of "Glo-o-o-...-ri-a" reached
    it as "Glooooooooooooooooria", with nothing to say it was 16 notes; and a line break at each
    phrase start had cut words in two ("Gloooooooooo / ooooooria", "De / o!"). Now a run on one vowel
    keeps a hyphen before each note in YuE2's lyrics ("Glo-o-o-o-...-oria"; the aligner still gets
    the plain word), and a phrase that starts inside a word breaks the line at the next word.
    Re-rendered: the first take passed (98% on pitch, 7% of words off, against 31-34% before), and
    went back to the review list under the same id.

29. **The First Noel, sent back (Oct 6): "the 2nd half got 1 syllable behind".** The kept take's
    words drifted from 53 s to 91 s, all of verse 2, which starts "They look-ed up": the hymn sings
    the old "-ed" on its own note (the hymnal's "look-èd"), but the export joined the syllables into
    "looked", which YuE2 sings in one. It ran a syllable early from there to the refrain. Now a sung
    "-ed" keeps its hyphen in YuE2's lyrics, as a vowel run does ("They look-ed up"); after a t or d
    ("want-ed") the word already says it. Re-rendered under the same id.

30. **The second round of curriculum vocals (the parent's notes, Oct 6).** 42 more live songs sent
    back for a vocal, like note 22. Five had no words fit to sing and got new ones at the parent's
    request: hens pecking grain (Thumbs Take Turns), a lazy turtle (Warm-up: Hop to the Next Key), a
    short pig reaching for a pie (Warm-up: Thumb Walk), a game of checkers ending in checkmate
    (Warm-up: Checkers), and green aliens hopping to planet Zorg (Space Hops, whose words were the
    letter names). When the Saints ("popular, should have backing") got chord symbols (C, C7, F, G7)
    and the `kids` style; folk's default is YuE2's own backing, which only follows chords it hears.
    Mary Had a Little Lamb, Twinkle Twinkle and Are You Sleeping get the `kids` backing from their
    chords too, as their genre's default.
    - *A little word before a long note: the aligner's miss, not the singer's.* The off words of the
      new songs kept landing in the same places in take after take: "nib-bles on **a** | leaf",
      "wants **a** | pie", "crowned **a** | king". It looked like YuE2 slurring the article into the
      held word, and three songs got new words for it, but Whisper (below) heard "on a leaf" in five
      of six takes: the lyric aligner can't place a word that short (it gives "a" no length at all),
      and counts it off. The words went back as they were.
    - *Mary Had a Little Lamb: 30% "off", every word sung.* Its first take was on every note and
      17 ms from the beat; the aligner put "fleece" before "its", stretched "little" over the start
      of "lamb" (the same note, both starting with "l"), and couldn't place "a". Most of the batch's
      failures were like this: 9 of 43 passed the first run, nearly all the rest on "words off" alone.
      So each take now has a **words-heard check**: Whisper (small.en, the lesson voice's check,
      `tools/media/hear.py`, in the aligner's venv) transcribes the take, and the share of the song's
      words it heard, in order, goes into the take's checks and the choice between takes. Scattered
      words the aligner can't place no longer fail a take when Whisper hears 90% or more of the
      words; a stretch of 1.5 s or more still fails it anywhere in the song (that's a drift, The
      First Noel's kind, which Whisper can't hear because every word is still sung); and a take
      Whisper hears under 75% of fails however its words were placed (a garble the aligner can
      miss). Between 75% and 90% it's flagged with what Whisper heard. Whisper also catches what
      no check did: takes that sing the song again after it ends ("its fleece was white as snow,
      little pig").
    - *The vocal sang on after the song ended.* The packaged vocal kept everything the take sang
      after the last note: Up and Down the Staff had 4 s at full voice past the end, and five more
      had a loud tail. Packaging now keeps the last note's release (0.6 s), fades it out (0.4 s) and
      silences the rest, at every tempo preset, the file's length unchanged.
    - *Two songs whose words fought the notes.* Pony Trot's "Trot, trot, trot, go!" (three of one
      word, note 25's trap) failed 12 takes; "Clip-pe-ty clop! Gal-lop-ing, whoa!" gave a take on
      every note and 15 ms from the beat. C and G Seesaw's "see-saw, see-saw" on four Gs was sung up
      and down like a seesaw in all 24 takes; with "hold it up, then down!" two takes of the next 12
      sang it as written. Words that describe a different tune from the notes pull YuE2 off them.
    - *Repeated phrases still fool the aligner* (note 8): Kangaroo Skips' "space to space" twice in
      a row put the first onto the second in every take, and its 15 s length puts the whole song in
      the first-15-s rule. Submitted flagged, for the listen.
    - *Result:* 37 of 43 pass, 6 go to the review list flagged (The First Noel's refrain runs, Middle
      C Stomp and Drum Beats just under the line, C and G Seesaw's bleed at -22.9 dB, Pony Trot and
      Kangaroo Skips on the aligner's word share), against 9 of 43 on the first run's rules.
    - *When the Saints: a song's own "Oh," was dropped from the word check.* Every take was 61-89%
      "off", from the first word. The export takes the sung lead-in "Oh," out of the aligner's word
      list by dropping every word equal to "Oh,", so the song's own opening "Oh," went too, and each
      later word was paired with the beat of the one before. Now only the lead-in is dropped. Jingle
      Bells and Up on the Housetop have "Oh," in their refrains, so the same bug shifted their word
      check after each refrain: it likely explains their "new way" of failing in note 27 (on pitch,
      60-80% of words off), more than the repeated notes do. Alignments now record the word list
      they were made with (`wordsIn`), and `vocal` aligns a take again when the words change.

31. **The parent's listen to the 43 (Oct 7): 34 approved, 9 sent back.**
    - *New words asked for:* big dinosaurs stomping (Middle C Stomp: "some vocals didn't come
      through"), two girls on a seesaw (C and G Seesaw, garbled), three frog friends croaking high and
      low (Three Friends: "bass" was sung like the fish), a hungry kangaroo hopping home to dinner
      (Kangaroo Skips: the letters and "space to space" mixed up), and the brother still in bed in
      place of Are You Sleeping's "ding, dang, dong", which garbled. Four of the five had been flagged
      by the checks; the words the parent heard as wrong were the ones the checks pointed at.
    - *A wrong letter name, heard by Whisper and let through.* B and C sang "E and G" for "C and G",
      Bunny Hops "to E" for "to D". Whisper had written exactly that, but the letters' share counted
      each as one letter off in a song's worth. Now a letter name Whisper hears as another letter name
      fails the take ("Whisper heard the wrong letter name: E for C"), with Whisper's spellings of
      sung letters ("middle sea", "bee") counted as the letters they are.
    - *Twinkle Twinkle's backing stopped whenever the left hand did.* The parent guessed YuE2 was
      taking the bass notes for the backing; it was ours. Without chord symbols the `kids` backing
      takes its chords from the left hand, and this arrangement shares the tune between the hands,
      so every right-hand half bar had no chord. It has chord symbols now (G, C, D), and the
      notation builder reads them from every part: it had read only the first, so symbols written
      over the left hand's bars were dropped without a word.
    - *The First Noel, "some vocals didn't sing to lyrics": would a FluidSynth backing let YuE2 focus
      on the vocal?* It has one already (the hymnal's own parts on strings and cello); YuE2 always
      sings over an accompaniment of its own, which is separated out and thrown away. What can be
      changed is what that accompaniment is: its style now asks for "a very soft sustained string
      pad, sparse and quiet in the background" and "very clear words", to see whether a thinner
      arrangement gives a cleaner separated vocal. A render now counts as stale when the piece asks
      for a style it wasn't sung in (only the score and lyrics counted before).
      The result: take 8 passed every check (98% of notes on pitch, 8% of words off, every word
      heard), the first take of this carol to pass in 18; one song isn't proof, but it's the first
      thing to try on a long song that keeps drifting.
    - *Choosing between failing alignments.* Bunny Hops and B and C each kept a take's worse
      alignment (85% on pitch with the first word missing; 81 ms off the beat) over its better one,
      on a score a hundredth higher. Takes are now ranked by passing, then the fewest failed checks,
      then the score.
    - *Result:* all nine re-rendered; eight pass, and B and C's take (the letters right, on the
      beat) is over only on bleed, by under 1 dB.

32. **The third listen (Oct 7): 17 more curriculum songs for vocals, and two redos.**
    - *Twinkle Twinkle, "the vocals switch octaves when the notes switch to the bass clef".* Our
      range rule (note 25) moves each hand's passage into A3-F5 on its own. Twinkle's left hand is
      written G3-B3, the right hand D4-E4: one line, as the tune goes. But G3 sits just under A3,
      so only the left hand's passages went up an octave, and the vocal leapt every time the tune
      changed hands. A piece can now say `media: {vocal_line: as-written}`: the whole line moves
      into range, the hands kept where they're written against each other. Twinkle has it, and so
      does Echo Song, whose left hand echoes an octave below (hand by hand, the echo would have been
      sung at the call's pitch). The default stays hand by hand: it's right for a left hand written
      low for the keyboard.
    - *New words asked for:* a butterfly finding flowers (Middle Line D), down to the valley and up
      the hill (Down to Bass C), a little mouse who sees the cat and runs home (Warm-up: Octave Leap,
      which had none), and an echo for Echo Song's left hand ("I sing low, deep and low"). Rain,
      Rain got chord symbols (C, Am, G7) and the `kids` backing.
    - *Middle C Stomp, "great until the last 3 words".* Whisper heard every word of that take; the
      aligner had "stomp" and "home!", the last two, 0.4 s late, and the checks flagged it, but a
      short stretch after the first 15 s was only ever a flag. The ending is what's heard last, so
      words off the staff on the song's last word now fail a take, however short the stretch.
    - *Whisper doesn't hear everything the parent does.* It wrote "pre-twealy flowers" for "pretty
      flowers" and still scored the letters 97%, and it can't hear timing at all. It's a second
      opinion on garbled words, not the listen.

33. **Oct 20: Lightly Row for Allegro, and three songs back.** When the Saints was deleted from the
    library, so Allegro (a concept skill: its pieces feature it by being written for it) needed
    another song with nothing newer than the skills before it. Every library and batch song was
    beyond the map at that point, so it's a new arrangement: Lightly Row (the German folk tune with
    words printed in 1854), right hand in C position. Its first take passed.
    - *Middle C Stomp's ending, sent back a third time.* Each take the checks passed had "Big feet
      stomp home!" sung with "feet" and "stomp" a fifth of a second long and placed with low
      confidence: four short, closed words on four repeated Cs. Three seeds in a row couldn't make
      them clear, which says the words are the problem, not the take: "Big and so strong!" (open
      vowels, a long last word). The same lesson as Pony Trot and C and G Seesaw (note 31): when
      a line fails take after take in the same place, change the words.
    - *Middle Line D, still garbled.* Eleven of twelve takes garbled "But-ter-fly" as the first word
      ("brother fly", "bold up life"), just after the lead-in on quick low skips; it moved to the
      second phrase, behind "Flut-ter-ing wings".
    - *Bass Walk:* new words climbing to meadow views, at the parent's request; the old opening's
      "hill, hill" on two held Gs is gone with them.
    - *Middle C Stomp's new ending sang clearly but wouldn't hold the note.* With "Big and so
      strong!" the words came through, but none of 36 takes passed: nearly every one jumped an
      octave on a held note, sung at C4 or (with `vocal_octave: 1`) at C5. The whole song is one
      note, and YuE2 won't sing a monotone for 20 seconds without leaping. The best take (every word
      on its note, one jump on "so") went to the parent flagged, with Vocals off as the fallback.
      A one-note curriculum song may be a poor fit for a sung vocal at all.
    - *Middle Line D:* "blooms" was sung "blues" in most takes; it ends on "flow'rs" now.
    - *A Whisper failure stopped a batch* (once, likely short of memory beside YuE2): the hearing
      step now tries twice, then judges the take without it.
34. **Oct 20: the second Christmas batch (19 songs, 11 of them Beginner versions).** The batch's own
    problems are in `content/incoming/christmas-2/NOTES.md`; the media's here.
    - *The choice of take preferred a drift to a near miss.* Taking the fewest failed checks first
      chose God Rest Ye's Beginner take with 82% of its words off (one failed check) over one with
      10% off and an octave slip (two), and O Come, O Come, Emmanuel a take 80% off. A take with a
      quarter or more of its words off is one the parent can't use (note 30), so it now comes after
      every take under that, whatever its count (`media.rank`, with a test). That alone then chose
      The Holly and the Ivy's one take under a quarter: 70% on pitch, by the aligner's words mode.
      The take Whisper heard best had 99% of its words heard and was 93% on pitch, with the aligner
      lost on repeated Gs. So a take with 95% or more of its words heard counts as usable too.
      Re-ranked this way, both Emmanuels and Three Ships (Beginner) had better takes (99-100% on
      pitch) than the ones submitted.
    - *The Holly and the Ivy garbled its refrain at quarter = 108* ("the gnarling of the deer", "the
      claying of the berry organ") in every take; at 96 it came through.
    - *"Fa la la" again.* Deck the Halls' Beginner takes were sung clearly (Whisper heard 98% of
      the words in take 1, 98% of the notes on pitch), but the aligner lost its place in nine "la"s
      in a row and called 41-70% of the words off. The Gloria run's problem (first Christmas batch):
      more takes won't fix the aligner, so it goes to the parent flagged.
    - *Beginner versions passed less often than the full ones* in the first round (3 of 11, against
      4 of 8). The quarter-note rewrites put several syllables on repeated pitches ("Glo-o-o-ria",
      "fa la la", "come, let us a-dore Him"), the aligner's known weak spot. The failing songs got
      up to six takes.

35. **Oct 21: Units 1 and 2 again, one hand at a time (v0.40).** 22 live curriculum songs rearranged
    (the right hand alone, then the left, then the hands taking turns) and slowed (Unit 1 to 76 a
    minute, Unit 2 to 84), and two new songs for The hands take turns: every one needs a new vocal.
    - *Three takes weren't enough for the two-note songs at 76.* Sit Tall's three takes were 25-62%
      on pitch with 71-100% of their words off, and the run kept the best of them, unusable (a
      quarter or more of the words off, note 30). The two-note black-key songs were already YuE2's
      weakest (note 23: it seems to need more song to settle into), and the old Sit Tall was kept
      from its fifth seed. The batch was started again with `--max-takes 12`; finished takes are
      reused.
    - *The lyric aligner died on one take and stopped the batch.* Three Black Keys' third take (100%
      on pitch) made `lyric_align.py` abort with `std::bad_alloc` every time, with 10 GB of memory
      free: something in that take's audio, not the machine. The exception ended the whole run after
      11 songs. Now a take the aligner can't read has no word placed, fails the word check, and the
      batch goes on (`align.check_words`).
    - *After 12 takes,* 7 of the first 11 passed. Sit Tall's kept take fails only "the first word
      isn't sung"; Heavy Arms is 88% on pitch (90% needed) and Knock, Knock 83%; The Finger Number
      Song is still unusable (62% on pitch, 67% of its words off), as the two-note four-bar songs
      have been from the start (note 23).
    - *24 takes for the last three:* Mouse and Snail came down to 16% of its words off (take 20).
      Shout and Whisper stayed at 24% (take 7, just under note 30's quarter). The Finger Number Song's
      kept take (21) is 94% on pitch, 6 ms from the beat and every word heard by Whisper, but the
      aligner placed none of "two, three, two, three" on the two repeated keys: the number words
      are like letter names to it. Flagged for the listen.
    - *A curriculum change to 22 live songs can't go to the review list by itself.* The intake takes
      an update to a live song only when the parent has asked for one (Needs improvement on its Play
      screen, v0.27), one song at a time. That suits a fix the parent hears; for a change the
      parent asked for across a whole unit it means 22 requests first.
    - *The parent's listen (Oct 22): three sent back, all a vocal singing more than the song has.*
      Heavy Arms ("the last bar had twice as many vocal words as lyrics": "float up and rest"
      twice), Pointer and Middle ("vocals got offset from the lyrics") and Two-Key Hops ("garbled
      vocals"). Every check had passed them or failed them only on pitch. The Whisper check (note
      26) hears the whole take, where singing on after the end is harmless (it's cut away), and it
      counts the song's letters heard in order, so words sung twice cost nothing. New check
      (`align.heard_in_song`): Whisper on the vocal as packaged, cut where the song ends; a take
      fails when it holds more than 2 words (and 10%) beyond the song's, or under 80% of them. Tuned
      on the batch: Whisper invents lines in a long silence (the packaged file's silent tail gave
      Canyon Echo 20 extra words, and Pointer and Middle its second half twice) and loops when it
      carries its last words forward; its voice filter dropped Canyon Echo's quieter echo lines.
      Kept: the cut without the silence, not carrying words forward, digits read as numbers ("3
      black keys"), and its sign-offs on a recording's end ("Thanks for watching!", "Ciao!")
      ignored. On the batch it fails Heavy Arms (4 extra) and Two-Key Hops (11 extra, 55% heard)
      and passes the 11 kept takes the parent didn't send back. It doesn't see Pointer and Middle's
      drift: the words are all there, late. That one gets a new take, to the parent's ear.
    - *Two Christmas Beginner songs back too:* I Saw Three Ships ("too fast and vocals garbled":
      dotted half = 100, the full version's speed, five notes a second for a first-year player;
      slowed to 72) and Deck the Halls ("some vocals are mismatched from lyrics": Whisper heard
      "Light is the season", "Latroll the ancient yuletide carol"; a new take).
    - *The redo (Oct 23), every take judged by the new check:* Heavy Arms passes (take 24); Three
      Ships (Beginner) at 72 passes on its first take (99% on pitch). Pointer and Middle's take 19
      fails only on bleed (-22.7 dB). Two-Key Hops: the choice took a take at -12 dB of bleed, the
      backing plainly heard, over one at -23 dB, both failing on bleed alone, by score. The ranking
      now takes 0.05 off the score for each dB over the limit (`media.rank`, with a test); it then
      chose take 17, 79% heard in the song ("up on two keys" for "hop"), a word a child would hear
      wrong. Take 7 (100% on pitch, its words exactly as written in the song, 2 dB over on bleed) was
      chosen by hand (`chosenBy` in its choice.json).
    - *Deck the Halls (Beginner): not the fa-la-las, the lyric lines.* Twelve takes; Whisper heard
      97-99% of the words. Counting "la"s in its transcripts suggested YuE2 sang ten to twelve where
      the arrangement has eight; wrong twice over: each "fa la la" is the real song's nine notes
      (the left hand's B the eighth "la"), and Whisper's count of a run of "la"s isn't reliable
      (one take: 8 in one line, 13 in another). The real cause was in YuE2's input: its lyric lines
      break at each phrase, the phrases were two bars (`phraseBars: 2`) and the lines five, so it
      was given "la. 'Tis the season" and "to be jolly, Fa la la la", and mis-sang round the breaks
      ("Tis the season to be joy", "the peril thaw", "holy fire"). Now `phraseBars: 5`, one phrase
      a line; the notes and words unchanged; new takes. Worth checking for every Beginner version
      whose lines aren't a whole number of phrases.
      Result: take 4 (of 12), every note on pitch, 14 ms from the beat, Whisper hearing the lines
      as written but "And we now" and "Why thy tale"; only the aligner's 22% (the "la" runs) fails
      it. Submitted with those two to listen for. The two new songs were
      staged (package 57e4b1c79049); the 22 updates wait. Fixed in the app (v0.40): the Review list's "Ask for updates to several songs" asks for a skill's songs at once, with one note. Deployed with the server's own content (the new map waits for the parent's approvals).

## Results (at the real tempos)

| Song | Tempo | Take kept | Notes on pitch | On the beat, 100% / 50% (median) | Tuning | Checks |
| --- | --- | --- | --- | --- | --- | --- |
| Five Little Ducks | cut time, half = 100 | 2 of 4 | 93% | 10 / 23 ms | +3.5 c | pass |
| The Itsy Bitsy Spider | 6/8, dotted quarter = 84 | 1 of 3 | 92% | 10 / 23 ms | +4 c | pass |
| Jesus Loves Me | quarter = 112 | 4 of 4 | 99% | 8 / 21 ms | +3 c | pass; two short word stretches flagged; the cello 24 ms from the beat (target 20) |
| London Bridge | cut time, half = 108 | 4 of 4 | 91% | 8 / 30 ms | +1.5 c | pass; one short word stretch flagged |
| Row, Row, Row Your Boat | 6/8, dotted quarter = 104 | 2 of 2 | 94% | 6 / 32 ms | +2 c | pass; one short word stretch flagged |

The 50% figures are in the stretched time the child hears (the sync probe had 13–34 ms). The media
is 6–23 MB a song for the four presets. The batch was submitted with `import_song.py submit`; all
five passed the server's intake and wait in Config › Review list (package a55bfcd03029). Still to
come: the parent's listen, which tunes the `kids` style, the bleed threshold and the slip rules.

36. **Nov 10: melismas bent into three live carols.** The parent asked, through Needs improvement,
    for The First Noel, Joy to the World and What Child Is This with their melismas sung as written
    (the melisma probe, `feasibility/melisma-probe/`). No new render: `apply.py` there bent each
    approved take's aligned stems at every preset (the media skill's own take, gain and fade, so a
    rebuild without the bend matched the approved MP3s sample for sample) and replaced the media;
    `import_song.py submit` sent each as an update to its live song (packages 1a9005f70cd2 and
    472077484dd8). Melisma notes on pitch at 100%: 0 to 53 of 57, 4 to 38 of 41, 0 to 23 of 24.
    - *The media skill can't do this yet.* The bend is a probe script, run by hand after
      `media.py package`; a later `media.py package` of these songs would undo it. HANDOFF.md says
      where it goes in the skill.
    - *The stems are stereo; the bend is mono.* Inside each bent melisma the bent mono sum is on both
      channels, the stereo original everywhere else. Listen for the image narrowing on a melisma.
    - *`submit` overwrites the batch's `submitted.json`;* the record of each batch's first
      submission was kept as `submitted.before-melisma.json`.

37. **Nov 11: melismas for the other 21 songs with them (v0.50).** The parent asked for all of them
    in the Review list: 14 live songs ("Add melisma"), and 7 of the second Christmas batch still
    waiting, sent back to "recheck the vocals are good and match lyrics, and then add melisma".
    The live songs keep their takes, packaged again with the bend (`media.py package`, which
    rebuilds a song's media from its chosen take; built without a melisma it gives the approved
    files). The 7 get more takes (to 10, or 5 for the two that passed), every take checked again,
    and the best kept, then the bend.
    - *A quiet phrase came back unbent.* Up on the Housetop's one melisma ("top", just after the
      muted lead-in) measured on its old pitch after the bend: on the whole song, Praat found one
      pitch point in that note where its own stretch gives 59, because its voicing threshold is
      relative to the loudest part of what it analyses. Each melisma is now resynthesised on its own
      stretch of the take, 1.5 s around it, and joined within 1.2 s (inside what was resynthesised).
      The seven songs not yet submitted were packaged again with it; the seven submitted before the
      fix measured every bent note on pitch, so they stand.
    - *The batch stopped half-way when the session ended* (a background job dies with it); restarted
      detached (`setsid nohup`), with each song's approved media backed up first in
      `feasibility/melisma-probe/out/approved/`.
    - *The 7 rechecked (Nov 11).* Words off the staff, take heard → take sent: God Rest Ye (Beginner)
      18% → 9% (a new take, now passing; Whisper heard 92% against 97%); It Came Upon the Midnight
      Clear 21% → 7% (a new take, every word heard; fails only on bleed, -24.7 dB against -25); O Come,
      All Ye Faithful (Beginner) 38% → 27% (a new take, still failing); We Three Kings (Beginner) 10% →
      8% (a new take); We Three Kings 6% (its take was the best). O Come, O Come, Emmanuel kept its
      takes, 41% (Beginner) and 80%, with 98% of their words heard by Whisper and every note on pitch:
      no new take of 10 checked better. The parent said to send those back with the melismas bent.
      With nearly every word heard and every note on pitch, the Emmanuels' "words off" may be the
      aligner losing its place in the repeated refrain (as with "fa la la", note 34) more than the
      singing; the parent's listen decides. Next to try if they still sound wrong: a slower tempo
      (The Holly and the Ivy came through at 96 where 108 garbled it, note 34).
38. **Nov 15: the parent's listen on the Emmanuels and Silent Night.** Sent back: O Come, O Come,
    Emmanuel ("Vocals are mismatched with lyrics. Improve alignment"), its Beginner version ("Some
    vocals are misaligned with lyrics"), and Silent Night, live ("Melisma needs more work during the
    'peace' and 'born' words").
    - *The Emmanuels' words were really off.* Note 37 guessed the aligner was lost; the parent heard
      otherwise. A second measure, independent of the aligner: Whisper's word timestamps on each
      aligned take against each word's written time (abcmap beat × 60 / bpm), matched in order. On
      the full version's take 2, the one sent, the words sat about 2 s behind their notes all through
      (median offset 2.0 s; the other takes -0.1 to -0.2 s): the pitch alignment (dtw) had locked a few
      notes late on the refrain's repeated pitches ("Re-joice! Re-joice!" on held Ds and Bs), where
      pitch can't show where one syllable ends. Whisper's timestamps are rough on singing (30-40% of
      words over 0.3 s even on good takes, and a repeated refrain can pull its matching seconds off),
      so it tells a take that's seconds off from one that's close, not more. Worth building into the
      checks: the words-heard check knows what was sung, not when.
    - *Why take 2 was chosen:* `media.rank` counted a take as usable when Whisper heard 95% of its
      words, however many were off their notes (note 34's rule, for The Holly and the Ivy's 42%).
      Take 2, 80% off and 98% heard, beat take 6, 26% off and 95% heard, on that alone. Now the
      exemption holds only under half off (`USABLE_HEARD_WORDS_OFF`, with a test). On these takes it
      would choose take 8 (39% off, 95% heard, one octave slip) over take 6 (26%): the 25% line still
      decides on fine margins, which a timing measure like the one above would settle.
    - *Next: a slower tempo,* as note 37 suggested: both Emmanuels re-rendered at quarter = 78 (the
      slowest recording in their tempo note; 84 before), up to six takes each. The takes at 84 are
      kept outside the repo for comparison.
    - *Silent Night's melismas were on pitch.* "peace", "born" and "birth" each rise a third over two
      1.2 s notes; the bent second note measured on pitch at 100% and 75% (within 0.1 semitone), the
      step on the beat. What the parent heard is likely how it sounds: the slide between melisma notes
      was 80 ms whatever the note's length, a step where a singer glides on a slow lullaby. The slide
      now grows with long notes, 15% of the shorter one up to 0.2 s at 100% (`melisma.glide`, with a
      test): 0.18 s on "peace"; sixteenths and eighths keep 80 ms. Packaged again from the same take
      and sent back as an update, to compare with the live version. Also possible on long melismas,
      not changed: the bent stretch is mono on both channels (note 36), so a 2.3 s syllable narrows
      to the centre.
    - *What came of it.* At quarter = 78 the full version did worse (every take of six 46-91% off in
      the pitch alignment, take 3's first verse 4-5 s early), so it went back to 84 with take 6 of
      ten (26% off, every note on pitch), chosen with takes 2 (the one the parent heard) and 8 (an
      octave slip, and far off by Whisper's timing) skipped. The Beginner came out better at 78:
      take 6, 35% off, 95% on pitch, one phrase 122 ms late.
    - *Two more faults in choosing, found on the Beginner's takes:* the chooser kept take 3 aligned
      by its words, 19% of its notes on pitch, because Whisper heard 95% of its words; and with no
      usable take, the count of failed checks came before the score, so 83% of the words off with
      one failed check beat 38% off with two. Now a take with its notes off pitch is never usable,
      and among takes that aren't, the score decides (tests for both).
    - *The Beginner's opening line was cut.* Whisper heard "O'er the land of the free and the home of
      the brave" over its first line, in the packaged vocal and in the aligned one before the bend,
      but "O come, O come, Emmanuel" in the raw take. The take sang the line 2.5 s early; the pitch
      map's first point was at 14 s, so one offset held before it and the lead-in mute (before the
      first note) cut the line, and Whisper invented one. When the pitch map's first point comes
      over 2 s after the first note, the opening is now mapped from the words the lyric aligner
      placed there, else from the rough map (`align.head_fill`, with a test). The take re-aligned:
      the voice starts on the first note, "O come, O come" heard, the extra words gone, words off
      38% → 35%, the worst phrase 184 → 122 ms. Worth checking for other songs: a take whose map
      starts late (`map[0]`) with words off "in the first 15 s".
    - *Still for the ear:* "Emmanuel" in the Beginner's first line (Whisper: "we lend you a land"),
      and whether the longer slides on Silent Night's "peace" and "born" sound right.

39. **Nov 17: the full Emmanuel sent back again, "Vocals are shifted from lyrics for many words" (v0.55).**
    - *Where the words were off.* Measured three ways on take 6's aligned vocal: the lyric aligner
      word by word, Whisper's word timestamps, and the syllable breaks (dips in loudness).
      - The "Rejoice! Rejoice!" refrain was on its notes, not what I'd guessed.
      - The off words were "Until the Son of God appear" (6 of 7, 0.6-2.5 s late), the opening's
        "O come, O come, Emmanuel", and the last "O Israel".
      - In that line the pitch follows the score and the loudness dips fall on the written notes,
        but both recognisers hear the words a note late. YuE2 sang the right melody in time with the
        words on the wrong notes, which no time map can fix: moving a word onto its note drags the
        wrong pitch with it.
    - *Other takes, phrase by phrase* (scratch `wordres.py` on every take's aligned vocal).
      - Take 8 sang verse 1 almost perfectly (that line 0 of 7 off) and verse 2 badly (20 of 32 off,
        with an octave slip).
      - Take 6 sang verse 2 well (3 of 32 off).
      - All ten takes sing in the same octave, and the voices are close: the gap between takes on a
        mean-MFCC measure was not much larger than the gap between one take's two verses.
    - *Joined.* `media: vocal_takes` takes verse 1 from take 8 and verse 2 from take 6, joined in
      take 8's breath before verse 2's "O" (59.26 s; 12-21 dB quieter than its singing, at every
      preset; take 6 has no breath there, so it comes in on its "O").
      - Words off went from 26% to 10%, every note is on pitch, and Whisper hears 95% of the words
        (61 of 66 matched against 55).
      - Beat timing is unchanged (13 ms worst phrase).
    - *Two check findings.*
      - The four "O"s were unplaced by the aligner, like letter names, though all were within 0.2 s
        of their notes. One-letter words are now left for the listen.
      - The last "Israel" is placed in the final "-el" in 8 of 10 takes. "O I-" is two vowels with
        no break, and the "-sra-" consonant comes in on time, so the "at the end" failure is the
        aligner's, left as a reason for the parent to hear.
    - *For the ear:* the join at 59.3 s (a change in the voice), "Emmanuel" in the first line (Whisper:
      "the NUL") and in verse 2's refrain ("e'er man you will").

## Level 1 (Dec 3, 2026, v0.58)

The Level 1 map's 83 songs, rendered unit by unit from `content/pieces/` and submitted unit by
unit. What came up:

1. **Every Level 0 vocal was a man's voice.** The parent asked for about half women's voices at
   Level 1. A style asking for "a bright friendly female solo voice" was still sung by a man: River
   Walk's first takes sang the written E4 line at E3 (median 164 Hz), and a voice classifier scored
   them 87% male. Other wordings ("warm female vocal, a young woman singing…", "female vocal,
   bright soprano voice") were sung at the same low octave. YuE2 sings an octave below the ABC
   it's given; with the line written an octave up (`vocal_octave: 1`), the "warm female vocal"
   take scored 100% female, and so did a take whose style asked for a man. So the octave chooses
   the voice more than the words do, and a woman's voice needs both. Fixed: every Level 1 song names
   its voice, the women's with `vocal_octave: 1`.
2. **No way to tell a woman's voice from a man's without listening.** Pitch trackers can't be
   trusted on these voices (they read whole octaves wrong, as with Pattern Up, Pattern Down above) and LPC formants on sung notes
   were inconclusive. Fixed: `tools/media/voice.py`, a wav2vec2 speaker-voice classifier
   (`alefiury/wav2vec2-large-xlsr-53-gender-recognition-librispeech`, revision pinned in
   `common.py`), run in the YuE2 engine's own environment, which already has transformers and the
   GPU; about 10 s per take after the model's first download (1.2 GB, in `tools/.media/hf`). A take
   whose style names a voice must score 60% for it. On the test takes: Level 0's vocals 100% male,
   the octave-up women's takes 100% female.
3. **Melodies to check before arranging.** The web-fetch couldn't find note-level sources for
   Li'l Liza Jane, Skip to My Lou and the Largo theme (abcnotation.com returned 503). Li'l Liza Jane
   and Skip to My Lou were left out rather than written from memory; the Largo theme and Yankee
   Doodle were written from memory and are flagged in their files for the parent's listen.
4. **Unit 1 restarted.** Before the songs went to the review list, their titles and themes were
   checked against the reference's own pieces and changed where they came close; the songs already
   rendered with the old words were rendered again.
5. **The high songs sung by a woman all failed (0 of 17).** Written an octave up, their lines
   reached D6 in YuE2's input; every take was a woman's voice, but 13 to 60% of the notes were on
   pitch. A test on Joyful, Joyful (in G): written as is, a woman's style still sang in a woman's
   voice (99.9%) with a take 100% on pitch; a man's voice did no better. So the octave goes up only
   for a woman singing a middle or low tune. Every song that hadn't passed (50) was rendered again
   with up to 8 takes.
6. **Men's songs sung by a woman.** A few low songs asked for a man and were scored as a woman's
   voice (Old MacDonald 83%, Low Drum 60%): the voice check now fails those takes, so another take
   is chosen.
7. **Words with no note (the parent's review, Dec 4, 2026).** Five Level 1 songs had one or two more
   syllables under the staff than notes (Bouncing Ball's "park", Ping-Pong Match's "net", Climbing in
   D's "home"). The ABC reader drops a syllable past the last note of its line without a word, so it
   was never shown or sung, and the parent heard the ending wrong. Two live Level 0 songs have the same
   fault: Count the Measures ("be-" without "-tween") and Lines and Spaces ("to" without "C"). Fixed:
   the content build counts the syllables written against those reaching a note, and reports the
   difference as a warning (an error would stop the build on the two live songs until the parent asks
   for their fix). The five Level 1 songs were rewritten.
8. **A take with many words off passed (Flower Waltz).** Whisper heard its words, so a take with 36%
   of its words off the staff passed, its 0.6 s stretch at 5 s only flagged; the parent heard
   "misaligned vocals at the beginning". Fixed: a stretch in the first 15 s fails a take, however
   short, when over 25% of the words are off (`wordsOffEarly`). Flower Waltz was rendered again
   without the take the parent heard.
9. **Tunes from memory.** The parent heard London Bridge's Level 1 tune as "not quite right": it had
   even quarter notes where the tune has a dotted "Lon-don", because Level 1 has no eighth notes. It
   now has the real rhythm, checked against a published score, and left the Level 1 map: its eighth
   notes are beyond the map until a level teaches them. Pop! Goes the Weasel had a bar wrong ("the
   mon-key" on three even notes) and was too slow: it was checked against a published score and
   doubled in speed. Joyful, Joyful in G had two notes where "Lord of love" needs three.
10. **A man's tune lifted too high.** Four men's songs failed the voice check on every take, scored
    41-60% male (Yankee Doodle, Old MacDonald, Low Drum, Bouncing Ball), while their pitch and words
    were near perfect. Each was sung around Middle C (220-263 Hz); every man's take that passed was sung
    at 135-195 Hz. The export moves each passage by octaves into one range for every voice, and two
    notes just under it (Yankee Doodle's G3s) lifted the whole tune an octave. Fixed: a style asking
    for a man is moved into G3-C5 written (about G2-C4 heard); the songs already passing are unchanged.
    Bouncing Ball, sent back for its words, also became a duet: a woman for its high bars.
11. **Songs with rests between sung notes.** A Hat on the Line (77% of words off) gives YuE2 the
    right line with its half rests, but YuE2 sings on through rests. Such songs need more takes, or
    the parent's ear on the best one.
12. **A word said wrong.** The parent heard "centipede" end in "ped" (Tiny Steps) and "shining" come
    out as mixed-up syllables (Big Moon). YuE2 reads whole words from the lyrics and times them by the
    syllables, so its pronunciation follows the spelling. New: `media: {sing: {word: sung-spell-ing}}`
    gives the singer its own spelling ("cen-ti-peed", "shy-ning"); the words shown and checked keep the
    real one.
13. **Songs sent flagged.** Six songs came close after 14-16 takes (under 25% of words off, pitch
    right) and went to the parent flagged, with where to listen in the package notes: Old MacDonald,
    Summer Storm, Starlight Waltz, Twin Trains, D Position Dance, A Hat on the Line.
14. **Joined words read wrong.** The lyrics YuE2 reads join a word's syllables, so "Chug-a" became
    "Chuga" (sung "choo-ga") and "E-I-E-I-O" became "EIEIO". The sung spelling handles both
    ("chugg-a"; "ee eye ee eye oh", spaces keeping syllables apart). Flower Waltz failed 24 takes with
    its first words drifting: "flow-ers" is often sung as one syllable. Its words became "Ro-ses,
    dai-sies…". Choose words whose syllable count is never in doubt.
15. **Words simplified after 16-24 failed takes.** Paper Boats ("to-ward", one syllable or two),
    Open Fifths ("hum-ming un-der the tune"), Home and Away ("Dom-i-nant", heard as "Don't need an
    end") and Wild Horses ("run, run-ning free") got plainer words. Shooting Star and Bells in the
    Valley went to the parent flagged: one late last word, and a man's voice at a man's pitch that
    the classifier gave 55%.
16. **A take with no words placed stopped the run.** Jellyfish Ride's take 3 gave the word aligner
    nothing to place, and the empty result crashed the word check, ending the render after three
    takes. Its notes on pitch were empty too, which stopped the verdict and the take's printout. Fixed:
    such a take counts every word as off and no note on pitch, fails, and the render goes on.

17. **A syllable on the held half of a tie.** In Row Your Boat (with the C chord), "stream" is tied
    from bar 7 into bar 8. An ABC `w:` line gives the tied-to note a syllable of its own unless `_`
    holds the one before, so "mer-" landed on bar 8's held G: shown there, and dropped when the vocal
    tools merged the tie, so every later word was sung a note early and the last held C became a D.
    The parent heard it twice. Fixed with `stream,_`, and the content build now warns about a
    syllable on a tied-to note (no other song had one).
18. **A take passed with two words wrong.** Skipping Song's take 19 was heard as "skip the
    cross-town, lose the lines" for "skip a-cross town, o-ver lines" and passed (7% of words off,
    95% heard): the words check compares letters, and those are close. The parent sent it back.
    Repeated words ("skip, skip, skip a-long, skip a-cross") made most of 24 takes add or drop a
    "skip"; the one take with every word right (take 12) failed on pitch. The line the parent named
    became "hop through the town" (four syllables, as before). Read the heard words of a passing
    take, not only its scores.
19. **Two curriculum songs with words had never had a vocal.** Hot Cross Buns and Joyful, Joyful
    (Level 0) date from before the media skill (M1) and were never rendered. Nothing in the build or
    the review list points out a song with words and no media, so the gap went unnoticed until the
    parent asked about it (Dec 5, 2026). The two wordless warm-ups (Quick Fist, Tied Pattern) need no
    vocal. Both were rendered and passed on the first two takes. Being live, they could only go back
    to the review list after the parent's Needs improvement on each: intake refuses a library id
    without an open update request. A content-build warning for a song with words and no
    `content/media/<id>/` would catch the next one.
    The first requests landed on the wrong versions: tapping a song's card opens its
    furthest-along version (here Left hand, Letter names), so Needs improvement under Song and
    settings asked for those, with the note "All versions need vocals". A request covers one version
    only; the version buttons under the card open the others. The card's "with singing" also speaks
    for that one version, which hid the missing vocals.
