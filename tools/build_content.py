"""Build the content from content/: the skill map and concept lessons, and every song.

    tools/.venv/bin/python tools/build_content.py

Writes client/public/content/ (skillmap.json, lessons/<skill>.json, and the lesson voice's recordings
in lessons/voice/ with their index, lessons/voice.json), which deploys with the app,
and build/songs/ (<id>.json, index.json and media/), which doesn't: every song reaches the app
through the piano server's library (v0.27, arch §6.10, §10.7). `import_song.py submit` sends songs
to its review list, and `tools/deploy.sh --seed-songs` loads them straight into the library (once,
for the songs that were built into the app before v0.27). Both folders are generated and gitignored.

The skill-map checks are the content loader's validation (arch §6.10): unique ids and sequence
numbers, prerequisites that exist and come earlier, constraints that parse, and each skill's
practice pieces. Every song goes through song analysis (api/app/analysis.py, §6.8), which decides
its required and featured skills, map point and skill measures. A skill's `pieces` list is its
**practice pieces** (v0.25: one concept per Journey bubble, and the bubble's songs): songs from
content/pieces/, at least 2, each in one skill's list only. Each must feature the skill and
need nothing beyond it and the skills before it on the map (its prerequisites, and theirs), so it
is Guided-ready as soon as the skill is Current. On the placeholder map these are warnings.
"""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import sys
from pathlib import Path

import yaml
from music21 import pitch

import notation as nt

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "api"))
from app import analysis, fingering  # noqa: E402  (shared with the App API)
from app.content import song_version, song_words  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent / "voice"))
import spoken  # noqa: E402  (the lesson voice's lines, tools/voice)

ROOT = Path(__file__).resolve().parent.parent
CONTENT = ROOT / "content"
OUT = ROOT / "client" / "public" / "content"
SONGS = ROOT / "build" / "songs"   # every song, built, for the library (not deployed with the app)
MEDIA = SONGS / "media"
MEDIA_SRC = CONTENT / "media"      # the media skill's stems (gitignored, arch §10.5)
APPROVED = CONTENT / "library"     # the approved curriculum and starter songs (tools/library_export.py, Git LFS stems)
TRACKS = {"reading", "rhythm", "technique", "theory", "repertoire", "musicianship"}
PASS_NEEDS = {"timing", "dynamics"}       # scorers a skill can need for its pass (v0.50, arch §7.7)
PRESETS = ("100", "90", "75", "50")
KEYS_61 = (36, 96)          # C2-C7: a 61-key keyboard (arch §2.3); anything outside needs 88 keys


class ContentError(Exception):
    pass


def midi(name: str) -> int:
    return pitch.Pitch(name).midi


def load_skill_maps():
    maps = []
    for path in sorted((CONTENT / "skillmap").glob("*.yaml")):
        data = yaml.safe_load(path.read_text())
        data["file"] = path.name
        maps.append(data)
    return maps


def validate_skill_maps(maps, piece_ids):
    """Returns (skills sorted by sequence, errors, warnings)."""
    errors, warnings, skills = [], [], []
    for m in maps:
        for s in m.get("skills", []):
            skills.append({**s, "map": m["map"], "level": m["level"], "placeholder": bool(m.get("placeholder"))})
    by_id, by_seq = {}, {}
    for s in skills:
        sid = s.get("id")
        if not sid:
            errors.append(f"skill without an id: {s.get('name')}")
            continue
        if sid in by_id:
            errors.append(f"duplicate skill id {sid}")
        by_id[sid] = s
        seq = s.get("sequence")
        if not isinstance(seq, int):
            errors.append(f"{sid}: sequence must be a whole number")
        elif seq in by_seq:
            errors.append(f"{sid}: sequence {seq} already used by {by_seq[seq]}")
        else:
            by_seq[seq] = sid
        if s["placeholder"] and not sid.startswith("placeholder."):
            errors.append(f"{sid}: placeholder skill ids must start with 'placeholder.'")
        if s.get("track") not in TRACKS:
            errors.append(f"{sid}: unknown track {s.get('track')!r}")
        # the scorers a pass also needs 3 stars from (v0.50, arch §7.7): a rhythm skill needs timing anyway
        needs = s.get("passNeeds", [])
        if not isinstance(needs, list) or any(n not in PASS_NEEDS for n in needs):
            errors.append(f"{sid}: passNeeds must be a list of {', '.join(sorted(PASS_NEEDS))}")
    listed = {}
    for s in skills:
        sid = s.get("id")
        for p in s.get("prerequisites", []):
            if p not in by_id:
                errors.append(f"{sid}: prerequisite {p} does not exist")
            elif isinstance(s.get("sequence"), int) and by_id[p].get("sequence", 1e9) >= s["sequence"]:
                errors.append(f"{sid}: prerequisite {p} must have a lower sequence number")
        for p in s.get("pieces", []):
            if p not in piece_ids:
                errors.append(f"{sid}: piece {p} does not exist")
            elif p in listed:
                errors.append(f"{sid}: piece {p} is already a practice piece of {listed[p]}")
            else:
                listed[p] = sid
        try:
            analysis.Constraints(s)
        except (ValueError, TypeError) as e:
            errors.append(f"{sid}: constraints don't parse ({e})")
    skills.sort(key=lambda s: s.get("sequence", 0))
    return skills, errors, warnings


def ancestors(skills):
    """Each skill's prerequisites, and theirs, all the way back."""
    by_id = {s["id"]: s for s in skills}
    out: dict[str, set[str]] = {}

    def up(sid):
        if sid not in out:
            out[sid] = set()
            for p in by_id.get(sid, {}).get("prerequisites", []):
                out[sid] |= {p} | up(p)
        return out[sid]
    for s in skills:
        up(s["id"])
    return out


def coverage(skills, analyses):
    """Each skill's practice pieces (its `pieces` list, see the module docstring): at least 2 songs
    (§6.8, §6.10), each featuring the skill and needing only it and the skills before it.
    Errors on a real map, warnings on the placeholder map. Returns (errors, warnings, pieces
    featuring each skill, from the analysis)."""
    errors, warnings = [], []
    featuring = {s["id"]: [p for p, a in analyses.items() if s["id"] in a["featuredSkills"]] for s in skills}
    before = ancestors(skills)
    names = {s["id"] for s in skills}
    for s in skills:
        out = warnings if s.get("placeholder") else errors
        practice = [p for p in s.get("pieces", []) if p in analyses]
        if len(practice) < 2:
            out.append(f"{s['id']}: {len(practice)} practice piece(s); the loader needs at least 2 (§6.10)")
        for p in practice:
            a = analyses[p]
            if a.get("beyondMap"):
                out.append(f"{s['id']}: practice piece {p} is beyond the map ({', '.join(a['beyondMap'])})")
            elif s["id"] not in a["featuredSkills"]:
                out.append(f"{s['id']}: practice piece {p} features {a['featuredSkills']}, not this skill")
            late = [r for r in a["requiredSkills"] if r in names and r != s["id"] and r not in before[s["id"]]]
            if late:
                out.append(f"{s['id']}: practice piece {p} needs {', '.join(late)}, which isn't before it on the map")
    return errors, warnings, featuring


def build_piece(pid, meta, media_root=None):
    """(notation dict, media dict or None, warnings)"""
    phrase_bars = int(meta.get("phraseBars", 2))
    if "abc" in meta:
        nota, warnings = full_notation(meta)
        if meta.get("play") == "melody":
            # a full score (a hymn's four parts): the child plays the top line; the media skill
            # keeps the other voices for the backing (arch §10.5)
            nt.melody_only(nota, phrase_bars)
        if meta.get("verses"):
            nt.limit_verses(nota, int(meta["verses"]), phrase_bars)
        if meta.get("letters"):
            # a pre-staff piece (Level 0 Units 1 to 3): every note head carries its letter name, and
            # the analysis credits its notes to the pre-staff skills (analysis.py)
            nota["header"]["letters"] = True
        if meta.get("dynamics"):
            add_dynamics(nota, meta["dynamics"])
        if meta.get("pedal"):
            add_pedal(nota, meta["pedal"])
        if meta.get("marks"):
            add_marks(nota, meta["marks"])
        # `_noMedia`: the media skill building the notation it makes the media for
        return nota, None if meta.get("_noMedia") else media_for(pid, nota, media_root), warnings
    if meta.get("fromLibrary"):
        return build_from_library(pid)
    raise ContentError(f"{pid}: needs an `abc` block, or `fromLibrary: true` for a song whose approved copy is its source")


# how hard the app's piano plays each dynamic mark (a MIDI velocity; the player scales its level by it)
DYNAMIC_VELOCITY = {"pp": 30, "p": 45, "mp": 60, "mf": 75, "f": 100, "ff": 115}


def add_dynamics(nota, marks):
    """`dynamics: {1: f, 5: p}` in a piece's header (the ABC reader drops !f!): each mark from the
    start of that written bar (or "bar:beat" from that beat, v0.58), drawn under the music (arch §5 dynamics[]); every note from there
    to the next mark gets its velocity, so Listen plays it loud or soft."""
    out = []
    for bar, mark in marks.items():
        if mark not in DYNAMIC_VELOCITY:
            raise ContentError(f"dynamics: {mark!r} is not one of {', '.join(DYNAMIC_VELOCITY)}")
        out.append({"beat": bar_beat(nota, bar, "dynamics"), "mark": mark})   # a bar, or "bar:beat" (v0.58)
    out.sort(key=lambda d: d["beat"])
    nota["dynamics"] = out
    for n in nota["notes"]:
        at = [d for d in out if d["beat"] <= n["start"] + 1e-6]
        if at:
            n["velocity"] = DYNAMIC_VELOCITY[at[-1]["mark"]]


def bar_beat(nota, at, what):
    """A written place in a piece's header: a bar number (its start), or "bar:beat" (beat 1 is the
    bar's first), as a beat of the written score."""
    starts = {m["number"]: (m["start"], m["duration"]) for m in nota["measures"]}
    bar, _, beat = str(at).partition(":")
    if not bar.isdigit() or int(bar) not in starts:
        raise ContentError(f"{what}: there is no bar {at}")
    start, length = starts[int(bar)]
    off = float(beat) - 1 if beat else 0.0
    if not 0 <= off < float(length):
        raise ContentError(f"{what}: bar {bar} has no beat {beat}")
    return float(start) + off


def add_pedal(nota, spans):
    """`pedal: [[1, 4], [5, 8]]` in a piece's header (v0.58, Level 1's damper pedal): the pedal goes
    down at the start of the first bar and comes up at the end of the last (or "bar:beat" for either
    end, the up at that beat). Drawn under the bass staff as Ped. and a line; the app's piano lets the
    notes ring until the pedal comes up. Nothing about it is scored (arch §7.7)."""
    out = []
    for span in spans:
        if not isinstance(span, (list, tuple)) or len(span) != 2:
            raise ContentError(f"pedal: {span!r} is not [down, up]")
        down = bar_beat(nota, span[0], "pedal")
        up_at = str(span[1])
        if ":" in up_at:
            up = bar_beat(nota, up_at, "pedal")
        else:
            m = next((m for m in nota["measures"] if m["number"] == int(up_at)), None)
            if m is None:
                raise ContentError(f"pedal: there is no bar {up_at}")
            up = float(m["start"] + m["duration"])
        if up <= down:
            raise ContentError(f"pedal: {span!r} comes up before it goes down")
        out.append({"start": down, "end": up})
    nota["pedal"] = sorted(out, key=lambda x: x["start"])


MARK_WORDS = 40


def add_marks(nota, marks):
    """`marks: {9: "rit.", "13:3": "grow louder"}` in a piece's header (v0.58): words of expression
    printed above the music from that written place (rit., a tempo, grow louder). Drawn only: the
    song's clock and stems keep their tempo."""
    out = []
    for at, text in marks.items():
        if not isinstance(text, str) or not text.strip() or len(text) > MARK_WORDS:
            raise ContentError(f"marks: {text!r} at {at} should be a few words")
        out.append({"beat": bar_beat(nota, at, "marks"), "text": text.strip()})
    nota["marks"] = sorted(out, key=lambda x: x["beat"])


def full_notation(meta):
    """The whole written score of an `abc:` piece, before `play: melody` or `verses:` cut it."""
    score = nt.parse_abc(meta["abc"])
    hand = "L" if meta.get("hands") == "L" else "R"
    # Level 1's marks (staccato, accents, slurs, written fingers) for songs above Level 0 (notation.py)
    nota, warnings = nt.build_notation(score, hand_for_single_staff=hand, phrase_bars=int(meta.get("phraseBars", 2)),
                                       marks=meta.get("level") not in (None, "Level 0"))
    # the ABC reader drops syllables past the last note of their line without a word: Bouncing Ball's
    # last word ("park") was never sung, nor shown (Dec 4, 2026). Counted on the score as read, before
    # the notation keeps one word where both hands sing at once
    written, attached = written_syllables(meta["abc"]), sum(len(n.lyrics) for n in score.recurse().notes)
    if written > attached:
        warnings = [*warnings, f"its words have {written} syllables but only {attached} reach a note; the extra ones "
                               "are dropped, never shown or sung (count the notes under each w: line)"]
    # a w: line gives a tied-to note a syllable of its own unless `_` holds the one before: Row Your
    # Boat (with the C chord)'s "mer-" landed on the held G of "stream", shown and sung a bar early,
    # every word after it a note early (the parent, Dec 4, 2026)
    tied = [n for n in score.recurse().notes if any(l.text for l in n.lyrics) and n.tie is not None and n.tie.type in ("stop", "continue")]
    if tied:
        bars = ", ".join(str(n.measureNumber) for n in tied[:5])
        warnings = [*warnings, f"{len(tied)} syllable(s) on the held half of a tied note (bar {bars}): write `_` in "
                               "the w: line there to hold the syllable before"]
    return nota, warnings


def written_syllables(abc: str) -> int:
    """Syllables in an ABC's w: lines: words split at spaces and hyphens; `*` (a note without a
    word), `_` (a held syllable) and `|` (to the next bar) aren't syllables, and `~` joins words."""
    n = 0
    for line in abc.splitlines():
        if line.startswith("w:"):
            text = line[2:].replace("\\-", "")
            n += sum(1 for t in re.split(r"[\s-]+", text) if t.strip("_") and t not in ("*", "|"))
    return n


def media_for(pid, nota, media_root=None):
    """The piece's stems from the media skill (content/media/<pid>/media.json, arch §10.5, or
    <media_root>/<pid>/ for a batch under review), copied into the client; None when it has none.
    The stems were made for this notation: a piece whose playback length or tempo changed since is
    an error (re-run the media skill)."""
    src = (media_root or MEDIA_SRC) / pid
    if not (src / "media.json").exists():
        return None
    media = json.loads((src / "media.json").read_text())
    if abs(float(media["beats"]) - float(nota["length"])) > 1e-6 or abs(float(media["bpm"]) - float(nota["header"]["tempo"])) > 0.5:
        raise ContentError(f"{pid}: its media was made for {media['beats']} beats at {media['bpm']} a minute, the piece now "
                           f"has {float(nota['length'])} at {nota['header']['tempo']}; re-run the media skill (tools/media/media.py)")
    dest = MEDIA / pid
    dest.mkdir(parents=True, exist_ok=True)
    presets = {}
    for key, p in media["presets"].items():
        entry = {"ratio": p["ratio"]}
        for stem in ("vocals", "accompaniment"):
            if not p.get(stem):
                continue
            f = src / p[stem]
            if not (dest / f.name).exists() or (dest / f.name).stat().st_size != f.stat().st_size:
                shutil.copy2(f, dest / f.name)
            entry[stem] = {"url": f"media/{pid}/{f.name}", "bytes": f.stat().st_size}
        presets[key] = entry
    return {"engine": media["engine"], "take": media.get("take"), "padBeats": media["padBeats"], "bpm": media["bpm"],
            "presets": presets, "check": media.get("check")}


def build_from_library(pid):
    """A song with no ABC source (v0.51): Amazing Grace, whose notation and stems the sync probe made
    (feasibility/sync-probe, convert.py to build_site.py, on the GPU). Its approved copy in
    content/library/ is its source, so every install builds it the same way; the stems were aligned
    to exactly this notation."""
    f = APPROVED / f"{pid}.json"
    if not f.exists():
        raise ContentError(f"{pid}: {f.relative_to(ROOT)} missing; export it from the library (tools/library_export.py --only {pid})")
    piece = json.loads(f.read_text())
    nota, src = piece["notation"], piece.get("media")
    if not src:
        return nota, None, []
    dest = MEDIA / pid
    dest.mkdir(parents=True, exist_ok=True)
    presets = {}
    for key, p in src["presets"].items():
        entry = {"ratio": p["ratio"]}
        for stem in ("vocals", "accompaniment"):
            if not p.get(stem):
                continue
            name = Path(p[stem]["url"]).name
            stem_file = APPROVED / "media" / pid / name
            if not stem_file.exists() or stem_file.open("rb").read(24) == b"version https://git-lfs":
                raise ContentError(f"{pid}: {stem_file.relative_to(ROOT)} isn't here; fetch the stems with git lfs pull")
            if not (dest / name).exists() or (dest / name).stat().st_size != stem_file.stat().st_size:
                shutil.copy2(stem_file, dest / name)
            entry[stem] = {"url": f"media/{pid}/{name}", "bytes": stem_file.stat().st_size}
        presets[key] = entry
    media = {k: src[k] for k in ("engine", "take", "padBeats", "bpm", "check") if k in src}
    return nota, {**media, "presets": presets}, []


LESSONS = CONTENT / "lessons"
CARD_KINDS = {"explain", "show", "hear", "try", "check", "echo", "watch"}


def parse_notes(text, rests=False, staff=False):
    """'C4 D4:2 [C4,E4,G4]' -> [{pitches, spelled, beats}]: a note or chord, and its beats (default 1).
    With `rests` (what the lesson plays or shows, not what the child plays), `r` or `r:2` is a silence.
    With `staff` (the notes of a Show or Try card, v0.63), also: `|` a bar line, `G4:2-` a tie to the
    next note, and `[F3:2,C4]` a note of the chord held longer than the step."""
    out, bar = [], False
    for tok in str(text).split():
        if staff and tok == "|":
            if bar or not out:
                raise ValueError("a bar line goes between two notes")
            bar = True
            continue
        if staff:
            out.append(staff_note(tok, rests))
            if bar:
                out[-1]["bar"], bar = True, False
            continue
        m = re.fullmatch(r"(\[[^\]]+\]|[^:\s]+)(?::([\d.]+))?", tok)
        if not m:
            raise ValueError(f"can't read {tok!r}")
        if rests and m.group(1) == "r":
            out.append({"pitches": [], "spelled": [], "beats": float(m.group(2) or 1)})
            continue
        names = m.group(1).strip("[]").split(",")
        pitches = [analysis.midi(n) for n in names]
        spelled = []
        for n in names:
            nm = re.fullmatch(r"([A-Ga-g])([#♯b♭]*)(-?\d+)", n.strip())
            spelled.append({"step": nm.group(1).upper(), "alter": sum(1 if c in "#♯" else -1 for c in nm.group(2)),
                            "octave": int(nm.group(3))})
        if any(not 21 <= p <= 108 for p in pitches):
            raise ValueError(f"{tok} is off the piano")
        out.append({"pitches": pitches, "spelled": spelled, "beats": float(m.group(2) or 1)})
    if bar:
        raise ValueError("a bar line goes between two notes")
    for a, b in zip(out, [*out[1:], None]):
        if a.get("tie") and (b is None or b["pitches"] != a["pitches"]):
            raise ValueError("a tie joins two notes of the same pitch")
    return out


STAFF_BEATS = {0.5, 1, 1.5, 2, 3, 4}       # the lengths the lesson staff can write (renderMini)


def staff_note(tok, rests):
    """One step of a Show or Try card's staff (parse_notes, `staff`)."""
    tie = tok.endswith("-")
    holds = None
    if m := re.fullmatch(r"\[([^\]]*:[^\]]*)\](:[\d.]+)?", tok.rstrip("-")):
        names = [n.partition(":") for n in m.group(1).split(",")]
        step = m.group(2) or ""
        holds = [float(h or step[1:] or 1) for _, _, h in names]
        tok = f"[{','.join(n for n, _, _ in names)}]{step}"
    note = parse_notes(tok.rstrip("-"), rests)[0]
    if holds:
        note["holds"] = holds
    if tie:
        note["tie"] = True
    for b in [note["beats"], *(holds or [])]:
        if b not in STAFF_BEATS:
            raise ValueError(f"{tok}: one note can't last {b:g} beats on the staff (tie two)")
    return note


def staff_marks(card, marks):
    """A Show or Try card's `staff:` (v0.63): the marks its lesson teaches, drawn on its staff.
    `time: 3/4` (its bars are then checked), `slurs: [[1, 4]]`, `staccato:`, `accent:` and `fermata:`
    (`all`, or a list), `dynamic: f` (from the first note, or `{1: f, 4: p}`), `tempo: Allegro`, `words: {4: rit.}` (above that note), `labels: [I, V7]` (one a note), and `pedal`,
    `fingers` and `letters` (true). Notes are counted from 1 here, from 0 in the app."""
    notes, out = card["notes"], {}

    def places(v):
        v = list(range(1, len(notes) + 1)) if v == "all" else v
        if not isinstance(v, list) or any(not isinstance(i, int) or not 1 <= i <= len(notes) for i in v):
            raise ValueError(f"staff: {v!r} should be the numbers of notes, 1 to {len(notes)}")
        return [i - 1 for i in v]
    for k, v in marks.items():
        if k in ("staccato", "accent", "fermata"):
            out[k] = places(v)
        elif k == "slurs":
            out[k] = [places(s) for s in v]
            if any(len(s) != 2 or s[0] >= s[1] for s in out[k]):
                raise ValueError(f"staff: a slur is [first note, last note], not {v!r}")
        elif k == "labels":
            if len(v) != len(notes):
                raise ValueError("staff: labels and notes differ in length")
            out[k] = [str(x) for x in v]
        elif k == "dynamic":
            out[k] = [[places([i])[0], d] for i, d in (v if isinstance(v, dict) else {1: v}).items()]
            for _, d in out[k]:
                if d not in DYNAMIC_VELOCITY:
                    raise ValueError(f"staff: {d!r} is not one of {', '.join(DYNAMIC_VELOCITY)}")
        elif k == "time":
            if not re.fullmatch(r"\d/4", str(v)):
                raise ValueError(f"staff: can't write the time signature {v!r}")
            out[k] = v
        elif k == "tempo":
            out[k] = str(v)
        elif k == "words":
            out[k] = [[places([i])[0], str(w)] for i, w in v.items()]
        elif k in ("pedal", "fingers", "letters"):
            out[k] = bool(v)
        else:
            raise ValueError(f"staff: unknown mark {k!r}")
    if out.get("fingers") and not card.get("fingers"):
        raise ValueError("staff: the card has no fingers to show")
    if "time" in out:
        bars = [0.0]
        for n in notes:
            if n.get("bar"):
                bars.append(0.0)
            bars[-1] += n["beats"]
        full = int(out["time"][0])
        # an upbeat: a short first bar, which the last one makes up
        upbeat = len(bars) > 2 and bars[0] < full and bars[0] + bars[-1] == full
        if any(b != full for b in (bars[1:-1] if upbeat else bars)):
            raise ValueError(f"staff: its bars have {', '.join(f'{b:g}' for b in bars)} beats, not {out['time'][0]}")
    return out


def check_question(q):
    """A Check question: find a key (`answer: C4`), or tap one of `choices` (`answer: "3"`), after
    optionally hearing something (`hear: C4 E4 G4`: an identify question, §7.8)."""
    if "choices" in q:
        choices = [str(x) for x in q["choices"]]
        if str(q["answer"]) not in choices:
            raise ValueError(f"answer {q['answer']!r} is not one of the choices")
        out = {"text": q["text"], "choices": choices, "answer": str(q["answer"])}
    else:
        out = {"text": q["text"], "answer": parse_notes(q["answer"])[0]}
    if q.get("hear"):
        out["hear"] = parse_notes(q["hear"], rests=True)
    return out


def build_lesson(path, skill_ids):
    """A concept lesson (arch §3, §6.9): YAML cards -> the JSON the lesson screen plays."""
    data = yaml.safe_load(path.read_text())
    sid = data.get("skill")
    if sid not in skill_ids:
        raise ContentError(f"{path.name}: skill {sid!r} is not in the skill map")
    cards = []
    for i, c in enumerate(data.get("cards") or []):
        kind = c.get("kind")
        where = f"{path.name} card {i + 1}"
        if kind not in CARD_KINDS:
            raise ContentError(f"{where}: unknown kind {kind!r}")
        card = {"kind": kind, "text": c.get("text", "")}
        try:
            if kind in ("show", "try"):
                card["notes"] = parse_notes(c["notes"], rests=kind == "show", staff=True)
                fingers = c.get("fingers")
                if fingers is not None and len(fingers) != len(card["notes"]):
                    raise ValueError("fingers and notes differ in length")
                # a chord has a list: a finger for each of its notes, as written
                if any(len(n["pitches"]) > 1 and f is not None and not isinstance(f, list) for f, n in zip(fingers or [], card["notes"])):
                    raise ValueError("a chord needs a list of fingers, one for each of its notes")
                if any(isinstance(f, list) and len(f) != len(n["pitches"]) for f, n in zip(fingers or [], card["notes"])):
                    raise ValueError("a step's list of fingers needs one for each of its notes")
                card.update(fingers=fingers, hand=c.get("hand", "R"), clef=c.get("clef", "treble"))
                if c.get("staff"):
                    card["marks"] = staff_marks(card, c["staff"])
            if kind == "hear":
                # `level` (0 to 1): how hard the app's piano plays it, for loud and soft (forte, piano)
                card.update(play=parse_notes(c["play"], rests=True), tempo=c.get("tempo", 90), level=c.get("level", 1))
                if c.get("contrast"):
                    card["contrast"] = {"text": c["contrast"].get("text", ""),
                                        "play": parse_notes(c["contrast"]["play"], rests=True),
                                        "level": c["contrast"].get("level", 1)}
            if kind == "check":
                card["questions"] = [check_question(q) for q in c["questions"]]
            if kind == "echo":
                card.update(play=parse_notes(c["play"]), tempo=c.get("tempo", 80))
                if not 2 <= len(card["play"]) <= 8:
                    raise ValueError("an echo phrase has 2 to 8 notes (arch §7.8)")
            if kind == "watch":
                card["video"] = c["video"]
        except (KeyError, ValueError) as e:
            raise ContentError(f"{where}: {e}")
        cards.append(card)
    kinds = [c["kind"] for c in cards]
    if "explain" not in kinds:
        raise ContentError(f"{path.name}: needs an explain card")
    return {"skill": sid, "title": data.get("title", sid), "cards": cards}


def lesson_voice(out: Path) -> list[str]:
    """The lesson voice (arch §10.5, v0.34): copy each line's recording (content/lessons/voice/, made by
    tools/voice/lesson_voice.py) into the app, with an index by the text shown. Returns the lines with
    no up-to-date recording, which the device's own voice reads."""
    lines, man = spoken.lines(), spoken.manifest()
    (out / "voice").mkdir()
    index, missing = {}, []
    for text, line in lines.items():
        name = spoken.recorded(text, line, man)
        src = spoken.VOICE_DIR / name if name else None
        if not src or src.stat().st_size < 1024 and src.read_bytes().startswith(b"version https://git-lfs"):
            missing.append(text)        # not recorded yet, or only its Git LFS pointer (git lfs pull)
            continue
        shutil.copy2(src, out / "voice" / name)
        index[text] = f"voice/{name}"
    (out / "voice.json").write_text(json.dumps(index, indent=1, ensure_ascii=False))
    return missing


def content_version() -> str:
    """A short hash of the deployed content's sources: the skill map and lessons (arch §5
    ContentVersion). Songs have their own version, from their notes (app.content.song_version)."""
    h = hashlib.sha256()
    for p in sorted([*CONTENT.glob("skillmap/*.yaml"), *CONTENT.glob("lessons/*.yaml")]):   # not incoming/ or private/
        h.update(str(p.relative_to(CONTENT)).encode() + b"\0" + p.read_bytes())
    return h.hexdigest()[:12]


NEVER_NAME = CONTENT / "private" / "never-name.txt"


def never_named(dirs) -> list[str]:
    """The built content may not name a reference curriculum (arch §6.2, v0.41): the names, one per
    line, are in content/private/never-name.txt, which is never committed. Returns "file: name" for
    each built file that has one; without the list there is nothing to check."""
    if not NEVER_NAME.exists():
        return []
    names = [n.strip() for n in NEVER_NAME.read_text().splitlines() if n.strip() and not n.startswith("#")]
    found = []
    for d in dirs:
        for f in sorted(d.rglob("*.json")):
            text = f.read_text(errors="ignore")
            found += [f"{f.relative_to(ROOT)}: {n}" for n in names
                      if re.search(rf"\b{re.escape(n)}\b", text, re.IGNORECASE)]
    return found


ANALYSIS_KEYS = ("barNotes", "requiredSkills", "featuredSkills", "mapPoint", "skillMeasures", "beyondMap")


def make_piece(pid, meta, skills, parsed, version=None, written_for=None, media_root=None):
    """One song built, analysed and fingered, as the library holds it: (piece, index entry,
    warnings). Also used by the song import skill's checks (tools/import_song.py). Its version is
    its notes' (song_version), which intake gives it too; `version` is unused (kept for callers)."""
    nota, media, warnings = build_piece(pid, meta, media_root)
    warnings = list(warnings)
    lo, hi = nota["header"]["range"]
    keyboard = 61 if KEYS_61[0] <= lo and hi <= KEYS_61[1] else 88
    if keyboard == 88:
        warnings.append(f"range {pitch.Pitch(midi=lo).nameWithOctave}-{pitch.Pitch(midi=hi).nameWithOctave} "
                        "goes beyond C2-C7, so it needs an 88-key keyboard")
    an = analysis.analyze(nt.jsonable(nota), skills, parsed, written_for)
    # finger numbers for every note without one (§8.9), in a hand position: the one of the skill it
    # was written for, else of its newest featured skill, when that skill has one
    by_id = {s["id"]: s for s in skills}
    positions = [((by_id.get(k) or {}).get("constraints") or {}).get("position") for k in [written_for, *an["featuredSkills"][:1]]]
    fing = fingering.generate(nota, next((x for x in positions if x), None))
    warnings += fing["flagged"]
    piece = {"id": pid, "title": meta["title"], "composer": meta.get("composer"), "kind": "song",
             # several arrangements of one song (arch §5 Song -> Arrangements): `song` ties them, `version` names each
             "song": meta.get("song", pid), "songTitle": meta.get("songTitle", meta["title"]), "version": meta.get("version"),
             "genre": meta.get("genre"), "level": meta.get("level"), "hands": meta.get("hands", "R"),
             # the skill it practises: the one it was written for, else the newest featured skill (§6.8)
             "skillId": None if an["beyondMap"] or not an["featuredSkills"] else
                        written_for if written_for in an["featuredSkills"] else an["featuredSkills"][0],
             "contentVersion": song_version(nt.jsonable(nota)), "keyboardSize": keyboard, "fingeringSource": fing["source"], **an,
             "notation": nt.jsonable(nota), "media": media}
    if meta.get("fromLibrary"):           # its fingers came with the approved copy: say where they came from first
        piece["fingeringSource"] = json.loads((APPROVED / f"{pid}.json").read_text()).get("fingeringSource") or fing["source"]
    entry = ({k: piece[k] for k in ("id", "title", "composer", "kind", "genre", "level", "hands", "skillId", "keyboardSize",
                                    "song", "songTitle", "version")}
             | {"tempo": nota["header"]["tempo"], "timeSig": nota["header"]["timeSig"],
                "measures": len(nota["playbackOrder"]), "beats": float(nota["length"]), "phrases": len(nota["phrases"]),
                "hasMedia": media is not None, "contentVersion": piece["contentVersion"], "words": song_words(nota)} | an)
    return piece, entry, warnings


def song_info(meta):
    """What the parent sees about a song in the review list, from its header (as intake takes it)."""
    out = {k: meta[k] for k in ("level", "hands", "version", "songTitle", "source", "license", "tempoSource", "notes", "flags")
           if meta.get(k) is not None}
    return out


def main():
    version = content_version()
    pieces_meta = {p.stem: yaml.safe_load(p.read_text()) for p in sorted((CONTENT / "pieces").glob("*.yaml"))}
    maps = load_skill_maps()
    skills, errors, warnings = validate_skill_maps(maps, set(pieces_meta))
    if errors:
        print("Skill map errors:\n  " + "\n  ".join(errors), file=sys.stderr)
        return 1

    for d in (OUT, SONGS):
        if d.exists():
            shutil.rmtree(d)
        d.mkdir(parents=True)
    written_for = {p: s["id"] for s in skills for p in s.get("pieces", [])}
    parsed = {s["id"]: analysis.Constraints(s) for s in skills}
    index, analyses = [], {}
    for pid, meta in pieces_meta.items():
        try:
            piece, entry, w = make_piece(pid, meta, skills, parsed, written_for=written_for.get(pid))
        except ContentError as e:
            print(f"error: {e}", file=sys.stderr)
            return 1
        warnings += [f"{pid}: {x}" for x in w]
        nota, media, an = piece["notation"], piece["media"], {k: piece[k] for k in ANALYSIS_KEYS}
        analyses[pid] = an
        (SONGS / f"{pid}.json").write_text(json.dumps({**piece, "info": song_info(meta)}, indent=1))
        index.append(entry)
        print(f"{pid}: {len(nota['notes'])} notes, {len(nota['playbackOrder'])} bars in playback order, "
              f"{len(nota['phrases'])} phrases" + (f", media {', '.join(media['presets'])}" if media else ""))

    # concept lessons: one for every skill unless the map says `conceptLesson: false` (§6.10)
    (OUT / "lessons").mkdir()
    lessons = {}
    for path in sorted(LESSONS.glob("*.yaml")):
        try:
            lesson = build_lesson(path, {s["id"] for s in skills})
        except ContentError as e:
            print(f"error: {e}", file=sys.stderr)
            return 1
        if lesson["skill"] in lessons:
            print(f"error: two lessons for {lesson['skill']}", file=sys.stderr)
            return 1
        lessons[lesson["skill"]] = lesson
        (OUT / "lessons" / f"{lesson['skill']}.json").write_text(json.dumps(lesson, indent=1))
    try:
        unvoiced = lesson_voice(OUT / "lessons")
    except ValueError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    if unvoiced:
        warnings.append(f"{len(unvoiced)} lesson lines have no recording (tools/voice/lesson_voice.py make); "
                        f"the device's voice reads them, e.g. {unvoiced[0]!r}")
    for s in skills:
        if s.get("conceptLesson", True) is not False and s["id"] not in lessons:
            msg = f"{s['id']}: no concept lesson in content/lessons/"
            if not s.get("placeholder"):
                print(f"error: {msg}", file=sys.stderr)
                return 1
            warnings.append(msg)

    cov_errors, cov_warnings, featuring = coverage(skills, analyses)
    warnings += cov_warnings
    if cov_errors:
        print("Coverage errors:\n  " + "\n  ".join(cov_errors), file=sys.stderr)
        return 1
    # `pieces` in the built map: each skill's practice pieces (its bubble's songs); `featuring`: every
    # piece the analysis says features it, which the engine also uses for review
    skillmap = {"contentVersion": version, "placeholder": any(m.get("placeholder") for m in maps),
                "maps": [{k: m[k] for k in ("map", "level", "file") if k in m} for m in maps],
                "skills": [{**s, "pieces": s.get("pieces", []), "featuring": featuring[s["id"]], "lesson": s["id"] in lessons}
                           for s in skills]}
    (OUT / "skillmap.json").write_text(json.dumps(skillmap, indent=1))
    (SONGS / "index.json").write_text(json.dumps({"pieces": index}, indent=1))
    if named := never_named([OUT, SONGS]):
        print("error: the built content names a reference curriculum:\n  " + "\n  ".join(named), file=sys.stderr)
        return 1
    if warnings:
        print("Warnings:\n  " + "\n  ".join(warnings))
    print(f"wrote {OUT.relative_to(ROOT)}: {len(skills)} skills, {len(lessons)} lessons, content version {version}; "
          f"{SONGS.relative_to(ROOT)}: {len(index)} songs")
    return 0


if __name__ == "__main__":
    sys.exit(main())
