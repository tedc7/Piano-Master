# Family Piano Tutor — Implemented Features

A summary of what the app does today, as of [architecture](architecture.md) **v0.63** (Jan 1, 2027). The architecture document has the full design; the numbers in brackets, like (§8.1), point to its sections. This page lists only what's built. What's waiting or not started is at the end.

## At a glance

- A private, family-only piano tutor that runs in a browser on the home network. It needs the family's piano server, but never the internet.
- It listens to the piano (over USB MIDI, or for now through the microphone), scores every note against the written music, and plans each child's daily practice.
- It teaches from a skill map of one-idea skills: 47 at Level 0 and 37 at Level 1 (v0.58; Level 1 in the app since Dec 4, 2026, once the parent approved all 82 of its songs). Each skill has a spoken concept lesson and at least 2 practice songs written for it.
- The Journey map stacks the levels, one band each (v0.59), and under each level's name says about how many practice days it takes at the child's own pace, or how many a finished level took (v0.60).
- Children see only songs the parent has approved and allowed for them. Every song, its vocal and its backing reach the parent once, in a single review list.
- The content pipeline runs on a separate dev box with Claude Code and a GPU: song import, sung vocals (YuE2), backings (FluidSynth) and the lesson voice (Kokoro).

## 1. Playing a song (§3)

**The Play screen** shows real notation (VexFlow), not falling blocks, on a staff that scrolls toward a fixed play line. It also has an on-screen keyboard that lights the keys as they're pressed, karaoke-style lyrics with verses, and finger numbers and letter names under the note heads that the parent switches on or off for each song.

**Two modes:** Play (play-along) and Listen (the app plays the song with its vocal and backing). Either one can cover the whole song or a chosen section of bars.

**Smooth automatic rewind** is the main way to practise. When a phrase goes wrong (too many errors, or no notes for 2 beats), the music fades and the staff glides back to the start of the phrase. One bar of count-in follows, then play resumes. Nothing pops up and nothing sounds harsh. A phrase rewinds at most 3 times in one attempt, so it can never loop forever.

**Other practice controls:**
- Tempo presets of 50%, 75%, 90% and 100%.
- Hands: right, left or both. The app plays the other hand on its sampled piano.
- Vocals on/off, chord symbols on/off and the metronome. Each is a choice the student makes once, and it stays the same for every song.
- A Rewind button, and the staff can be dragged to any bar. Play then starts from the nearest bar line (v0.55).
- A section plays once. If it went well it waits at its start with Play ready; if not, the result card appears (v0.48).

**Level 1's marks (v0.58):** staccato dots, accents, slurs, the pedal and words such as rit. are drawn, and the app's piano plays them; from Level 1 only the finger numbers the song's file writes are shown.

**Feedback on the staff:**
- A wrong key is drawn as a red note head where it was played.
- A right key played early or late is drawn in amber, with a dashed line to the written note (v0.39).
- After three wrong keys in a row that are each a written note's key an octave or more away, in the same direction, a hint names the mistake and the clef (v0.44).

**The result screen** shows accuracy stars and timing stars, what the play earned, the trickiest measure and a "practice mode" chip when aids were used. Its buttons are Practice tricky part, Play again and Next. After 3 tries without passing, the main button becomes **Try it another way**, which offers gentler choices: listen first, slower, one hand, the tricky part, see the idea again, or try something else (§8.1).

**Built for the iPad:**
- The screen stays awake during play (wake lock).
- A reminder appears when MIDIWeb Browser's full-screen mode is off.
- Nothing a child taps is placed in the top strip, where taps don't register in full-screen mode.
- Back returns to the screen that opened the song, as it was left.
- A play, a concept lesson or a skip finished during a Wi-Fi drop waits in the outbox and is sent, in order, when the connection returns (v0.62). If the browser's storage is full, it is still sent, and Config › App status says so.

## 2. Scoring (§7)

The scoring rules are fixed and published, so the same playing always earns the same stars and the parent doesn't need to judge.

- **Notes and timing:**
  - Each played note is matched to the nearest unmatched written note of the same pitch, within a timing window for the student's level.
  - Accuracy is the share of written notes played, minus a capped penalty for extra notes.
  - Timing gives full credit for an on-time note and half credit for an early or late one.
- **Stars:** 0.5 to 5, in half-star steps. 3 stars passes a skill, 4 means mastered and 5 means excellent.
- **Practice-aid factor:** each aid (a slower tempo, rewinds, one hand, a section only) scales the score down. Aids are encouraged for practice, but stacked aids can't pass a skill, and 5 stars needs normal conditions.
- **Separate scorers (v0.50):**
  - Notes and timing are the first two, each with its own star row.
  - Held notes and Loud and soft (dynamics, judged loud against soft within the play) run from Level 3, with the MIDI piano only.
  - A skill can name the scorers its pass needs (`passNeeds`).
- **Lesson scoring:** Check questions and Echo cards (play it back) in concept lessons are scored, so theory skills pass from the lesson itself. Rhythm drills are scored on timing only.
- **Latency correction:** a tap-along calibration measures each device's delay, and the result is subtracted from every note time before scoring. The microphone has its own calibration.

## 3. What the app teaches (§6)

**The Level 1 skill map** (`content/skillmap/level-1.yaml`, v0.58) follows with 37 skills in 10 units: legato, staccato, the pedal and both hands moving together; the treble staff up to G above it and Bass G; intervals from the 2nd to the 5th; half and whole rests; sharps and flats; tonic and dominant; the C chord, I and V7; G position, accents, the upbeat and transposing. Its 83 songs are 72 of our own and 11 arrangements of public-domain tunes, sung half by a woman's voice and half by a man's.

**The Level 0 skill map** (`content/skillmap/prep-a.yaml`) has 47 skills in 9 units, each teaching one idea and labelled Notes, Rhythm, Technique, Theory or Musicianship. The map branches: skills fork and rejoin, so a child can move ahead on one branch while still working on another.

**The order follows standard piano teaching:**
1. Pre-staff songs read by letter names.
2. Landmark notes on the grand staff (Middle C, Treble G, Bass F).
3. Middle C position, then C position.
4. Hands together, in Unit 4.

The hands come in one at a time: the right hand alone first, then the left, then the hands taking turns as a skill of its own, then together (v0.40).

**Concept lessons:** each skill has a 2 to 4 minute lesson of cards the student taps through:
- **Explain:** a few sentences of words.
- **Show:** keys and staff notes light up. The staff draws the mark the lesson teaches, such as a slur or a staccato dot, here and on Try cards (v0.63).
- **Hear:** the app plays an example and a contrast.
- **Try:** the student plays it on the piano.
- **Check:** quick questions.
- **Echo:** the app plays a phrase and the student plays it back.
- **Watch:** the card is built; the videos aren't.

Every line is read aloud by a pre-recorded natural voice. **Read it to me** reads a card again, and **Auto-read** is the student's choice for every lesson (v0.34).

**Songs unlock by analysis, not by hand.** Each skill lists what a piece may contain (notes, rhythms, hands, intervals, rests and more). Every song is analysed to find the skills it needs, its place on the map and the skills it features. A song opens when the student has passed all of its required skills but one, and that one is being learned now. Today's Practice and the Songs page use the same rule (v0.47).

**Original content:** the map, the lessons and the practice songs are our own words and music. The build refuses any content that names a reference curriculum (v0.41).

## 4. Guided practice: the lesson engine (§8)

The engine is rule-based and runs on the server with no AI.

**Skill states:** Locked → Current → Passed (3 stars) → Mastered (4 stars on 2 separate days, with good timing). Mastery is a running value, and the Journey and the reports show the best reached, so stars never drop.

**Today's Practice** builds a session from four slots, each with a share of the day's target minutes:
- **Warm-up:** reviews due today.
- **New:** skills being learned. A song for both hands comes one hand at a time first.
- **Practice:** remedies, support practice, polish and tricky spots.
- **Reward:** the student's pick.

Each item has an "Up next" card that gives its reason (Review, New, Tricky spot, Polish, Support, Focus or Your pick) and a big Start button. A session left part-way resumes later the same day, on any device.

**Spaced review and polish:**
- Mastered skills climb a review ladder of 1, 3, 7, 14, 30, 60 and 120 days.
- Skills passed but not yet mastered get polish items.
- A strong play of any song counts as a review of the skills it features (implicit review).
- Several plays of one Review item on the same day count as one review, scored on the best play (v0.37).

**When a skill is hard:**
- **Stuck:** a skill not passed after 6 tries over 2 days is marked stuck. It gets more support practice and short daily contact, other branches keep going, and the parent sees it in the report.
- **Catching up (v0.56):** when 3 or more skills were passed a week ago and still aren't mastered, new skills pause and the time goes to polishing them. One new skill still starts every 4th such session.
- **Waiting for a song (v0.51):** a skill with no approved song never holds a child up.

**Diagnostics** (§8.8) looks for five error patterns in the last 14 days and puts a generated remedy at the front of the Practice slot as a **Focus** item:
- note confusion;
- rhythm;
- hands together;
- position shifts;
- a tempo ceiling.

**Session length** adapts to the student within their level's range (Level 0 10–20 minutes, Level 1 15–25, up to 35–45). Once a week it steps up for a student who finishes their sessions and plays on, or has work waiting with full sessions, and down for one who stops early or ends on weak tries. Days off never shorten it: the first session back after 4 days off is a third shorter, and only a 2-week break steps it down (v0.61). A quick learner who passes a skill easily, with time to spare, gets the next skill whole in the same session, once a day (v0.61). The minutes ring is the last step of the session, so practice is complete only once the ring is full (v0.47).

**Streak:** one missed day in any 7 keeps the streak going (v0.57).

**Generators** (§8.9): reading, rhythm, scale, arpeggio and five-finger drills, all built from passed skills only. A finger-number generator uses scale tables and a least-effort search.

## 5. Progress and rewards (§3 "Rewards", §8.12)

**Song progress (v0.50):** each song has its own record per student. The record keeps the hands it has been played with, the best stars at each hand and tempo, the fastest tempo reached, its stage (New → Hands apart → Learning → Slow → Learned → Solid → Excellent) and each phrase's history. The Songs page and the Journey show how far a song has come ("Right hand done: left hand next", "Learned at 75% · Try 90% next").

**Rewards (v0.36):**
- **The star collection:** each song's best accuracy stars, added up. It grows only when the student beats a best.
- **Medals** in bronze, silver, gold and platinum for stars, streaks, skills mastered, five-star songs, songs played, hours at the piano, and each unit and level.
- **The trophy case** on My Progress, with a bar toward each next medal (v0.54).
- **Moments on the result card,** with a short chime: a new best ("3 → 4½ stars"), a skill passed, a medal earned.

**My Progress** shows the trophy case, skills mastered, star trends, practice days, strengths and "working on" areas, and **Songs I can play**. The parent's report has the same data plus stuck skills, error patterns, the skills behind while catching up, and songs learned by week.

## 6. Free Play and the Songs page (§3, §10.1)

- Every approved, allowed song, grouped by level, with a Favorites heart and each played song's best stars.
- A search over titles and lyrics and a genre filter, which stay at the top while the songs scroll (v0.35, v0.57).
- A locked song shows "Coming soon" and names the one skill that unlocks it.
- The list opens at the student's frontier: the first locked song sits on the bottom row of the screen, with playable songs above it (v0.55).
- Free Play counts as practice. It adds to mastery at a smaller step, to the star collection, to the streak and to the review schedule.

## 7. Parent mode and Parental Controls (§3, §10, §11.1)

- **Login:**
  - The parent's PIN is checked on the server against a hash. Repeated wrong tries lock the login, for longer each time.
  - Parent mode logs out after 10 minutes without a touch, or when the device sleeps.
  - Plays in parent mode are never recorded to a student.
- **Content preview:** every bubble on the Journey opens, so the parent sees each lesson and song exactly as a child will.
- **Students:** add, edit, archive or delete, with per-student settings (auto-rewind, the other hand played by the app, Auto-read and more).
- **Genres and songs:** every genre is blocked for each child until the parent allows it. A rule for one song overrides its genre's rule. The map's practice songs are always allowed.
- **The Review list:**
  - Each song waiting shows its media checks and Claude's notes and opens in the Play screen.
  - Each song gets its own decision: Approve, Needs improvement (with a note), or Never allow.
  - **Approve all** covers a whole package at once (v0.51).
  - Deleted songs stay at the bottom, and intake refuses them from then on.
- **Updating a live song:**
  - **Needs improvement**, in the Play screen's gear menu, asks for a fix to a song in use. **Ask for updates to several songs** sends one note for many songs.
  - The fix comes back as an update, showing what changed, with the live version beside it to compare.
  - Approving the update replaces the song in place, and every child's stars carry on.
- **Content and analysis:**
  - The coverage report shows each skill's practice songs and the other songs that feature it.
  - Each song's analysis can be viewed.
  - After a change to the map, the list shows the songs whose analysis changed.
- **Device settings:** the input (MIDI or microphone), keyboard size, the piano check, the latency calibration and the display offset.

## 8. The content pipeline (§10)

All of the content work runs as Claude Code skills on the dev box. The server only checks, stages and stores.

- **Song import (`import-song`, §10.4):**
  - Converts MusicXML, MIDI, ABC, Humdrum kern or MuseScore exports, then fixes, levels and arranges them, adding chord symbols and fingering.
  - Checks licences: the composition must be public domain and the edition openly licensed, or the file supplied by the parent.
  - Runs the same validator the server runs and writes a review report.
- **Media (`make-media`, §10.5):**
  - A **YuE2 sung vocal** for songs with words, generated from 2 to 3 takes. Each take is aligned to the beat with Rubber Band and checked for pitch, words and timing, and the best one is kept.
  - A **FluidSynth backing** (MuseScore General) rendered from the song's own parts, hymn voices or chords, in a style for its genre.
  - Every stem is made at all four tempo presets.
- **Media refinements:**
  - Melismas are bent onto the written notes after the take is chosen (v0.50).
  - Vocals can be joined from two takes (v0.55).
  - Curriculum songs get a vocal alone, with no backing (v0.30).
  - A woman's or a man's voice, chosen per song, and a voice check on every take (v0.58).
- **Lesson voice (`lesson-voice`, §10.5):** Kokoro-82M (Heart at 80% speed) records every lesson line ahead of time. Whisper checks each recording, a lexicon fixes words said wrong, and the recordings are stored in Git LFS.
- **Intake and staging (§10.7):**
  - Intake checks are deterministic: the format, the range, the licence whitelist and a new id.
  - A melody fingerprint catches duplicates and deleted songs, even in another key (§10.8).
  - Each song is analysed against the deployed map.
  - Staging is kept apart from the library, so a song that isn't approved can never reach a child.
- **The Skill API (§10.9):** the dev box's only way into the server. It is token-based, works on the home network only, and can read and submit. No token can approve, change rules or read student progress.
- **Library (v0.27):** one library of approved songs on the server. The map can name only approved songs; the deploy checks this.
- **Re-analysis:** when a new map is deployed, every song is analysed again.

## 9. Hearing the piano (§4)

- **MIDI input:**
  - Chooses the piano by name and ignores virtual ports.
  - Records each note's time, velocity and pedal, and when each key comes up.
  - Detects which capabilities the piano has.
  - Has a replay adapter for tests.
- **Microphone input (interim, v0.38):**
  - Chosen in Device settings while the MIDI keyboard is delayed. The student's experience is the same as with MIDI: the same screens, scoring, vocals and backing.
  - A custom piano detector hears up to 4 keys at once. It removes room noise, rejects voices, claps and hiss, and subtracts the app's own sound as it comes back through the microphone.
  - It marks each key as sure or unsure, and an unsure key never counts as a wrong note.
  - It was tuned on recordings of the family's keyboard: C2 to B5 are all heard.
  - **Record and send** captures 60 seconds of what the microphone hears for tuning offline.
  - It says so when the microphone is silent (v0.46).

## 10. Platform and operations (§2, §11)

- **Client:**
  - Svelte 5 and TypeScript, with VexFlow for notation and plain Web Audio.
  - Every library and font is served from the piano server, never a CDN.
  - The staff is pre-rendered once per song, so it scrolls at a steady 60 fps on the iPad.
  - One song clock drives the staff, the audio, the lyrics and the scoring together.
- **Server:**
  - Python with FastAPI and SQLite, with numbered migrations.
  - Caddy serves HTTPS by IP address with the server's own certificate authority.
  - It is reachable on the home network only.
- **Devices:** the iPad (MIDIWeb Browser) is the student device, with an M0 device qualification test and a MIDI and latency test page. Chromebook, Android and desktop are also supported.
- **Backup:**
  - The database, the library and staging are backed up together every night.
  - A restore test passed on Oct 5, 2026.
  - Before a database migration, the API copies the database to `snapshots/` on the server and keeps the newest three (v0.62).
- **Fresh install:**
  - The approved curriculum songs are kept in the repo (`content/library/`, 111 songs, with stems in Git LFS).
  - `tools/fresh_install.sh` rebuilds a server from the repo.
- **Logging:** the client sends its logs to the server, and parent mode shows a "Recent problems" list.
- **Reading what was recorded (v0.62):** attempts, the client log and the microphone's recordings need the parent's PIN or the dev box's own key (`tools/dev_key.sh`, `tools/api_get.py`); recordings are files on the server, not rows in the log.
- **Versions and checks (v0.62):** a deploy stamps the app and the API with one build version (the architecture's version and the git commit); every API package is pinned; GitHub runs the deploy's checks on every pull request.

## 11. Another family's install (§11.7, v0.51)

- A second family can run the app on their own Ubuntu server, with no dev box and no GPU.
- Their own Claude Code installs it from `docs/install-guide.md`.
- The song tools are switched off there: no Skill API, Needs improvement or Send back.
- The curriculum songs arrive as **songs from the app**, and every one goes through their parent's Review list.
- Updates come from GitHub only.

## 12. Testing (§11.4)

- **Client unit tests:** the matcher, the scorers, the practice-aid factors and the pitch detector, run against modelled piano sound.
- **Recorded performance fixtures** with expected scores, grown from real attempts.
- **Server tests (pytest):**
  - the engine, unlocking, mastery, review, diagnostics, the generators, fingering, the fingerprint and parental safety;
  - the practice simulator, which runs fast, slow, inconsistent and plateauing learners through 8 weeks;
  - planted error patterns that Diagnostics must find.
- **Browser check (Playwright, `tools/check_app.py`):**
  - a song's whole path, from submission to the review list to approval to the Songs page;
  - a new server's first day.

## Waiting or not yet built

**Built, but waiting for the MIDI keyboard:**
- the keyboard-day checks (`docs/keyboard-day.md`): MIDI accuracy and latency on the iPad;
- the M1 acceptance test with a child;
- fair ratings over 10 test plays;
- the held-note and Loud and soft scorers in real use.

**Still to do at Level 0 and Level 1:**
- a piano teacher's check of the map;
- Level 1's songs through the Review list, then its map deployed;
- scoring legato, staccato and the pedal (the marks are drawn and played since v0.58);
- fading the next-key hint as levels rise;
- varying the song a Review item uses;
- a first sight-reading generator;
- a tuning report from the family's plays;
- re-scoring stored plays when the numbers change;
- slurs and melisma highlighting on the staff;
- scheduling the technique drills.

**Later phases (§13):**
- the static-page cursor view;
- the tempo ramp;
- articulation and pedal scoring;
- long pieces learned by section;
- memory mode;
- record and play back.

**Potential features (§14):**
- the AI advisor;
- concept videos;
- work requests from Parental Controls;
- wait mode;
- a dark theme;
- Bluetooth MIDI;
- headphones;
- support for 61-key and other pianos;
- a colour-blind option.
