# Architecture change log

What changed in each version of [architecture.md](architecture.md), newest first. Numbers in brackets, like (6.3), are sections of architecture.md at that version. Each version's full text is in the file's git history; versions up to v0.25 were saved as separate files named `Family Piano Tutor - Architecture v0.NN.md`.

## All versions

| Version | Date | Summary |
| --- | --- | --- |
| v0.57 | Nov 27, 2026 | From the parent: the first level is Level 0, our own name for it (it was Prep A); the practice streak forgives one missed day in any 7; the Songs page's filters stay at the top while the songs scroll |
| v0.56 | Nov 23, 2026 | From the parent: new skills slow down while a student is catching up, with 3 or more skills passed a week or more ago and still not mastered; Today's Practice gives that time to polishing them, and one new skill still starts every 4th such session |
| v0.55 | Nov 23, 2026 | From family practice: a dragged staff stays where it's let go until the student presses Play; the Songs page opens at the student's frontier, with the first locked row at the bottom of the screen; and from the parent's listen, a vocal joined from two takes for O Come, O Come, Emmanuel |
| v0.54 | Nov 17, 2026 | From family practice: the trophy case's bars fill from nothing to the next medal, as their words count, so a bar no longer looks empty just after a medal |
| v0.53 | Nov 15, 2026 | From the parent's listen: chord symbols no longer drawn as grace notes (26 approved songs cleaned on the server); the take chooser and the vocal alignment fixed for O Come, O Come, Emmanuel; a gentler slide on long melisma notes (Silent Night) |
| v0.52 | Nov 14, 2026 | From family practice: a song chosen for Today's Practice goes Back to Today's Practice; the result card suggests one button in the ready look, with none solid blue; every lesson card fits the screen with Next in sight |
| v0.51 | Nov 14, 2026 | Another family's install: an install guide written for their Claude Code; song tools only on a server that works with a dev box; songs from the app brought into the Review list, and Approve all; a skill waits for a song without holding anything up; Amazing Grace built from its approved copy |
| v0.50 | Nov 10, 2026 | Melismas sung as written (the held pitch bent onto the written notes in the media skill); song progress built, a record per song with stages shown in the library, the Journey and My Progress; the later scorers' first steps: each note's release and velocity, scorers as star rows, held notes and Loud and soft from Level 3, a skill's pass needs |
| v0.49 | Nov 10, 2026 | From a review of the design and the code for learning rate, ease of use and engagement: song progress planned as a record of its own beside the skill states (8.12); where the later scorers stand and the order to build them (7.7); a list of improvements and the melisma probe in Next steps |
| v0.48 | Nov 8, 2026 | From family practice: a section of bars (Practice tricky part, the bars picker, Tricky spot and Focus items) plays once with the usual rewinds and never goes round by itself; played well it waits at its start with Play ready, otherwise the result card |
| v0.47 | Nov 8, 2026 | From the Next Steps list: Back from a lesson returns to the Journey as it was left; the Journey opens centred on the skill being learned; the minutes ring is the session path's last step, and practice is complete for the student only once it is full (the weekly step up also needs the minutes reached); the Songs page opens what Today's Practice may ask for |
| v0.46 | Oct 28, 2026 | From three more key-range recordings: one clear partial is enough from A♯4 up; a microphone giving no sound says so |
| v0.45 | Oct 27, 2026 | From practice sessions: a Check card's Listen question plays its tune on its own, after the question is read; Today's Practice's Start button has Play's ready look |
| v0.44 | Oct 24, 2026 | Microphone keys far from the music count again, drawn where played (v0.42's rule hid a bass-clef song played as treble clef); a wrong-octave hint names the mistake and the clef |
| v0.43 | Oct 24, 2026 | Microphone keys out of reach kept in the attempt (marked) and lit on the keyboard; Record and send from the Play screen, with what the app played |
| v0.42 | Oct 23, 2026 | The microphone ignores keys more than a fifth outside the music's own (singing heard as keys, up to C8, in a left-hand piece on C3 to E3), and a single pure tone is never surely wrong |
| v0.41 | Oct 23, 2026 | Nothing names a reference curriculum: no reference pages or source in the built skill map or on Journey bubbles; general wording in this document; the build refuses content that names one, and local git hooks refuse commits; how the map lines up with its references kept in private notes |
| v0.40 | Oct 21, 2026 | From the first sessions with the curriculum: the hands one at a time (the right hand alone, then the left, then a new skill where they take turns, then together in Unit 4); `turns` in the song analysis; a new song for both hands met one hand at a time first; slower first songs; a bubble's songs in the map's order; lesson-screen fixes |
| v0.39 | Oct 20, 2026 | From the first practice sessions: wrong keys, and right keys off time, drawn on the staff where they were played (wrong keys instead of their note name); held-note feedback to potential features; the chosen Play or Listen button flashes a dashed outline while it waits to start, solid blue only while playing; the result card's buttons always in sight |
| v0.38 | Oct 19, 2026 | The microphone input, an interim stand-in for the MIDI piano (whose purchase was delayed): chosen in Device settings, the same note events, screens and music as MIDI; noise, echo and voice rejection; unsure keys never count as wrong; its own latency offset |
| v0.37 | Oct 7, 2026 | From a review of spaced repetition against the code: a Review item replayed the same day is one review, on the day's best play; Review items open at 100%; polish goes to the skill practised longest ago; replacement items come only from the child's allowed songs; a Song needed note when a skill has no song the child may play |
| v0.36 | Oct 6, 2026 | M10 rewards: the star collection (each song's best), medals in four tiers for milestones and for each unit and level, the trophy case on My Progress, moments on the result card; the mascot and stickers dropped |
| v0.35 | Oct 6, 2026 | M0, M7 and M8 closed; the FluidSynth backing replaces the chord pad and choir voice; the Holiday genre renamed Christmas; the song library's search and genre choice; the Chords button, one choice per student |
| v0.34 | Oct 6, 2026 | The lesson voice: every lesson line recorded ahead with Kokoro's Heart at 80% speed, checked by Whisper, kept in Git LFS; a card read a moment after it shows; Auto-read (the student's choice for every lesson) beside Read it to me / Stop reading; the `lesson-voice` skill |
| v0.33 | Oct 5, 2026 | Dragging the staff to play or listen from any bar (a drag back is a rewind; ahead, practice of part of the song); a Christmas batch of 15 public-domain songs; the holiday backing style (strings, harp arpeggios, cello, sleigh bells) |
| v0.32 | Oct 5, 2026 | The Server session's report: the library in the nightly backup and its restore test passed; a new server also needs the deploy account's sudo and, without Caddy's data, a new certificate root; the install scripts check both; the server's details moved out of the repo into a local config file |
| v0.31 | Oct 3, 2026 | A fresh install: the approved curriculum songs kept in the repo (`content/library/`, stems in Git LFS) by `tools/library_export.py`, seeded on a new server by `tools/fresh_install.sh`; the library in the backup and its restore test |
| v0.30 | Oct 3, 2026 | Vocals for curriculum songs: a vocal alone, with no backing (a `none` backing style, the default for the map's own songs), and the app playing songs whose stems have no backing; YuE2's input in the song's real key and a singable range; repeated-note songs placed by their words |
| v0.29 | Oct 1, 2026 | Daily-use fixes: Back returns to the screen as it was left; one bubble per Journey skill (no lightbulb); pop-ups close on a tap outside; a locked song names the one skill that unlocks it; the metronome one choice per student; finger numbers and letter names switched per song by the parent |
| v0.28 | Oct 1, 2026 | Two of our own studies are never duplicates of each other (the melody check is for imports); words for ten wordless warm-ups through the live-song update flow |
| v0.27 | Sep 30, 2026 | One song library: every song in the server's library through the review list, the map naming only approved songs, the 108 built-in songs seeded once; updating a live song (Needs improvement, the fix as an update, approved in place; Diagnostics on current notes only); library re-analysis after a map change built; letter names under the note heads |
| v0.26 | Sep 30, 2026 | From a review of the code against this document: the file moved to `docs/architecture.md` with this change log; the keyboard decided (88 velocity-sensitive keys, sustain pedal); work requests, vocal-style changes, wait mode, the dark theme, the AI advisor (M9), concept videos and the Level 1 and 2 maps moved to potential features; content loading, library re-analysis, the coverage report and Home's stars described as built |
| v0.25 | Sep 30, 2026 | No links to the reference in the repository (its pages in a private file); one concept per Journey bubble: 46 Prep A skills with one Explain each and their own practice songs (2 to 4, 108 core pieces); concept type labels; skills for ideas the notes can't show; dynamic marks drawn and played |
| v0.24 | Sep 30, 2026 | From the first level's reference: the real Prep A map (16 skills, lessons, 68 core pieces with 14 warm-ups); chords counted by size; pre-staff letter-named pieces; the spine's staff order; intervals, chords, held notes, ties, rests and black-key groups in the song analysis; the tune passing between the hands; Journey units |
| v0.23 | Sep 29, 2026 | From building M8's media skill v1 and M7's approval pipeline on a batch of kids' songs: `make-media` skill and `tools/media/`; the library on the server, the Skill API, intake, the review list, genre and song rules, deletion; `kids` and `round` styles, four-part hymns with `play: melody`; the word and bleed check rules; the tempo rule |
| v0.22 | Sep 28, 2026 | From the FluidSynth probe: backing rendered from notation with FluidSynth and MuseScore General; YuE2 for vocals, its backing only as the fallback; accompaniment-only stems |
| v0.21 | Sep 28, 2026 | From building M6 and preparing for the keyboard: Diagnostics with five detectors and Focus remedies; the drill generator and scale and arpeggio fingering tables; Check and Echo scoring; the app's sampled piano for the other hand; tap-along latency calibration; the song import skill v1 and the melody fingerprint |
| v0.20 | Sep 28, 2026 | From building M3 before the reference arrived and a first hand import of classical pieces: song analysis and beyond-the-map pieces; analysis in every content build; the concept-lesson format; finger-number generator v1; grace notes, tuplets, clef changes, per-note hands, passes vs verses; songs with several arrangements; keyboard size per arrangement; backing for wordless pieces is an open question |
| v0.19 | Sep 28, 2026 | From building M4 and M5 and the practice simulator: students and parent login on the server; content bundled into the App API; a concept lesson for every skill and a Ready-to-learn state; stuck contact alternates section and slower whole piece; bounded New-slot replacement; implicit review after half an interval; sessions fill their time |
| v0.18 | Sep 28, 2026 | From building M1 and M2 and the layout review: display offset is behind the audio clock; plain Web Audio instead of Tone.js; rewind threshold 6 because a wrong key counts twice; built stack recorded; M0, M1 and M2 status; parent as a player and tab-bar navigation; Play and Listen modes with a bars picker and a Rewind button; per-student settings flagged for M4 |
| v0.17 | Sep 27, 2026 | From feasibility tests 2–4 and YuE2 listening: one song clock with a per-device display offset; pitch spelling in the notation; ABC Plus via abc2xml; YuE2 input with one note per syllable, chords and an "Oh" lead-in; named backing instruments; pitch-window alignment with lyric forced alignment; backing level for tablet speakers; Vocals on/off button; YuE2 limitations documented |
| v0.16 | Sep 24, 2026 | From the feasibility tests: HTTPS by IP address with the internal certificate authority; iPad client checks passed (storage, wake lock, audio, speech, video, 60 fps staff); keyboard without MIDI, new keyboard needed; full-screen reminder; status-only top strip; M0-S decision: proceed with YuE2 |
| v0.15 | Sep 23, 2026 | From the v0.14 review: branching skill map; Guided-ready (passed + 1) and library-ready unlocking; stacked aids do not pass; gentle "Try it another way" options and stuck-skill support practice; rhythm skills need timing stars; no minimum practice or daily cap; running mastery with best-so-far; content-change handling deferred |
| v0.14 | Sep 23, 2026 | Skill API for the dev box and parent work requests; tempo presets; smooth automatic rewind as the main practice mode; wait mode optional |
| v0.13 | Sep 23, 2026 | Review changes: server database and home-network model, evaluator spec, practice-aid factor, map-point unlocking, media and video skills with single approval, parent mode, security, backup, logging, testing, later-phase milestones, future enhancements |
| v0.12 | Sep 20, 2026 | Baseline reviewed in "Architecture v0.12 — Review Findings" |

## v0.57 (Nov 27, 2026)

From the parent: "rename the initial level of the Journey map from 'Prep A' to 'Level 0'. We do not want to reuse that name from other sources"; "the practice streak expects perfection - no days missed at all … 1 day grace for the past 7 days"; and "the filter section at the top [of the Songs page] is not sticky".

- **Level 0 (6, and wherever the first level is named):** the skill map, the 117 songs in `content/pieces/`, the curriculum's copy in `content/library/`, the import skill and this document call the first level Level 0. Migration 020 renames it on a running server: the library's and the review area's songs (their rows, `piece.json` files and index, and the level in their notes) and the level and unit medals already earned, whose ids and titles carry the level's name. Level 0 keeps the first level's timing windows and finger numbers shown by default (7.1, 3); the code read the level's name for both. Skill ids (`prep-a.*`) and the map's file name are unchanged: they are stored with each child's progress and never shown. Prep B keeps its name for now.
- **The streak (8.6, 3 "Rewards"):** one missed day in any 7 days in a row no longer ends it. The missed day doesn't count toward the streak; a second within 7 ends it. Today isn't missed until it's over. The streak medals count the streak's practice days.
- **The Songs page (3):** All songs, Favorites, the search and the genre choice stay at the top while the songs scroll. The bar covers the gap below the status strip, so its buttons stay below the full-screen dead zone (v0.16). `tools/check_app.py` checks it.

## v0.56 (Nov 23, 2026)

From the parent: "Currently a new skill is introduced at every Today's Practice - is that correct? … Can the app recognize that condition and automatically slow down introduction of new skill material when the student isn't mastering the previous skills, and let the student continue practice sessions with these other skills until they catch up?" A new skill opened as soon as the one before it passed, at 3 stars once, and nothing looked at mastery: Zippy had 11 of 14 skills passed but not mastered, with none mastered in the last week, and polish was capped at 2 items a session.

- **Catching up (8.1, new):** a skill passed 7 or more days ago and still not mastered is behind; with 3 or more behind, the day's session starts no new skill (one already begun keeps going), and the New slot's time goes to polish, uncapped, the skills behind first and every day, before a stuck skill's support pieces. Every 4th catching-up session in a row still starts one new skill, so skills that won't master slow the map without stopping it. Mastery releases it. Today's Practice says the day is for making songs shine, and the parent's progress report names the skills behind (8.11). The session records it (migration 019).
- **Polish (8.3):** the cap of 2 a session doesn't apply while catching up.
- **The practice simulator (11.4):** learners with a ceiling on a skill's ability, or every skill's; each day's unmastered count and catching-up state. New tests: the pile of unmastered skills at least halves for a learner who levels off, and three skills that never master slow the map but never stop it.

## v0.55 (Nov 23, 2026)

From family practice: letting go of a dragged staff started the music by itself, which "turned into a tug-of-war between the user trying to drag and the app trying to start playing"; and the Songs page always opened at the top, on the first songs, when a student who has moved on wants the songs near where they are.

- **Dragging the staff (3 "Play and smooth rewind"):** letting go leaves the staff where it is, with its bar still showing at the play line, and it can be dragged again as often as the student likes. Play (or Listen) starts from the nearest bar line, with the glide and count-in as before; a drag back over what was played is still a rewind of that attempt, and a drag elsewhere a new attempt from that bar. Switching between Play and Listen, or the hands, keeps the dragged spot, and Rewind moves it back. Until now a drag from the start position or after the end, with no piano connected, was lost: Play started from the beginning.
- **The Songs page (3, screen 7):** opened fresh, it scrolls so the first song still locked is on the bottom row of the screen, with every song above it open; with every song open, it scrolls to the end. A new student, and the parent, start at the top, and Back from a song returns to the list as it was left.

From the parent's listen: O Come, O Come, Emmanuel sent back again, "Vocals are shifted from lyrics for many words."

- **A vocal joined from two takes (10.5 step 8):** YuE2 had sung take 6's "Until the Son of God appear" a note late (6 of its 7 words off their notes, with the melody in time: the syllable breaks fall on the written notes, so no warp can fix it) and take 8's verse 2 (20 of 32 off), while each sang the other verse well. A piece can now name the takes to join (`media: vocal_takes`, each with the song beat it starts from). The vocal step joins their aligned stems at the quietest spot near the beat, at every tempo preset, checks the joined vocal like any take, and flags each join for the listen (tests). Emmanuel: verse 1 from take 8, verse 2 from take 6, joined in take 8's breath before verse 2. Words off went from 26% to 10%, every note is on pitch, and Whisper hears 95% of the words. It still fails "at the end", where the aligner can't place the last "Israel" after "O" (two vowels); its "-sra-" comes in on time.
- **One-letter words (10.5 step 5):** an "O", "I" or "a" the aligner can't place is left for the listen, as letter names have been since v0.30 (Emmanuel's four "O"s, each within 0.2 s of its note; test).

## v0.54 (Nov 17, 2026)

From family practice: Zippy's My Progress said "149½ more to the 250-star medal" over an empty gray bar, while Dad's showed progress.

- **The trophy case's bars (3 "Rewards"):** each milestone bar measured only from the last medal earned to the next one, so just after a medal it was empty (Zippy, 100½ stars with the 100-star medal: 0.3% of the way from 100 to 250; Dad, 159 stars: 39%). The bars now fill from nothing to the next medal, as the words under them count (Zippy 40%, Dad 64%); the pips still show the medals earned.

## v0.53 (Nov 15, 2026)

From the parent's review on the iPad: O Come, O Come, Emmanuel and its Beginner version sent back for words off their notes, Silent Night for its melismas on "peace" and "born", and the Beginner looking harder than the full version.

- **Chord symbols drawn as grace notes (5, 6.8):** since September the notation converter (`tools/notation.py`) read each chord symbol, which music21 holds as a chord of no length, as grace notes too, so every song with chord symbols drew each chord's notes as a small cluster before the melody (26 approved songs: Twinkle, Mary Had a Little Lamb, London Bridge and the other kids' songs with chords, and most of the Christmas songs). It's what made the Emmanuel Beginner look harder than the full version (its "sharps" were an E chord's G♯). The converter now skips chord symbols (test); migration 018 takes such grace notes out of the songs in the library and the review area, only where every grace note sits on a chord symbol's beat, and works out each song's version again (test). The repo's copies in `content/library/` were cleaned the same way.
- **The take chooser (10.5):** Whisper hearing 95% of a take's words no longer makes it usable when half or more are off their notes, or when its notes are off pitch; among takes the parent couldn't use, the score decides, not the count of failed checks (tests). The take sent of O Come, O Come, Emmanuel sang its words about 2 s behind their notes all through: measured with Whisper's word timestamps against each word's written time, independently of the lyric aligner (`docs/media-pipeline-notes.md` note 38).
- **An opening sung early (10.5 step 3):** when the pitch map's first anchor comes over 2 s after the song's first note, the opening is mapped from the words the lyric aligner placed there, else from the rough map; before, one offset held and the lead-in mute cut the line (the Emmanuel Beginner's "O come, O come"; test).
- **Long melisma notes (10.5 "Melismas"):** the slide between them grows with the notes, 15% of the shorter one up to 0.2 s at 100% (Silent Night's "peace": 0.18 s, where 80 ms stepped; test).
- **The songs:** the Emmanuel Beginner, now at quarter = 78 with a new take, was approved; Silent Night went back as an update; the full Emmanuel (back at 84, its take 6) was sent back again and stays for later.
- **The browser check:** its letter-name and Chords checks used Twinkle as a song with neither, which it hasn't been since v0.40; they now compare a song with itself and use Joyful, Joyful.
- **The curriculum songs in the repo** (`content/library/`, 11.6) brought up to date with the server's library, as the parent approved them.

## v0.52 (Nov 14, 2026)

From family practice.

- **Back to Today's Practice (3):** "Choose a song" (the session's Your pick, and the minutes still to play) opens the Songs list as `#/library/pick`, and a song opened there goes Back to Today's Practice, not the Songs list, so the student sees at once whether practice is complete. The Songs tab opens the list as before. (`client/src/lib/route.ts`, `Library.svelte` `pick`.)
- **The result card's buttons (3):** one button is suggested, in Play's ready look: "Try it another way" after 3 tries, else "Next" in a session, else "Play again". "Practice tricky part" and the rest are plain. Solid blue had looked as if a button were already chosen, and two of them showed at once.
- **Lesson cards fit the screen (3):** a card's small staff is cropped to the notes it draws (the grand staff had about 50px of blank above and below), and the card's padding, heading icon, text margins and on-screen keys (170px to 150px) are tighter. At the iPad's 1180×820 every card of every lesson now shows its Next button, with at least 75px to spare; "The hands take turns" cards 4 and 5 had been 50 and 19px too tall. (`client/src/lib/staff.ts` `renderMini`, `Lesson.svelte`.)

## v0.51 (Nov 14, 2026)

Another family will run the app on their own home server, with no dev box or GPU; their own Claude Code installs it. The parent decided: an install guide for their Claude instead of an install kit; song tools only on our server; every song, including fixes to curriculum songs, through their own parent's Review list, by a bulk import there; "Waiting for a song" for a skill whose songs aren't approved; the map and lessons ship without review; they follow `main`, and their requests come to us outside the app.

- **Another family's install (11.7):** `docs/install-guide.md`, written for their Claude Code: its rules (kept in `CLAUDE.local.md`: no song skills, no changes to the repo, nothing private sent out, no skipped certificate checks, a backup before each update, every song approved by their parent), what the family needs (Ubuntu Server 26.04 LTS, a fixed address, an iPad with MIDIWeb Browser, a USB MIDI keyboard or the microphone with its limits), the server's setup described from what our Server repo provides (Caddy, the `piano-api` service, the folders, `piano-api-redeploy`, sudo, backup and a restore test), the iPad's certificate, the first day, updates and troubleshooting. `PIANO_HOST=local` runs deploys on the server itself; `tools/setup.sh` takes a system Node 22 and `--no-browser`.
- **Song tools (10.9):** `api/app/songtools.py`. On when the deploy carries a `song-tools` marker (`PIANO_SONG_TOOLS=on` in the dev box's `server.env`), or when the server had skill tokens before (migration 017: a `settings` table). Without them the Skill API, new tokens, Needs improvement and Send back are refused, and the app hides Dev box connection, Work requests, Concept videos, Needs improvement, Send back, Ask for updates and Record and send. `/api/health` and `/api/parent` report `songTools`. The repo's song skills stop at their start without it.
- **Songs from the app (10.7):** on a server without song tools, each deploy brings the approved curriculum songs (`content/library/`) and any song packs pulled as songs from the app (`api/available/`, a layer of its own in the API image). The Review list shows what's new or changed, and **Bring into review** stages them through intake as one package; a newer version of a library song is an update to it, approved in place. Deleted songs, discarded updates and refused versions aren't offered again. `library_check.py --app-songs` reports map songs not yet approved instead of stopping the deploy.
- **Approve all (10.7):** every song of a package still waiting, after a confirm. For any server.
- **Waiting for a song (8.1):** a skill no library song practises waits: shown on the Journey, left out of sessions, and, once its own prerequisites count, no obstacle to the skills after it. A session where everything waits says so, with no "Your pick", and is planned again once one of those skills has a song.
- **Amazing Grace** is built from its approved copy in `content/library/` (`fromLibrary: true`; `library_export.py`'s starter list and `--only`), with its stems on LFS, so a fresh clone builds without `feasibility/sync-probe/dist`.
- **The converters in the repo:** abc2xml 268 and xml2abc 177 (LGPL) are now in `tools/vendor/` with their license, since the author's site no longer offers 268, and `tools/setup.sh` failed on a fresh machine (found by the clean build, below). The built notation is unchanged.
- **A fresh machine's tools:** `tools/requirements.txt` now brings the App API's packages (FastAPI, uvicorn, httpx), which `tools/deploy.sh` needs for the API's tests and had been installed by hand on the dev box; the media skill's tests skip without the media tools (`tools/media/setup.sh`), as their neighbours already did.
- **Microphone (2.1, 4):** the stale lines saying MIDIWeb Browser's microphone was unchecked now say it works (checked in v0.38).
- **Checked:** `api/tests/test_app_songs.py`; `tools/check_app.py --home`, a new server's first day in the real screens; a clean build and every test on a fresh Ubuntu 26.04 container with a system Node 22; and the guide's `compose.yml`, `Caddyfile`, backup and restore test, run as written on a local port.

## v0.50 (Nov 10, 2026)

The parent asked for three things from v0.49's review to be built: melisma in the vocal (the probe's version C), song progress (8.12) and the later scorers (7.7).

- **Melismas (10.5 "Melismas", 3).** The media skill's package step bends the pitch YuE2 holds over a melisma onto the written notes, in each tempo preset's vocal, with Praat's pitch-synchronous overlap-add; only the melismas change, the rest of the take is exactly as it was. `media: {melisma: hold}` keeps the held pitch. The media report and the Review list give the melismas' notes on pitch before and after. The parent approved the first three; **Ask for updates to several songs** in the Review list can now choose songs one by one, by genre (10.7), for the others. `tools/media/melisma.py`; `praat-parselmouth` in `tools/media/requirements.txt`.
- **Song progress (8.12, 5).** A record per student and song (`api/app/song_progress.py`, migration 015, which fills it from the stored attempts): plays, the hands played, the best stars by hands and tempo, the tempo reached, the stage (New, Hands apart, Learning, Learned at N%, Learned, Solid, Excellent, never going back), each phrase's results and the song's tricky phrase. The one-hand steps, the star collection and the songs' bests read it; a stuck skill's Tricky spot item now takes its own song's phrase (it could take another song's). A song in the song library and on the Journey sheet says how far it has come where its stars can't (hands apart, or learned at a slower tempo, with the next step; Learned, Solid and Excellent repeated what its stars say, the family found, so they aren't shown there); My Progress has Songs I can play; the parent's report shows songs learned by week; the result card says when a song is learned. Step 4 (the tempo ramp, the song plan) waits for its design.
- **The later scorers (7.7, 7.2, 5).** Each matched note keeps when its key came up and its velocity, stored with its result. The evaluator gives a star row for each scorer the play runs (notes and timing unchanged). From Level 3, with the MIDI piano: held notes (a note let go before half its length earns 0.75) and **Loud and soft** (each change of dynamic mark judged by how far the played loudness moved, against a margin from the piano check's new soft-and-loud step). A skill can name scorers its pass needs (`passNeeds`); one the setup can't run isn't held against it; skill states keep each scorer's best (migration 016). Prep A plays score as before, and its forte and piano skills don't need Loud and soft while there's no MIDI piano (the parent's decision). Articulation and pedal wait for their marks in the notation.

## v0.49 (Nov 10, 2026)

From a review of the design and the code on Nov 10, 2026, looking for what would help the children learn faster, use the app more easily and stay engaged as they move up the levels. Nothing is built in this version; it records two designs and a list of work.

- **Song progress as its own record (8.12, planned; 5).** A skill state says what the child can do; nothing stored says how far a song has come. Which hands a song has been played with and each song's best stars are worked out from every attempt each time, and a song's tricky phrase and last preset are kept on its skill, where a stuck skill's Tricky spot item can take another song's phrase. The new section gives the record (plays, best stars by hands and tempo, the tempo reached, a stage from New to Excellent, each section's results), how it is kept, and four steps to build it: the record with no change in behaviour, the reads that use it, showing each song's stage and next step, then planning with it (the tempo ramp, and the song plan for long pieces).
- **Later scorers: where the code stands and the order to build them (7.7).** The evaluator is one note matcher and one scoring function, not yet a set of scorers. Each key's release and velocity are in the raw events but not tied to the written note; the built notation has dynamic marks but no articulation or pedal marks; and the microphone input can supply none of them, so every later scorer is MIDI only. Seven steps: the played note (release and velocity kept with each matched note), scorers as separate functions, held notes, dynamics judged loud against soft within the play, articulation, pedal, and a skill naming the scorers its pass needs. 6.6 and 13 now say what is built and point here.
- **Next steps (12).** The review's list: melisma on the staff and in the vocal, fading the next-key hint, Listen first on a new song, varying the song a review uses, a first sight-reading generator, a streak that survives a day off, a tuning report and a re-scoring tool from the family's stored plays, scheduling the technique drills, and the steps of the two designs above.
- **The melisma probe (`feasibility/melisma-probe/`).** A melisma's notes can be put back into an approved, beat-aligned vocal by bending the held pitch onto the written notes. Results and the hand-over for building it are in the probe's folder; 10.5 changes when it is built.

## v0.48 (Nov 8, 2026)

From family practice on Nov 8, 2026: Dad's "Practice tricky part" on Mouse and Snail went round bars 7–8 15 times (12 with every note right), and Zippy's Tricky spot item on Balancing Act 16 times, until each left the song. A section of bars went round and round by itself, however well it was played: the automatic rewind skipped a section's last phrase because the loop went back anyway.

- **A section plays once (3 "Playing a section").** Practice tricky part, the bars picker, and a session's Tricky spot and Focus items play their bars once, with the same automatic rewinds as a whole song, the last phrase checked too (up to 3 rewinds of a phrase). Played well enough to carry on, the staff glides back to the section's start with the Play button ready and no result card, as at the start of a song; otherwise, after the rewinds, it stops with the result card and its choices. A Tricky spot or Focus item is checked off at the end of its bars, with the result card and Next.
- **The bars picker isn't a loop any more.** Its section was the old Section loop mode (v0.18), but nothing on the screen said it would repeat. It now picks which bars to practise.

## v0.47 (Nov 8, 2026)

From the Next Steps list (12):

- **Back from a lesson (3 "Journey maps").** A lesson opened from a Journey bubble now returns to the map as it was left, scrolled where it was with the same pop-up open, as a song has since v0.29. It used the browser's history before, which opened the map fresh.
- **The Journey opens on the skill being learned (3).** Opened from the tab bar, the map scrolls so the first Current skill (else the first one ready to learn) is in the middle, instead of at the start of the map.
- **The minutes ring is the last step (3, 8.6).** The ring of today's practice minutes moves from beside the session path to its last step, joined by the dashed path. Once the items are done, the Up next card asks for any song the student likes ("Choose a song") until the ring is full, and "Today's Practice Complete!" shows only then. The ring had been beside the path because the target is a goal, never a limit, and completion counted the items only. Sessions are planned on estimated times (two plays, getting ready, the result screen), which run longer than the practice the server records, so the items often finished short of the minutes: in the simulator, a session planned for 15 minutes recorded about 8. Internally completion is unchanged: the session counts as completed when its items are done, and skills, unlocking and the Journey work as before. The top strip also shows the minutes. The steps close up to fit the panel, and a path longer than its panel scrolls to the step up next (the ring, once the items are done) whenever the screen opens or an item is checked off.
- **The weekly step up needs the minutes too (8.6).** The target steps up only if the day's minutes were reached on at least 80% of the days practised that week, so a child who practises often but stops short keeps the same target. The simulator's students now play on to the day's minutes, as the ring asks; its pacing test compares the learners mid-way, since both now reach the end of its 60-skill map.
- **The Songs page opens what the session may ask for (6.8, 8.1).** Library-ready is now the same as Guided-ready: every required skill passed except at most one Current skill. A new skill's practice songs, which Today's Practice and the Journey bubble already offered, were locked on the Songs page until the skill passed. Free Play and the Reward slot follow the same rule, on the server and in the app.

## v0.46 (Oct 28, 2026)

From three more Piano check recordings of the keyboard's range, low to high (replayed with `tools/mic_replay.ts`, keys labelled from each one's onsets and spectra). Two agreed with the first (Oct 19): C3 to B5 heard, 30 of 33 and 35 of 35 (the first: 36 of 36), the top keys mostly, the bottom octave still about half, and every false key-down that counts in the bottom octave.
- **One partial from A♯4 up (4):** B4 and D♯5, nearly pure tones in the slower run, were missed for lack of a second harmonic; one clear partial is now enough from A♯4 (it was E5). The slower run hears 32 of 33 from C3 to B5; the others are unchanged, with a few more unsure key-downs, which never count as wrong.
- **A silent microphone says so (4):** the third recording was 60 seconds of exact zeros: the microphone gave no sound at all. Now 3 seconds of zeros, or iPadOS muting the microphone (a call, Siri, another app), shows "Microphone silent: close other apps using it, or reload", and Play waits.

## v0.45 (Oct 27, 2026)

From the family's practice sessions:

- **A Listen question plays by itself (3 "Teaching concepts", 7.8).** On a Check card, a question with a phrase to listen to ("Listen. Steps or skips?") waited for a tap on Listen, while Hear and Echo cards play on their own; in practice the child waited for it. Now the phrase plays once the question has been read (Auto-read on), or a moment after it shows (Auto-read off), for the first question and for each one after it. Listen plays it again and cancels a play still waiting. The browser check confirms it.
- **Start looks ready (8.5).** The Up next card's Start button is pale blue with a flashing dashed outline, like Play while it waits for a tap (v0.39) and the lesson's Next and Done.

## v0.44 (Oct 24, 2026)

The gray notes of v0.43 were real mistakes: Knock, Knock and Canyon Echo, in the bass clef, read as treble clef and played two octaves up (a recording made while playing showed every key heard, in rhythm and in tune, as C♯5 and D♯5; the keyboard's own C♯5, not a misheard C♯3). v0.42's rule ignored keys that far from the music, so nothing was drawn.
- **Keys far from the music count again (4, 7.2):** every sure microphone key is drawn where it was played and counts, as with MIDI; a single pure tone is still never sure (v0.42), which keeps an "s" from showing as a top key. The marked `ignored` raw events of v0.43 are gone with the rule.
- **Wrong-octave hint (3):** after three wrong keys in a row that are each the right key an octave or more away, the same way, the Play screen says so, and for a one-staff song played on the wrong side of middle C names the clef ("This song is in the bass clef: play the keys below middle C"). For MIDI too.

## v0.43 (Oct 24, 2026)

After v0.42, notes went gray with no wrong key shown, and the song rewound. The attempts showed why: the microphone heard some keys an octave or two from where they were played (Knock, Knock's C♯3 and D♯3 never in their own octave during a song, 24 of 24 missed; Canyon Echo 96 of 96), and v0.42 dropped those keys without a trace, where before they were drawn as wrong. The keys are still out of reach (4); now:
- **Kept and shown (4):** a microphone key out of reach lights its key on the on-screen keyboard, and is kept in the attempt's raw events marked `ignored` (skipped by `tools/fixture_from_attempt.py`).
- **Recording a song (4):** **Record and send** is also in the Play screen's settings sheet (parent, microphone mode), and every recording now has what the app played meanwhile beside what the microphone heard, so a song's session can be replayed through the detector exactly (`tools/mic_recording.py`, `tools/mic_replay.ts`).

## v0.42 (Oct 23, 2026)

From a Free Play of the left-hand Hot Cross Buns (C3 to E3) with singing: the microphone drew wrong keys far above the staff, up to C8. 96 of its 117 key-downs were a fifth or more outside the piece's keys: the tune sung an octave up, and an "s" heard as a top key.
- **Keys out of reach (4, 7.2):** a microphone key more than a fifth outside the piece's range (or a lesson card's keys) is ignored by the Play screen and the lessons. A child who really plays that far away still loses the notes they should have played, as missed. MIDI keys always count; the piano check still shows every key heard.
- **Pure tones (4):** a key heard as a single partial (a top key, or an "s", a whistle, a beep) can match the note expected but never counts as a wrong note.

## v0.41 (Oct 23, 2026)

From finding a reference curriculum's name on every Journey bubble in parent mode:

- **Nothing names a reference (6.2).** Since v0.25 the repository named no reference, but the build still merged the family's private page references into the built skill map: parent mode showed the pages on each Journey bubble, and the map's note named the source, so the deployed app carried the name. The build no longer reads the private file, the built map has no `bookRefs` or `source`, and Journey shows neither.
- **A check at build and commit time (6.2).** The names never to use are in a local list (`content/private/never-name.txt`, never committed). The content build fails if the built content contains one, and local git hooks (`pre-commit`, `commit-msg`) refuse a commit whose changes or message do. The browser check confirms the built map and the Journey pop-up carry no reference.
- **General wording (6, 6.1 to 6.8, the decisions).** This document, the skill map's header, the README and the import skill describe the curriculum's sources only in general terms: references, a spine, a graded syllabus. App levels keep their names (Prep A, Prep B, Level 1 to Level 10). The content version no longer hashes the private folder.
- **Private curriculum notes (6.2).** How each skill lines up with its references, and where the map purposely diverges and why (for example v0.40's hands one at a time), are kept in `content/private/` for cross-checking during reviews and updates. The app never reads them.
- Not changed: earlier commits in the repository's history still contain older wording; the history is left as it is.

## v0.40 (Oct 21, 2026)

From the first sessions with Prep A's curriculum, and a review of the map for sudden jumps in what the hands must do (6.7):
- **The hands one at a time (6.7):** every song in Units 1 and 2 used both hands, two bars each, switching with no beat between (the analysis counts any silence as a rest, the last skill of Prep A, so no song could leave one). Now the first four skills' songs are for the right hand alone (on the treble staff), the groups of two black keys bring in the left hand alone, three black keys and the quarter and half notes have a song for one hand or the other, and a new skill, **The hands take turns** (Unit 2, sequence 85, with its own lesson and two new songs, "My Turn, Your Turn" and "Ping and Pong"), comes before forte and piano and the whole note, whose songs already take turns over a held note. Unit 1's songs are at 76 a minute and Unit 2's at 84. The same songs were kept, rearranged (their words changed only where they named the other hand); the first lessons' left-hand Try cards are right-hand ones now, and the groups of two black keys has the left hand's first.
- **`turns` (6.8):** a skill can allow the hands taking turns; once some skill names it, only those skills do. Without it (an older map), any skill naming both hands allows it, as before.
- **One hand at a time first (8.5):** a song for both hands that the student hasn't yet played with both is planned as its right hand, then its left hand (the app plays the other), then both, in the same session, using the steps Diagnostics already offered after a struggle (8.8). The curriculum asks for these steps, so they are played as asked, without the one-hand aid (7.5), and they are practice: they neither pass the skill nor move mastery, and the star collection leaves them out. The song passes when it is played as written, with both hands; a child who plays one hand of it when both are expected still has the one-hand aid, as before. A song written for one hand never had the aid.
- **A bubble's songs in order (8.5):** the New slot takes a skill's songs in the skill map's order (it took them by id), so the map decides which comes first. In Prep A every bubble's songs for one hand now come before its songs for both (12 bubbles reordered).
- **Updates to several songs at once (10.7):** the reworked songs are live songs, and the intake takes an update only once the parent has asked for it, one song at a time on its Play screen. The Review list now has **Ask for updates to several songs**: the parent ticks skills (by unit), writes one note, and every song in their Journey bubbles is asked for an update. Each update then comes back to the list for the parent's approval as before.
- **Concept lessons (3, screen 4):** a Check card answered only with the buttons showed an empty keyboard panel under them; it shows none now. Next and Done flash like the Play button (pale blue, a dashed outline) when they can be tapped.

## v0.39 (Oct 20, 2026)

From the children's first practice sessions on the Play screen (3):
- **Wrong keys on the staff (3 "Play screen elements"):** a wrong key is drawn as a red note head on the staff where it was played, with ledger lines and a sharp, flat or natural, over the notes and the played-notes fade, and moves off with the music; the note name under the staff is gone. It shows how far above or below the written note the key was. On a grand staff it goes on the staff of the nearest written note in pitch; all the marks clear whenever the music starts, resumes, rewinds, loops or stops.
- **Early and late keys on the staff (3 "Play screen elements"):** a right key outside the on-time window (the one that already turns the note amber) is drawn the same way in amber where it was played, with a dashed line back to the written note: early or late, and by how much.
- **Held-note feedback (14):** showing how long a note was held is a potential feature, for MIDI input only (the microphone hears the sound fade, not the key come up, so it stays hidden in microphone mode), and from Level 3, where held length starts to count.
- **Play and Listen buttons (3):** the chosen mode is solid blue only while it plays. Waiting for a tap (paused, stopped or at the end) it is pale blue with a flashing dashed outline; before, it was solid blue whether or not it was playing.
- **Result card (3, screen 6):** wider; its buttons always show at the bottom (only the middle scrolls on a short screen, where they used to be cut off); under the two star rows, how it went and the note counts share a line, and the practice-mode chip and its hint share the next; the rewinds count shows only in the chip.

## v0.38 (Oct 19, 2026)

The MIDI keyboard's purchase was delayed, so the children had not used the app. An interim microphone input lets them practise on the keyboard on hand (the JK-825, which has no MIDI):
- **Microphone input (4, 2.1, 2.7):** Config > Device settings has a choice of **MIDI Input** or **Microphone Input (external noise sensitive)**. The microphone input gives the same note events as MIDI, so every screen (Play, lessons, the piano check, the latency calibration) works unchanged, and for the student nothing looks or sounds different. The non-goal "microphone listening" now reads: not as the way the app hears the piano.
- **Hearing keys (4):** a note detector for up to 4 keys at once, with room-noise subtraction, checks that a sound is a struck, steady piano tone (not a bang, a fan or a voice), and the app's own output as a reference: it learns how loud the app's music comes back and counts only keys well above it, so the vocals and backing keep playing.
- **Sure and unsure keys (7.2):** an unsure microphone key can match the note expected but never counts as a wrong note; lesson cards ignore unsure keys they are not waiting for.
- **Settings (5, 2.6.1):** the DeviceProfile gains the input, the microphone's sensitivity, a "No vocals or backing in Play mode" fallback (off), and the microphone's own latency offset and calibration, kept apart from MIDI's.
- **Tuning (4):** a "Voice processing" setting (the device's echo cancellation, which on iPadOS may be tuned for speech), and **Record and send** in the piano check: 60 seconds of what the microphone hears, sent to the server's log for `tools/mic_recording.py` and `tools/mic_replay.ts`. The first iPad test heard only E3 to A♯5; a recording of all 88 keys showed the iPad hears the keyboard strongest around 550 Hz, low keys only by their overtones and the top keys as quiet pure tones. Retuned on it: low keys by their overtones (stretched like piano strings), one partial enough from E5 up, the whole keyboard's range; C2 to B5 all heard, 6 wrong key-downs in 81 keys (from 33 heard and 48 wrong).
- **Checked:** MIDIWeb Browser offers microphone access. **Not yet:** the full keyboard range on the iPad.

## v0.37 (Oct 7, 2026)

From a review of the code against this document, focused on spaced review (8.3), with a simulated year of practice on the real Prep A map:
- **One review a day (8.3, 5):** a Review item played again the same day moved the skill up the ladder on every good play (three plays took a 1-day interval to 14 days), and two weak plays put it back to Passed. Now the day's plays are one review, judged on the day's best play; each skill state keeps that day's best and the ladder as it stood before it (migration 014). Every play still counts for the student's best stars.
- **Review items at 100% (8.3):** they opened at the song's remembered tempo, where a slow preset's factor made a good review impossible (50%: 3 stars at most). They now open at full speed; the student can still slow down.
- **Polish order (8.3):** the skill practised longest ago comes first, then the lowest mastery. Lowest mastery first left some passed skills unpractised for over two months in the simulation.
- **Only allowed songs (6.8, 10.1):** when a skill passed mid-session, the items replacing it were chosen from the whole library, so a blocked song could be queued (and the next load then planned the whole day again, losing the items already done). They now come from the child's allowed songs.
- **Song needed (6.8, 10.1):** a skill with no song the child may play gets a "Song needed: Parent must submit or allow more songs" note in the session instead of nothing; it is done from the start, so it never holds up the day. A generated drill in its place, as the document said, is not built.
- **Corrections, to match the app:**
  - (8.5) the Journey's "Today" marker is on the skills in today's session;
  - (8.5) a due bubble on the Journey opens its sheet like any other, and a song played from there is Free Play: it counts as a review only when it is a strong play (8.4), and today's Review item stays in the session. Starting the review from the map was never built;
  - (8.2, 8.4, 8.7) Free Play's half mastery step is for a song's featured skills; a practice song's own skill takes the full step, since playing it from its Journey bubble or the song library is deliberate practice of that skill.

## v0.36 (Oct 6, 2026)

M10's rewards, from the parent's "clear rewards and accolades for accomplishing skills and levels", not too young for older children:
- **Rewards (3 "Rewards", new):** the star collection is every song's best accuracy stars added up, so it grows only by playing a song better; medals in bronze, silver, gold and platinum for six milestone rows (star collection, practice streak, skills mastered, five-star songs, songs played, time at the piano) and for each unit and level of the map (every skill passed, mastered, mastered with 5 stars). Medals are never taken back.
- **Where they show (3):** Home shows the collection and today's growth instead of the stars of today's items; the result card shows a skill passed or mastered, a new medal, a new best and the stars added, with a chime; a unit or level medal, and what a concept lesson earns, show as a card over the screen; the song library shows each played song's best; My Progress opens with the trophy case, and its tab counts new medals; the Journey sheet shows the unit's progress; the parent's progress report shows the trophy case too.
- **No mascot or stickers (3):** encouragement stays in plain words.
- **Data (5):** the Reward entity becomes Award (migration 013, `awards`); "stars this week" in the progress report is now the collection's growth this week. The attempt's effects carry the new medals, the stars gained and a new best; a concept lesson's result carries its medals.
- **Milestones (12):** M10 is built for rewards; the use with real playing waits for the keyboard.

## v0.35 (Oct 6, 2026)

From the review of the code against this document, and the parent's decisions:
- **Milestones (12):** M0 is closed by the parent: the keyboard runs (`docs/keyboard-day.md`), the no-internet check and the lockdown decision carry on in Next steps. M7 is done: its media updates were built in v0.27 (a live song's fix, with the media made again, approved in place), and the parent closed it from the family's use. M8 is done: the parent closed it, with the FluidSynth backing in place of the chord pad and choir voice.
- **No chord pad or choir voice (2.4, 3, 4):** a song without stems has the app's own piano; a backing comes from the media skill, rendered with FluidSynth from the song's notes. Whether the curriculum songs get backings is still a Next steps item.
- **The Christmas genre (10.1, 10.5):** the Holiday genre is now Christmas. Migration 011 renames it in the library, the review area, the songs' files and each child's genre rule (an allowed Holiday stays allowed). The backing style keeps its name, `holiday`. Migrations can now be Python scripts when they must change the library's files too.
- **Finding a song (3):** the song library has a search box (title or words) and a genre choice, beside All songs and Favorites; both come back with Back from a song, and All songs clears them and Favorites. Each index entry now carries the song's words (`words`); migration 012 adds them to songs already in the library and the review area.
- **The Chords button (3, 5):** chord symbols on the staff are one choice per student for every song (`Student.settings.chords`), off until the student first turns them on, and cleared with the other song choices in Config › Students. The button shows only on songs with chord symbols, and works while the music plays.

## v0.34 (Oct 6, 2026)

The lessons' spoken words, from the parent's "the voices do not sound natural at all":
- **The lesson voice (3 "Teaching concepts", 10.5):** a feasibility test (`feasibility/voice-probe/`) put six open-source neural voices beside the device's own on real lesson lines, on the piano server for the iPad; the family chose Kokoro-82M's Heart at 80% speed. Every line a lesson reads is now recorded ahead with it on the dev box (`tools/voice/`, on the CPU), checked by transcribing it with Whisper, and kept in Git LFS (`content/lessons/voice/`); the content build hands the recordings to the app, and the device's voice reads only a line not recorded yet. A lexicon and the note-letter rule fix "bass" and the letter A, and a "..." is read so the voice adds no sound (a stop at the end, "blank" in the middle); a line can carry `say:`.
- **Reading on the lesson screen (3):** a card is read 0.8 s after it appears, so the child sees it first; a Show card is read, then says "I'll show you" and plays its keys (before, its demonstration started at once and cut the reading off); a Hear or Echo card is read, then says "Here it is" and plays its tune by itself (first "Listen", but the voice put a sound before it) (before, a Hear card waited for Play it, and an Echo card played while it was read). Read it to me becomes Stop reading while anything is read. Auto-read, the student's choice for every lesson like Metro (`autoRead` in the student's settings, default on; also in Config › Students), decides whether the lesson reads and praises by itself. A Check card's first question is now read too, like the questions after it.
- **The `lesson-voice` skill:** recording is part of writing or changing a lesson.

## v0.33 (Oct 5, 2026)

From the next steps while the keyboard is on its way:
- **Dragging the staff (3):** the music pauses while the staff is held, the bar at the play line shows, and letting go plays on in the same mode from the nearest bar line after the usual glide and count-in. In Play mode a drag back over what was played is a rewind of the same attempt; a drag ahead (or from the start or the result) starts a new attempt from that bar, stored as practice of part of the song (`mode: "loop"`, a section to the end, `sectionOnly`), so it never passes a skill or checks off a Guided item. Everything else on the Play screen is unchanged: the browser check's 334 earlier checks pass, with 7 new ones for the drag.
- **Christmas songs (6.8, 10.5):** 15 public-domain songs in `content/incoming/christmas/`. Ten carols come from the Open Hymnal Project's public-domain ABC with their hymnal four-part settings: the child plays the melody and the backing plays the written alto, tenor and bass (`hymn-strings`), with chord symbols worked out from the four parts for YuE2. Every note of every part was checked against the source, and three were moved to easier keys. Five songs (Jingle Bells, Deck the Halls, We Wish You a Merry Christmas, Up on the Housetop, Jolly Old Saint Nicholas) were typed by us and checked against reference versions that aren't openly licensed.
- **YuE2's lyrics (10.5):** a run of notes on one vowel ("Glo-o-o-o-ria") reaches YuE2 with a hyphen before each note instead of as one long word, and the lyrics' lines never break inside a word. The parent heard Angels We Have Heard on High lose its place in the run.
- **The holiday backing style (10.5):** warm strings, a harp breaking each chord, a cello on the roots and light sleigh bells (the General MIDI kit's jingle bell, on the drum channel, which the backing renderer now supports), the Holiday genre's default.

## v0.32 (Oct 5, 2026)

From the Server session's report on `docs/server-brief-backup-restore.md` (it also answers the M4 backup brief and item 1 of the M7 library brief):
- **Backup (11.2):** the database's consistent copy, `library/` and `staging/` are in the nightly backup (30 daily and 12 monthly copies). The restore test, extended to the library, passed: integrity ok, schema 10, 113 songs in both copies, a stem's range request, the same students. M4's restore test is done.
- **A new server (11.6):** the list in the brief was incomplete. The deploy account needs sudo with no password for the commands `tools/deploy.sh` uses (`rsync`, `rm`, `cp`, `chown`, `find`, `mv`), not only `piano-api-redeploy`; and a rebuilt server has a new certificate authority unless Caddy's data is restored. `tools/fresh_install.sh` now checks the sudo in one ssh connection (the server limits connections in a row), and it, `tools/deploy.sh` and `tools/library_export.py` stop with an explanation instead of skipping the certificate check (`curl -k`).
- **No install's details in the public repo:** the dev box's scripts (deploy, fresh install, the song and library tools, the feasibility probes) read the server's address, ssh host and certificate from `~/.config/piano-master/server.env` (`tools/server.env.example`) instead of having them written in; the docs say `<piano-server>` and `<piano-api container>`, and no longer name the server's other services, its domain or the router. `content/incoming/` (song batches, some for private family use only) is in `.gitignore`.

## v0.31 (Oct 3, 2026)

From the review of next steps (the core working well):
- **A fresh install (11.6):** restoring the backup stays the first way back. Without one, `tools/fresh_install.sh` (safe to run again) checks the dev tools, the stems, the content and the server, then deploys with `--seed-songs`; the API adopts the curriculum songs as approved on its first start, with the parent's helper choices.
- **The curriculum songs in the repo (11.2, 11.6):** `content/library/`, exactly as approved, kept by `tools/library_export.py` from a new Skill API call (`GET /api/skill/library/{id}`: the piece, its details and the helper choices). Only songs on the map whose source is our own or public domain. Stems in Git LFS (`.gitattributes`). The seed now comes from here instead of `build/songs/` (the v0.27 one-time seed).
- **Backup (11.2):** the library and staging folders listed with what they hold; a new Server brief asks for them in the backup and a restore test that brings the library back (`docs/server-brief-backup-restore.md`).

## v0.30 (Oct 3, 2026)

From the parent's Needs improvement notes on 43 live Prep A songs ("Add vocals to this song"):
- **Curriculum songs get a vocal alone (10.5):** a backing style `none`, the default for `genre: studies` (the map's own songs) and set in the files of the four curriculum songs in other genres (By the Moonlight, Hot Cross Buns for the Left Hand, Merrily We Roll Along, Joyful, Joyful (letter names)). The media tool would otherwise have built a strings pad and cello from the song's own hands; whether these songs get backings is still an open Next steps item. The app plays its own piano with the stems, so a vocal-only song still has its music.
- **Vocal-only stems (M8):** the client loads a tempo version with vocals and no accompaniment; the backing volume shows only for songs that have a backing.
- **YuE2's input (10.5):** the song's real key when the signature names neither its major nor its minor (the black-key songs, written in C with sharps, had been sung toward C), and each phrase moved by whole octaves into A3–F5 (a left hand written down to C♯2 had been unsingable). Of the first 13 songs, 1 passed before these fixes.
- **Repeated-note songs (10.5):** a melody with too few pitch changes for the alignment windows is placed by its words, and flagged for the listen.
- **Checks from the parent's listen (10.5):** a word the aligner can't place with confidence counts as off (a garbled word had counted for nothing); a held note sung in another octave from the rest of the take fails it; the octave move is made for each run of one hand's notes, not a whole phrase; up to 12 takes.
- **Words for Two-Key Hops,** the one song asked for that had none.

## v0.29 (Oct 1, 2026)

From the family's first weeks of use (the Next steps list):
- **Back from a song (3):** Back on the Play screen returns to the screen that opened the song as it was left: the same scroll position, the same Journey pop-up open, the library's filter. The tab bar still opens every screen fresh.
- **Journey map (3):** one bubble per skill. The lightbulb bubble before each skill is gone; the concept lesson opens from the bubble's sheet, as it already could. A tap anywhere outside the sheet closes it.
- **Song library (3, 10.1):** a locked song shows "Coming soon" with the one skill that unlocks it (the last still to reach), not the whole list.
- **Metronome (3, 5):** one choice per student for every song (`Student.settings.metronome`, replacing the per-song `click`). Until the student first chooses, songs with singing play without it.
- **Song helpers (3):** finger numbers and letter names on or off for each song, in Song and settings (parent mode), for every child (`song_display`, migration 010; `PUT /api/library/pieces/{id}/display`). By default finger numbers show in Prep A songs and not in later levels; letter names show on the pre-staff songs, as before, on white keys only. Letter names switched on by the parent name the black keys too (C♯), so the switch works on the 23 early songs played only on black keys, which start with it off. The song analysis still reads `letters` from the song's file, not this switch.
- **Song and settings (3):** a tap outside closes it without starting anything. The Needs improvement note starts with a bar only once the song has moved past its start.

## v0.28 (Oct 1, 2026)

From the first use of Needs improvement on live songs:
- **Melody fingerprint (10.8):** two of our own songs (`license.composition: original`) are never checked against each other, at intake or in `import_song.py check`. With words on both hands, Bubble Hands' melody became the same two-black-key alternation as Sit Tall's, and intake would have refused its update as "the same song". The check stays for every import.
- **Words for ten songs:** the parent asked for words on ten wordless warm-ups and studies; they went through the update flow (Needs improvement, fixed and resubmitted under the same ids, waiting as updates in the review list).

## v0.27 (Sep 30, 2026)

From building the review's first items, and the family's experience that songs in use keep showing things to fix:
- **One song library (5, 6.8, 6.9, 6.10, 10.1, 10.7):** every song is in the server's library and reaches it through the review list, whatever made it. The skill map and lessons still deploy with the app; the map names each skill's practice songs by id and may name only approved songs (`tools/library_check.py` stops a deploy otherwise), so a new level is added by approving its songs first, then deploying its map. "Core pieces" and the "Lesson pieces" genre are gone: a skill's practice songs are allowed for every child whatever their genre, and each song has its real genre (our own music is `studies`, with the `original` license). Every song's source is kept in git in `content/pieces/` (`promote` moves an approved import's source there). The 108 songs built into the app before came into the library once, as approved, through `deploy.sh --seed-songs`. Each song's version is now a hash of its notes.
- **Updating a live song (10.7):** Needs improvement in the Play screen's gear pop-up (renamed Song and settings) asks for a fix, with the bar the staff is at. The skills read it as a live song; intake takes the fix under the same id; the review list shows it as an update with what changed and the live version to compare; approving replaces the song in place (same id and approval date, so progress carries on), and Discard update keeps the live one. Diagnostics reads only attempts on a song's current notes.
- **Re-analysis after a map change (6.10):** built. When the API starts with a changed map, every library song is analysed again, for the skill it's a practice song of, and Content and analysis lists the songs whose required skills changed.
- **Letter names (6.7):** printed just under the note heads, which stay the usual size (they were inside enlarged heads).
- **Melody fingerprint (10.8):** a run of one repeated note no longer counts, and too short a melody gets no verdict: beginner studies on Middle C matched each other as "the same song".

## v0.26 (Sep 30, 2026)

From a review of the built app against this document:
- **Version control by git:** the document is now `docs/architecture.md`, with its version and date at the top, and this change log beside it. It is edited in place; the file is no longer copied or renamed for each version.
- **The keyboard (2.3, 2.7):** the family's new keyboard has 88 velocity-sensitive keys and a sustain pedal. The "if missing" handling for other pianos (2.4) is not built and moves to potential features, with 61-key support.
- **Potential features (14, was "Future enhancements"):** work requests (with the parent's file uploads), vocal-style changes, wait mode, the dark theme, the AI advisor (M9, removed from the milestones; the other numbers are kept), concept videos (the skill and the Concept videos page, from M8; the Watch card stays), the Level 1 and 2 maps, other pianos and a per-child coverage report. M3 now covers the Prep A and Prep B maps; Prep B needs the next level's reference (6.2).
- **Content loading (6.10):** described as built: core content is validated and analysed in the content build and loaded by deploying it, with no Load content or Re-run analysis button. Library songs are analysed at intake; **re-analysing them when a deploy changes the map is still to build**, and replaces the "Automatic re-analysis" enhancement.
- **Coverage report (6.8):** each skill's core pieces and library songs; the build needs at least 2 core practice pieces per skill (the page said 3).
- **Home (3):** shows the stars earned today, as built (was "this week").
- **Repeat signs (5):** repeats and first and second endings are built; D.C., D.S., segno, coda and Fine come with the level map that first teaches them, and until then the song import skill writes them out.

## v0.25 (Sep 30, 2026)

From the family's first look at the Prep A Journey map:
- **One concept per bubble (3 "Journey maps", 6.3, 6.8).** v0.24's 16 skills followed the reference's sections, so a bubble held several ideas (sitting, hand shape, finger numbers and the black keys in the first one; bar lines with the C 5-finger scale) and up to 10 songs. Nothing in the app needed that grouping. The Prep A map now has **46 skills**, one idea each (sitting at the piano, finger numbers, the quarter note, Middle C, the octave...). Each concept lesson has **one Explain card**, and each bubble has its own **practice songs** (2 to 4), so bubbles are checked off sooner and their stars describe one or two songs.
- **The kind of idea is shown (3):** each bubble, its sheet and its Explain card are labelled Notes, Rhythm, Technique, Theory or Musicianship (the skill's track, 6.6).
- **Practice pieces (6.8, 6.10):** a skill's `pieces` list is now its practice pieces, what its bubble shows: the core pieces written for it, at least 2 (was 3 featuring it), each in one list only. The loader checks that each features the skill and needs only it and the skills before it on the map, so it is Guided-ready as soon as the skill is Current.
- **Ideas the notes can't show (6.8):** sitting, a round hand, finger numbers, the measure, a dynamic mark, allegro, question and answer. Such a skill has no constraints of its own (at most a hand position for the finger-number generator); the pieces written for it require and feature it. Everything else is still decided by song analysis alone, and library songs never need these skills.
- **Dynamic marks:** a piece can carry `dynamics` (bar: f, mf, p...). The staff draws them and Listen plays them louder or softer; a lesson's Hear card can set how hard the app's piano plays (`level`). Dynamics are still not scored (7.7).
- **No links to the reference in the repository (6.1, 6.2):** the repository is public, so the map, lessons, pieces, code and this document name no reference, its units, titles or pages. The units are our own groupings (9 in Prep A), each lesson is labelled only with its general type, and three pieces whose titles came close to the reference's were renamed. The family's page references moved to a private file (never committed), which the build merged for parent mode until v0.41.
- **Map shape:** it forks where ideas don't depend on each other (the technique ideas beside the keyboard ones in Unit 1, rhythm beside reading, Unit 5's treble notes beside Unit 6's bass notes) and joins at the start of the unit that needs them. 40 new core pieces (108 in all), several moved to the concept they practise best; the Unit 4 landmarks and Unit 5 to 8 skills keep the usual five-finger positions for fingering.

## v0.24 (Sep 30, 2026)

From the first level's reference, photographed page by page:
- **The real Prep A skill map replaces the placeholder (6.3, M3).** 16 skills in 10 units, from two black keys to the quarter rest, each with its pages in the reference (moved to a private file in v0.25). The map forks where units don't depend on each other: the rhythm skills run alongside the reading skills, and Unit 5 (treble notes) alongside Unit 6 (bass notes), which join at Unit 7 (skips).
- **Content for every skill:** a concept lesson in our own words, and 3 to 5 core pieces: our own music, or our own arrangements of public-domain tunes that beginners commonly play (Hot Cross Buns, Ode to Joy, When the Saints, Frère Jacques, Rain Rain, Twinkle). Every piece analyses to the skill it was written for.
- **Warm-ups (6.2):** 14 warm-up pieces in our own music, one or two per unit, using common kinds of beginner technique exercise: a finger pattern moved to the next key or octave, repeated notes with firm fingertips, 1-3 and 1-3-5 skip patterns, a thumb walking down the keys, landmark notes dropped together with arm weight, the octave leap, and a tied pattern. The first lesson teaches sitting at the piano and the daily warm-ups (heavy arms, firm fingertips, a curved hand, the thumb on its side tip). 68 pieces in all.
- **What the reference changed:** three black keys belong to Unit 1; the musical alphabet opens Unit 3; C and G played together (a 5th) start at the landmarks, a 3rd together at the skips, so the analysis now counts a chord by its size; the octave (Middle C to Bass C) and musical question and answer belong to Unit 8; the hand shift to Unit 5.
- **Pre-staff reading (6.7):** Units 1 to 3 are read by letter names. Their pieces are marked `letters`: every white-key note head is drawn larger with its letter inside. Staff reading starts in Unit 4 with three landmarks (Middle C, Treble G, Bass F) on the grand staff.
- **Staff order follows the spine (6.7):** the grand staff from the start, hands taking turns in Middle C position, instead of v0.9's treble-only, then bass-only steps.
- **Song analysis learned the first level's ideas (6.8):** melodic intervals (steps, skips), two notes at once in one hand, hands together over a held note, ties, rests, black-key groups, and pre-staff skills. A map uses them only if a skill names them, so older maps analyse as before. Prep A has no eighth notes and no intervals wider than a skip except the landmark jumps, so most library songs stay beyond the map until Level 1, or need an easy arrangement.
- **The tune can pass between the hands:** a left-hand note with words, played while the right hand is silent, is the melody there. Its words are shown and sung, and the melody fingerprint follows the whole tune.
- **Journey map:** each bubble shows its unit, rows follow their prerequisites so paths cross less, and parent mode showed each skill's reference pages (removed in v0.41).

## v0.23 (Sep 29, 2026)

From building the media skill (M8) and the approval pipeline (M7), and testing both on a batch of kids' songs:
- **M7's approval pipeline built (10.1, 10.7, 10.9):** songs now reach the library through the piano server, not a deploy.
  - **The library lives on the server:** approved songs (notation and stems) are in the server's data folder beside the database. The app and the lesson engine merge them with the pieces deployed with the app. The content version becomes `<deployed>+<library>`.
  - **Skill API** (`/api/skill/...`, a token per skill): the import skill's `submit` sends a batch with its stems. The server's intake checks each song again (license, id, melody fingerprint against the library and the deleted list, song analysis against the deployed map) and stages the ones that pass.
  - **Config › Review list:** one list of every song waiting, in the order they arrived, each with its source, license, tempo source, level, lyrics, media checks and flags, and three buttons: **Approve**, **Needs improvement** and **Never allow**. A song opens in the Play screen with its vocal and backing, from staging, and stays on the list until the parent decides on it. **Needs improvement** asks what should change; the note is kept on the server for the skills (`import_song.py feedback`), and the fixed song, resubmitted under the same id, returns to the list with the note beside it. Approved songs get a New badge.
  - **Config › Dev box connection** (under Settings): the tokens that let the dev box's skills submit songs and read the notes.
  - **Config › Songs and genres:** each child's genre rules (lesson pieces always allowed, other genres blocked until allowed) and song rules, and deleting a song.
  - **The library holds only approved songs.** Every other song lives in the review area: waiting, sent back for changes, or deleted. "Never allow" (Review list) and "Delete" (Songs and genres) both make a song deleted. It shows under **Deleted songs** at the bottom of the Review list, where it can go back to review, be sent for improvement (to be corrected), or be forgotten (then the skills may offer it again).
  - Still to come: work requests (and the parent's file uploads through them), vocal-style change requests, and media updates in the review list.
- **Tempo (10.4):** the 100% preset is the song's natural performance tempo, taken from a metronome mark or recordings and written in the piece's `tempoSource`. The first kids' batch came out at half speed, because the teaching sheets' note values are twice the sung beat (cut time) and the tempo was guessed. Songs sung in two are written in cut time; YuE2 is given them on the felt beat.
- **Media skill v1 built (10.5):** the project skill `.claude/skills/make-media/` with `tools/media/`. It takes a piece file or an import batch and does every step: YuE2 inputs from the arrangement, 2 takes (a third if neither passes), alignment in two ways per take, the checks, the best take kept, the FluidSynth backing at each tempo, levels, MP3s and `media.json`.
- **Where media lives:** each piece's stems in `content/media/<id>/` (gitignored), or with its import batch until it's promoted. The content build copies them into the client, and refuses stems made for a different playback length.
- **New backing sources and styles:** a hymn is typed with all four parts and `play: melody` (the child plays the melody, the other voices are the backing); a round plays its own later entries (`round`); children's songs get soft strings, a pizzicato bass and glockenspiel chimes from the chords (`kids`).
- **Check rules settled:**
  - words off the staff fail a take only above 10% or in the first 15 s; shorter stretches are flagged for the listen;
  - the new bleed check (YuE2 backing left in the vocal) is measured from the spectrograms, first threshold −25 dB;
  - the tuning check (10 cents) and the per-phrase timing check (50 ms) are as planned.
- **Alignment fixes:** a Rubber Band map point at the very start made the whole output about 90 ms late (now dropped); the correcting second pass is kept only when it measures better.
- **Test batch** (`content/incoming/kids-songs/`): Five Little Ducks, The Itsy Bitsy Spider, London Bridge, Row, Row, Row Your Boat (a round), and Jesus Loves Me (a children's hymn, in four parts). It went through the whole pipeline: the import skill, the media skill, `submit`, and the server's intake, and it waits in the review list.
  - **At the real tempos all five pass every vocal check**, with 1 to 4 takes each: 91–99% of notes on pitch, the vocal a median 6–10 ms from the beat at 100% and 21–32 ms at 50% (in the stretched time the child hears), tuning within 4 cents.
  - **YuE2 misses more at a song's real speed:** three songs needed a fourth take, so the skill can now render up to six.
  - **The backings** kept every part within 9 ms of the beat, except Jesus Loves Me's cello (24 ms, flagged).
  - **The bleed check caught a real case:** a London Bridge take had YuE2's backing audible in its vocal (−22.7 dB) and was set aside.
  - The problems met on the way are in `docs/media-pipeline-notes.md`.

## v0.22 (Sep 28, 2026)

From the FluidSynth backing probe, `feasibility/fluid-probe/RESULTS.md`:
- **Backing is rendered from notation (10.5, decided):**
  - The accompaniment stem is rendered with **FluidSynth** and the **MuseScore General** SoundFont (MIT) from the arrangement's own notes: ensemble parts in the score, a hymn's four-part harmony, or chord symbols.
  - **YuE2 now makes the vocal.** Its backing is used only for a song with words that has no backing notes.
  - **Solo piano pieces** keep the app's own piano for the other hand (v0.21).
  - The parent's listening test: MuseScore General sounded less synthetic than GeneralUser GS. For Amazing Grace, both FluidSynth backings (organ, and strings with cello) sounded better than YuE2's, and the strings sounded best.
- **Why it works:**
  - FluidSynth plays exactly on the beat and renders each tempo preset natively, so there is no stretching and no alignment for the backing.
  - It plays the written harmony by construction.
  - It renders in under a second per preset on the dev box's CPU.
  - Slow-attack instruments (bowed strings, organ) start early by their measured attack time; every part then sounds within 17 ms of its beat.
- **The YuE2 vocal fits it:** on Amazing Grace, the aligned vocal is 1.5 cents from A440, and its syllables land a median 17 ms before the beat (84% within 100 ms). That's as close to the beat as YuE2's own backing was.
- **Stems without vocals:** a stem set may now have only an accompaniment (instrumental pieces). The Vocals button shows only when there is a vocal.

## v0.21 (Sep 28, 2026)

From building M6, the app's piano for the other hand, keyboard-day preparation and the song import skill v1:
- **Diagnostics built (8.8):** the five detectors use the table's thresholds. They read per-note results, which every attempt now stores: the notation index and timing of each written note in the scored pass. A wrong key is paired with the missed written note within half a beat. Diagnostics runs when each day's session is built, and for the parent's report. First-version choices:
  - accuracy is taken before the practice-aid factor;
  - rushing or dragging on every note is one "steady beat" pattern, and a single rhythm figure counts only when it is further off than the rest;
  - a pattern is resolved after 2 days, after it was found, on which its notes score 4 stars;
  - it is stuck after 3 remedies or 2 weeks without such a day;
  - it is set aside after 14 days without being seen.

  One known limit: the matcher counts a wrong key that matches the next note's pitch as that note played early. So a stepwise confusion (F played for G, just before a G) can stay hidden.
- **Remedies lead the Practice slot (8.5, 8.8):** they appear in the session as **Focus** items:
  - note confusion: a generated reading drill;
  - rhythm: a rhythm tap drill (any key counts, and only timing is scored), then the bars with the metronome;
  - hands together: the weaker hand alone, then hands together one preset slower;
  - position shift: the bars around the shift, looped;
  - tempo ceiling: the slower preset, then the faster one.

  A test simulator (`api/tests/test_planted.py`) plants each pattern in a simulated student: each is found within 2 days and gets its remedy the same day. It resolves once the remedy works, and a pattern that never improves is marked stuck.
- **Drill generator (8.9):** drills are §5 notation served per student and built only from passed skills' material: reading, rhythm, scale, arpeggio and five-finger drills. There are standard fingering tables for all 12 major and harmonic minor scales and for arpeggios on white-key roots. A scale run of an octave or more in a piece takes the table's fingers.
- **Theory and ear-training scoring (7.8):**
  - Check questions score 1 point right the first time and 0.5 the second.
  - A question may be answered with buttons, for an identify question after listening.
  - A new **Echo** card plays a 2–8 note phrase for the student to play back. It is scored by edit distance, with 10% off for each replay.
  - A lesson's score is stored, and a theory skill passes on it.
- **The app plays the other hand (3, 4):** Listen mode, concept lessons and one-hand practice use a sampled piano, the Salamander Grand Piano (CC BY 3.0, 2 MB), served by the piano server. When a child practises one hand, the app plays the other. This is a per-student setting, on by default, and it is the backing for solo piano pieces.
- **Keyboard day (2.6):** Config > Latency calibration (the tap-along, 2.6.1) is built. The piano check saves the pedal and touch sensitivity it detects to the DeviceProfile, and the parent can also set them. `docs/keyboard-day.md` lists the tests that need the keyboard.
- **Song import skill v1 (10.4):** a project skill in `.claude/skills/import-song/`, with `tools/import_song.py` to convert, check, compare, report and promote.
  - Batches wait in `content/incoming/` for the parent's approval. Until staging exists (M7), approved pieces are promoted into `content/pieces/` (superseded in v0.23: batches are submitted to the server's review list).
  - The melody fingerprint (10.8) is built, and the checks use it.
  - The edition licence whitelist matches exactly: CC BY-NC and ND editions are used for checking only.

## v0.20 (Sep 28, 2026)

From building M3 before the reference arrived, and from a first hand import of 20 classical arrangements, `content/incoming/classical/NOTES.md`:
- **Song analysis built (6.8):** each thing an arrangement uses (a pitch in a hand, a note length, a time or key signature, the hands taking turns or playing together) is credited to the earliest skill whose constraints allow it. Those skills are its required skills. The featured skills are the newest one, plus the next newest when its notes or hands are in at least half the bars; a time signature, key or note length alone never makes a skill featured. Anything no skill allows is **beyond the map**, and that arrangement never unlocks until the map covers it. A skill map's `pieces` list now only says which skill a core piece was written for, and the build warns when the analysis disagrees. The analysis also records each bar's note count, so implicit review can score a required skill's own bars (8.4).
- **Analysis runs in the content build, not by a button (6.10):** content ships with each deploy (v0.19), so every deploy is analysed against the skill map it carries. Config > Content and analysis shows the coverage report and each piece's analysis. A Load content button and Re-run analysis wait until content is loaded without a deploy.
- **Concept lessons have a format (6.9):** one YAML file per skill in `content/lessons/`, with explain, show, hear, try, check and watch cards; notes are written `C4 D4:2 [C4,E4,G4]`. The build checks every skill has one (a warning on the placeholder map). Try is confirmed on the piano; Check takes a tapped or played key; a wrong answer goes back to Show (3).
- **Finger-number generator v1 (8.9):** fixed positions come from a skill's `position` constraint, and everything else from a lowest-effort search using Parncutt's finger-pair spans. The thumb passing under is cheap; a finger over the thumb costs more than a hand shift, as beginner fingerings prefer. It gives the standard C major scale fingering in both hands and agrees with Twinkle's printed fingering.
- **Notation (5):** grace notes are kept apart in `graces` (drawn, never scored); tuplet notes carry `tuplet: [3, 2]`; a clef change at the start of a bar is recorded per staff; `"_L"` or `"_R"` below a note in ABC sets its hand when it differs from its staff's; each playback entry has its `pass` through a repeat, and `verse` stays 1 in a piece without words. The tempo uses the metronome mark's beat unit (`Q:1/2=60` is 120 quarters), and a tie on one note of a chord ties only that note.
- **Songs and arrangements (5, 10.3):** a piece may name its `song` and `version` ("Beginner"); the library shows one card per song, placed where its easiest version opens, with a button per version.
- **Keyboard size (2.3, 5):** the build records 61 or 88 keys per arrangement from its range (C2–C7 fits 61) and warns when it needs 88.
- **Backing for wordless pieces (10.5, open; decided in v0.22: FluidSynth from notation):** YuE2 always sings, so it can't make backing tracks for piano pieces. Most classical piano pieces are accompanied by the pianist's other hand, so the first step is the app playing the other hand when a child practises one. For ensemble originals, a candidate is rendering accompaniment parts written in notation (from the original score, or arranged from the chords) with a sampled-instrument synthesizer such as FluidSynth: exact timing and any tempo, so no alignment step. To be evaluated before importing more songs.

## v0.19 (Sep 28, 2026)

From building M4 and M5, `api/app/engine.py`, and the practice simulator, `api/tests/simulator.py`:
- **Students and parent login built (M4):** the parent adds the students under Config; the first PIN is chosen in the app on a new piano server, and a forgotten PIN is cleared on the server (`python -m app.admin reset-pin`, 11.1). Per-student settings live on the server; device settings stay in the browser where they are measured and are copied to the DeviceProfile (5). The parent's own plays are stored with no student (3).
- **Content on the server:** until the content loader (M3), each deploy bundles the built skill map and piece index into the App API, so the lesson engine plans from the same content version the client shows (6.10). A piece's required and featured skills are its assigned skill until song analysis (6.8).
- **Every skill has a concept lesson** unless the skill map says `conceptLesson: false`. A skill whose prerequisites are passed but whose lesson is not done is shown as **Ready to learn** (its lightbulb glows); its songs open once the lesson is done (3, 8.1).
- **Stuck contact alternates (8.1):** the stuck skill's one short item is the tricky section one day and the whole piece one preset slower the next. The simulator showed that a section alone never passes the skill (only whole-item attempts pass), so a stuck skill stayed stuck for good.
- **The New slot's replacement is bounded (8.5):** when a skill passes mid-session, its remaining New items are replaced by the next skill's, taking no more time than they did. Without the bound a quick learner's session grew with every pass and was never completed, so the target never stepped up.
- **Implicit review needs half an interval (8.4):** a strong play counts as a review only once at least half the current review interval has passed, so a run of good plays on one day cannot climb the whole ladder.
- **Sessions fill their time (8.5, 8.6):** a longer target adds more of the new skills' pieces, and time still unplanned becomes extra "Your pick" items (up to 4). With nothing new to learn (end of content, or everything else waiting on a stuck skill), polish is no longer capped at 2.

## v0.18 (Sep 28, 2026)

From building M1 and M2, `client/`, `api/`:
- **Display offset direction:** the staff is drawn a per-device offset **behind** the estimated audio clock, not ahead of it (3, 5). v0.17 said "ahead"; the code and the iPad test hold it behind.
- **Plain Web Audio instead of Tone.js:** stems, clicks, count-in and the Listen tone need only a few Web Audio nodes, and the song clock reads the `AudioContext` directly, so Tone.js is dropped (2.7, 4).
- **Rewind threshold 6:** a phrase rewinds when its missed plus wrong notes reach **6**, or 25% of its notes, whichever is larger (3). A **wrong key counts twice**: the written note it replaced is missed, and the key itself is a wrong note, so 2 errors per wrong key made the first threshold of 2 rewind on a single slip. To be tightened after the MIDI tests if needed.
- **Built stack:** Svelte 5, TypeScript and Vite on the client; FastAPI with SQLite (numbered migrations) for the App API; the client outbox and client log are in place (2.7, 12).
- **Navigation (from the layout review):** the player picker lists each child and **Parent** (behind the PIN) as players; a bottom tab bar replaces Home (students: Today's Practice, Journey, Songs, My Progress; the parent: Journey, Songs, Config). Today's Practice shows the whole session as a path of items, checked off with their stars as soon as each is finished. The status strip leaves its left 110 px empty for MIDIWeb Browser's floating full-screen button (3).
- **Play screen controls:** two modes, **Play** (play-along) and **Listen**, each button starting and pausing its own mode, with a bars picker (**All bars** or one section, which then repeats: the old Section loop). A **Rewind** button goes back a set number of bars (2 by default) and counts as a rewind in Play mode; after the end it returns to the start. The Click button is now **Metro** (3).
- **Settings owners (flagged for M4):** everything is kept per device for now; in M4 the per-student settings (auto-rewind, backing volume, rewind bars, and per song the vocals, metronome and tempo preset) move to each student, set by the parent in Config, and the device settings (offsets, piano input) stay in Config > Device settings. The Play screen's settings sheet then shows only test readouts, to the parent (5, 12).

## v0.17 (Sep 27, 2026)

From feasibility tests 2–4 and four rounds of YuE2 listening, `feasibility/sync-probe/RESULTS.md`:
- **Song clock and notation:**
  - One song clock drives the staff, lyrics and audio. It reads the audio clock through `getOutputTimestamp()`, ignoring stale time stamps. On the iPad it ran at 60 fps, and the audio and display clocks agreed within 8–32 ppm, so no drift correction is needed. A per-device **display offset** (80 ms on the iPad A16) lines the notes up with the play line (3, 5).
  - Real public-domain hymns and songs convert to the §5 notation and render with no hand edits. Notes need a **pitch spelling** (5), and ABC Plus sources go through abc2xml first (10.4).
- **YuE2 input:** the melody sent to YuE2 has **one note per sung syllable** (melismas merged onto their first pitch). This cut the words sung on the wrong notes from 39% to 12%. Scores also keep their chords and start with a throwaway sung "Oh" bar.
- **Backing prompts:** they **name the backing instruments and how they play**, which made the backing follow the chords in 81% of spans instead of 58% (10.5).
- **Timing:** YuE2 still keeps its own pace (0.7% off, plus rubato), so every take is time-warped. The alignment uses pitch windows, with lyric forced alignment as the word check and fallback. 50% versions come from Rubber Band (10.5).
- **Accepted limitations:** YuE2 sings melismas as one held pitch, sometimes blurs the first word, puts an occasional stretch of words on other notes, and varies its backing. The Play screen gets a **Vocals on/off** button, and each song's check results are stored (3, 5, 10.5).

## v0.16 (Sep 24, 2026)

From the feasibility tests, `feasibility/RESULTS.md`.

The piano site is served at the server's fixed IP address with the server's own certificate authority, because the router cannot hold local DNS names and no public issuer certifies an `.internal` name (2.5). On the iPad A16, MIDIWeb Browser trusts that certificate authority and offers Web MIDI, and saved data, Wake Lock, audio, speech, video and 60 fps staff scrolling all passed. **MIDI itself is untested:** the Jikada JK-825 has no MIDI, so a new keyboard is needed (2.3). MIDIWeb Browser's full-screen mode is lost when the app relaunches, and a page cannot turn it on, but the page can detect it and show a reminder (2.2). In full-screen mode the top of the screen ignores taps, so the top strip of every screen shows status only (3). The YuE2 media spike passed and YuE2 is confirmed as the media engine: it sings a supplied melody (92-98% of notes on pitch) within 8 GB of GPU memory, but its timing only roughly follows the score, so the alignment step is essential (10.5, 12).

## v0.15 (Sep 23, 2026)

From the v0.14 review.

The skill map is a **branching map** (prerequisites create forks and joins), not a single line, so several skills can be in progress at once. A skill passes at 3 stars; **Guided sessions may use pieces that need one Current skill beyond the passed skills**, while Free Play and the library unlock only from passed skills (6.8, 8.1). **Stacked practice aids are for practice and do not pass a skill**; only whole-item attempts pass (7.5). A student who has trouble gets gentle **"Try it another way"** options after 3 tries, and a **stuck** skill gets more support practice in the session, never a "failed" message and never a free pass (8.1). **Rhythm skills also need timing stars to pass.** There is no minimum practice to pass and no daily cap on new skills. **Mastery is a stored running value** updated after every attempt, with the best-so-far kept (8.2). Handling of content changes behind a student's progress moves to future enhancements (section 14).

## v0.14 (Sep 23, 2026)

The dev box (Claude Code, the three skills, and YuE2) reaches the piano server only through a new Skill API, and parents queue content requests in Parental Controls; the server runs no Claude or GPU work. Tempo uses four presets (50%, 75%, 90%, 100%). Practice now centres on normal play-along with a smooth automatic rewind (section 3, "Play and smooth rewind"); wait mode becomes an optional aid built later, with no vocals or accompaniment.

## v0.13 (Sep 23, 2026)

From the v0.12 review.

All data now lives in one server database on the home network, so any device a child signs into picks up their progress; the Lesson Engine moves to the server; the performance evaluator is fully specified, including a practice-aid factor so 5 stars are only possible at full conditions; songs unlock by their place on the skill map; song media (vocals, accompaniment) and concept videos are produced by Claude skills before the parent's single approval; a parent mode (PIN login/logout) replaces a separate preview page; new sections cover security, backup, logging and testing; Bluetooth MIDI, headphones, placement and notifications move to a future enhancements list. See section 15 of architecture.md for the full decisions log.
