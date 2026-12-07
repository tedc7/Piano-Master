"""Students, their settings and favorites (M4), and the lesson engine's view of each student:
skill states, today's session, practice days and the progress report (M5), and the rewards: the
star collection and medals (M10, awards.py). Arch §3, §5, §8.

Student functions need no login (§11.1): choosing a student is enough. Adding, editing,
archiving and deleting students, and the settings a parent sets, need a parent session.
"""
from __future__ import annotations

import json
import uuid
from datetime import date, datetime, timedelta, timezone
from typing import Any, Literal

from fastapi import APIRouter, Depends, Header, HTTPException, Path, Query
from pydantic import BaseModel, Field

from . import content as content_mod
from . import awards, db, diagnostics, engine, library, song_progress
from .parent import is_parent, require_parent

router = APIRouter()

UUID = r"^[0-9a-fA-F-]{8,64}$"
SLUG = r"^[A-Za-z0-9_.-]{1,100}$"
PRESET = r"^(50|75|90|100)$"

# Student.settings (arch §5); the parent sets the first four, the Play screen remembers the rest: vocals
# and the tempo preset per song, and the metronome for every song (v0.29; None until the child first
# turns it on or off: then each song starts with it on unless the song has singing), and the chord
# symbols on the staff for every song (v0.35; None until first turned on or off: off). The lesson
# screen remembers whether it reads each card aloud by itself (autoRead, v0.34), for every lesson.
DEFAULTS: dict[str, Any] = {"autoRewind": True, "rewindBars": 2, "backingVolume": 2.0, "otherHand": True, "vocalsOff": [],
                            "metronome": None, "chords": None, "presets": {}, "autoRead": True}


def today() -> date:
    """The local calendar day on the server (TZ), which is what every "day" means (8.6)."""
    return datetime.now().astimezone().date()


def local_day(ts: datetime) -> date:
    return ts.astimezone().date()


WRITE_DAYS = 90                # how long a client write's id is remembered (a resend is days late at most)


def day_of(at: datetime | None) -> date:
    """The day something from a device's outbox happened (v0.62): when the device says it did, as
    with an attempt's startedAt, since it may arrive after a Wi-Fi drop. Never a day to come."""
    t = today()
    return t if at is None else min(local_day(at), t)


def written(con, write_id: str | None, student_id: str) -> dict | None:
    """What a client write was answered the first time, if this is a resend of it."""
    if not write_id:
        return None
    r = con.execute("SELECT response FROM client_writes WHERE id = ? AND student_id = ?", (write_id, student_id)).fetchone()
    return json.loads(r["response"]) if r else None


def remember(con, write_id: str | None, student_id: str, kind: str, response: dict) -> None:
    if not write_id:
        return
    now = datetime.now(timezone.utc)
    con.execute("INSERT OR REPLACE INTO client_writes (id, student_id, kind, received_at, response) VALUES (?, ?, ?, ?, ?)",
                (write_id, student_id, kind, now.isoformat(), json.dumps(response)))
    con.execute("DELETE FROM client_writes WHERE received_at < ?", ((now - timedelta(days=WRITE_DAYS)).isoformat(),))


def settings_of(raw: str | None) -> dict[str, Any]:
    s = {**DEFAULTS, **json.loads(raw or "{}")}
    s.pop("click", None)          # the metronome per song, before v0.29
    s["vocalsOff"], s["presets"] = list(s["vocalsOff"]), dict(s["presets"])
    return s


def student_out(r) -> dict[str, Any]:
    return {"id": r["id"], "name": r["name"], "avatar": r["avatar"], "status": r["status"], "startDate": r["start_date"],
            "settings": settings_of(r["settings"]), "targetMinutes": r["target_minutes"]}


def get_student(con, student_id: str):
    r = con.execute("SELECT * FROM students WHERE id = ?", (student_id,)).fetchone()
    if not r:
        raise HTTPException(404, "no such student")
    return r


def need_content() -> content_mod.Content:
    c = content_mod.load()
    if c is None:
        raise HTTPException(503, "no content deployed to the API")
    return c


def caps_for(con, device_id: str | None) -> dict[str, bool]:
    if not device_id:
        return {}
    r = con.execute("SELECT profile FROM devices WHERE id = ?", (device_id,)).fetchone()
    return engine.device_caps(json.loads(r["profile"]) if r else None)


# ------------------------------------------------------------------------------ models

class StudentIn(BaseModel):
    name: str = Field(min_length=1, max_length=40)
    avatar: str = Field(min_length=1, max_length=16)


class StudentSettingsIn(BaseModel):
    autoRewind: bool | None = None
    rewindBars: int | None = Field(None, ge=1, le=8)
    backingVolume: float | None = Field(None, ge=0, le=3)
    otherHand: bool | None = None       # one-hand practice: the app plays the other hand
    autoRead: bool | None = None        # the lesson screen reads each card aloud by itself
    resetSongChoices: bool = False


class StudentPatch(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=40)
    avatar: str | None = Field(None, min_length=1, max_length=16)
    status: Literal["active", "archived"] | None = None
    sort: int | None = None
    settings: StudentSettingsIn | None = None


class SongPrefIn(BaseModel):
    """What the Play screen remembers (arch §3): vocals and tempo preset for the song, and the
    metronome (`click`) for every song (v0.29), and the chord symbols (`chords`) for every song
    (v0.35); and what the lesson screen remembers, reading aloud
    (`autoRead`) for every lesson (v0.34). The song's choices need its `pieceId`."""
    pieceId: str | None = Field(None, pattern=SLUG)
    vocalsOff: bool | None = None
    click: bool | None = None
    chords: bool | None = None
    preset: str | None = Field(None, pattern=PRESET)
    autoRead: bool | None = None


class CheckIn(BaseModel):
    """A concept lesson's Check cards (7.8): 1 point right first time, 0.5 the second time."""
    questions: int = Field(ge=0, le=200)
    points: float = Field(ge=0, le=200)


class LessonDoneIn(BaseModel):
    """`id` and `at` come from the device's outbox (v0.62): the id makes a resend harmless, and
    `at` is when the lesson was finished, which may be before a Wi-Fi drop ended."""
    id: str | None = Field(None, pattern=UUID)
    at: datetime | None = None
    itemId: str | None = Field(None, max_length=40)
    seconds: float = Field(0, ge=0, le=3600)
    deviceId: str | None = Field(None, pattern=UUID)
    check: CheckIn | None = None


class SkipIn(BaseModel):
    itemId: str = Field(max_length=40)
    at: datetime | None = None          # when it was skipped (the outbox, v0.62)


# ------------------------------------------------------------------------------ students (M4)

@router.get("/api/students")
def list_students(all: bool = False, x_parent_token: str | None = Header(default=None)):
    if all and not is_parent(x_parent_token):
        raise HTTPException(401, "parent login needed")
    con = db.connect()
    try:
        sql = "SELECT * FROM students" + ("" if all else " WHERE status = 'active'") + " ORDER BY sort, created_at"
        return {"students": [student_out(r) for r in con.execute(sql)]}
    finally:
        con.close()


@router.post("/api/students", status_code=201, dependencies=[Depends(require_parent)])
def add_student(body: StudentIn):
    con = db.connect()
    try:
        sid = str(uuid.uuid4())
        n = con.execute("SELECT COALESCE(MAX(sort), 0) + 1 FROM students").fetchone()[0]
        con.execute("INSERT INTO students (id, name, avatar, start_date, sort, created_at, target_minutes) VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (sid, body.name.strip(), body.avatar, today().isoformat(), n, datetime.now().astimezone().isoformat(),
                     engine.TARGET_START))
        return student_out(get_student(con, sid))
    finally:
        con.close()


@router.patch("/api/students/{student_id}", dependencies=[Depends(require_parent)])
def edit_student(student_id: str, body: StudentPatch):
    con = db.connect()
    try:
        with db.transaction(con):
            r = get_student(con, student_id)
            s = settings_of(r["settings"])
            if body.settings:
                for k in ("autoRewind", "rewindBars", "backingVolume", "otherHand", "autoRead"):
                    v = getattr(body.settings, k)
                    if v is not None:
                        s[k] = v
                if body.settings.resetSongChoices:
                    s["vocalsOff"], s["metronome"], s["chords"], s["presets"] = [], None, None, {}
            con.execute("UPDATE students SET name = ?, avatar = ?, status = ?, sort = ?, settings = ? WHERE id = ?",
                        ((body.name or r["name"]).strip(), body.avatar or r["avatar"], body.status or r["status"],
                         r["sort"] if body.sort is None else body.sort, json.dumps(s), student_id))
        return student_out(get_student(con, student_id))
    finally:
        con.close()


@router.delete("/api/students/{student_id}", dependencies=[Depends(require_parent)])
def delete_student(student_id: str):
    """Deletes the student and everything recorded for them (arch §3: students can be deleted)."""
    con = db.connect()
    try:
        with db.transaction(con):
            get_student(con, student_id)
            con.execute("DELETE FROM attempts WHERE student_id = ?", (student_id,))
            con.execute("UPDATE client_logs SET student_id = NULL WHERE student_id = ?", (student_id,))
            con.execute("DELETE FROM students WHERE id = ?", (student_id,))   # the rest cascades
        return {"deleted": student_id}
    finally:
        con.close()


@router.patch("/api/students/{student_id}/prefs")
def song_pref(student_id: str, body: SongPrefIn):
    con = db.connect()
    try:
        with db.transaction(con):
            s = settings_of(get_student(con, student_id)["settings"])
            p = body.pieceId
            if p is None and (body.vocalsOff is not None or body.preset is not None):
                raise HTTPException(422, "vocals and tempo are remembered per song: send its pieceId")
            if body.autoRead is not None:
                s["autoRead"] = body.autoRead
            if body.vocalsOff is not None:
                s["vocalsOff"] = [x for x in s["vocalsOff"] if x != p] + ([p] if body.vocalsOff else [])
            if body.click is not None:
                s["metronome"] = body.click
            if body.chords is not None:
                s["chords"] = body.chords
            if body.preset is not None:
                s["presets"][p] = body.preset
            con.execute("UPDATE students SET settings = ? WHERE id = ?", (json.dumps(s), student_id))
        return {"settings": s}
    finally:
        con.close()


@router.put("/api/students/{student_id}/favorites/{piece_id}")
def add_favorite(student_id: str, piece_id: str = Path(pattern=SLUG)):
    con = db.connect()
    try:
        get_student(con, student_id)
        con.execute("INSERT OR IGNORE INTO favorites (student_id, piece_id, added_at) VALUES (?, ?, ?)",
                    (student_id, piece_id, datetime.now().astimezone().isoformat()))
        return {"favorites": favorites(con, student_id)}
    finally:
        con.close()


@router.delete("/api/students/{student_id}/favorites/{piece_id}")
def remove_favorite(student_id: str, piece_id: str = Path(pattern=SLUG)):
    con = db.connect()
    try:
        get_student(con, student_id)
        con.execute("DELETE FROM favorites WHERE student_id = ? AND piece_id = ?", (student_id, piece_id))
        return {"favorites": favorites(con, student_id)}
    finally:
        con.close()


def favorites(con, student_id: str) -> list[str]:
    return [r[0] for r in con.execute("SELECT piece_id FROM favorites WHERE student_id = ? ORDER BY added_at", (student_id,))]


# ------------------------------------------------------------------------------ lesson engine (M5)

@router.get("/api/students/{student_id}/state")
def student_state(student_id: str, device_id: str | None = Query(None, pattern=UUID)):
    """Everything the student's screens need: skill states, today's session (built on the first
    request of the day), today's practice time and streak, and favorites."""
    c = need_content()
    con = db.connect()
    try:
        c = library.content_for(con, student_id, c)       # only the songs this child is allowed (§10.1)
        with db.transaction(con):
            r = get_student(con, student_id)
            t = today()
            caps = caps_for(con, device_id)
            session = engine.get_session(con, c, student_id, t, caps)
            states = engine.load_states(con, c, student_id)
            engine.refresh(c, states, caps)
            awards.check(con, c, student_id, t, states)     # medals earned before M10, or since a map change
            return {"student": student_out(r), "contentVersion": c.version,
                    "skills": engine.skills_out(c, states, t, session), "session": session,
                    "day": engine.day_out(con, student_id, t, session), "favorites": favorites(con, student_id),
                    "rewards": awards.summary(con, student_id, t),
                    "songs": song_progress.summaries(con, student_id),       # each song's stage (§8.12)
                    "levelDays": engine.level_days(con, c, student_id, states)}  # finished levels (v0.60)
    finally:
        con.close()


@router.post("/api/students/{student_id}/lessons/{skill_id}/done")
def lesson_done(student_id: str, skill_id: str, body: LessonDoneIn):
    c = need_content()
    con = db.connect()
    try:
        c = library.content_for(con, student_id, c)
        with db.transaction(con):
            get_student(con, student_id)
            again = written(con, body.id, student_id)
            if again is not None:
                return again                  # an outbox resend: already counted
            try:
                out = engine.lesson_done(con, c, student_id, skill_id, day_of(body.at), body.itemId, body.seconds,
                                         caps_for(con, body.deviceId),
                                         (body.check.questions, body.check.points) if body.check else None)
            except KeyError:
                raise HTTPException(404, "no such skill")
            out["awards"] = awards.check(con, c, student_id, today())    # a theory skill passes here
            remember(con, body.id, student_id, "lesson", out)
            return out
    finally:
        con.close()


@router.post("/api/students/{student_id}/session/skip")
def skip(student_id: str, body: SkipIn):
    con = db.connect()
    try:
        with db.transaction(con):
            get_student(con, student_id)
            s = engine.skip_item(con, student_id, body.itemId, day_of(body.at))
            if s is None:
                raise HTTPException(404, "no session that day")
            return {"session": s}
    finally:
        con.close()


@router.get("/api/students/{student_id}/drills/{drill_id}")
def get_drill(student_id: str, drill_id: str = Path(pattern=SLUG)):
    """A generated drill (8.9), as a piece the Play screen plays like any other."""
    con = db.connect()
    try:
        r = con.execute("SELECT piece FROM drills WHERE id = ? AND student_id = ?", (drill_id, student_id)).fetchone()
        if not r:
            raise HTTPException(404, "no such drill")
        return json.loads(r["piece"])
    finally:
        con.close()


@router.get("/api/students/{student_id}/awards")
def get_awards(student_id: str):
    """The trophy case (M10): the star collection, the milestone medals with the next step of
    each, and every level and unit with its medals."""
    c = need_content()
    con = db.connect()
    try:
        get_student(con, student_id)
        t = today()
        with db.transaction(con):
            awards.check(con, c, student_id, t)
        return awards.report(con, c, student_id, t)
    finally:
        con.close()


@router.post("/api/students/{student_id}/awards/seen")
def awards_seen(student_id: str):
    """The student has looked at their new medals (My Progress)."""
    con = db.connect()
    try:
        with db.transaction(con):
            get_student(con, student_id)
            awards.mark_seen(con, student_id)
        return {"unseen": 0}
    finally:
        con.close()


@router.get("/api/students/{student_id}/progress")
def progress(student_id: str):
    """The progress report (8.11), for My Progress and the parent's reports: skills, star trends,
    practice days, strengths by track, working-on areas, error patterns (8.8; found again for the
    report), and the content runway."""
    c = need_content()
    con = db.connect()
    try:
        r = get_student(con, student_id)
        t = today()
        with db.transaction(con):
            found = diagnostics.run(con, c, student_id, t)
        states = engine.load_states(con, c, student_id)
        engine.refresh(c, states)
        since = t - timedelta(days=27)
        rows = engine.practice_days(con, student_id, since, t)
        days = []
        for i in range(28):
            d = (since + timedelta(days=i)).isoformat()
            x = rows.get(d)
            g, f = (x["guided_sec"], x["free_sec"]) if x else (0, 0)
            days.append({"date": d, "guidedSec": g, "freeSec": f, "practiced": engine.practiced(g, f),
                         "sessionCompleted": bool(x and x["session_completed"])})
        attempts = con.execute(
            "SELECT started_at, piece_id, mode, completed, tempo_preset, accuracy_stars, timing_stars, context FROM attempts "
            "WHERE student_id = ? AND started_at >= ? ORDER BY started_at DESC",
            (student_id, (datetime.now().astimezone() - timedelta(days=28)).isoformat())).fetchall()
        songs = song_progress.load(con, student_id)        # each song's record (§8.12)
        weeks = []
        for w in range(4):
            lo, hi = t - timedelta(days=7 * (w + 1) - 1), t - timedelta(days=7 * w)
            xs = [a for a in attempts if a["completed"] and a["mode"] == "play" and
                  lo <= local_day(datetime.fromisoformat(a["started_at"])) <= hi]
            acc = [a["accuracy_stars"] for a in xs]
            tim = [a["timing_stars"] for a in xs if a["timing_stars"] is not None]
            weeks.insert(0, {"from": lo.isoformat(), "plays": len(xs), "accuracyStars": sum(acc) / len(acc) if acc else None,
                             "timingStars": sum(tim) / len(tim) if tim else None,
                             "songsLearned": sum(1 for x in songs.values() if x["learned_date"] and lo.isoformat() <= x["learned_date"] <= hi.isoformat())})
        week_ago = t - timedelta(days=6)
        stars = awards.collection(con, student_id, t)
        tracks: dict[str, list[float]] = {}
        for s in c.order:
            m = states[s.id].best_mastery
            if m is not None:
                tracks.setdefault(s.track, []).append(m)
        by_track = sorted(({"track": k, "mastery": sum(v) / len(v), "skills": len(v)} for k, v in tracks.items()),
                          key=lambda x: -x["mastery"])
        name = {s.id: s.name for s in c.order}
        stuck_skills = [name[k] for k, st in states.items() if st.stuck]
        lag = [s.name for s in engine.behind(c, states, t)]           # catching up (v0.56, 8.1)
        working = [name[k] for k, st in states.items() if st.status == "current"]
        great = [name[k] for k, st in sorted(states.items(), key=lambda kv: -(kv[1].best_mastery or 0))
                 if st.status == "mastered" or (st.passed and (st.best_mastery or 0) >= engine.MASTERY_LEVEL)][:3]
        mastered_week = [name[k] for k, st in states.items() if st.mastered_date and engine.day(st.mastered_date) >= week_ago]
        counts = {k: sum(1 for st in states.values() if st.status == k) for k in ("locked", "current", "passed", "mastered")}
        return {
            "student": student_out(r), "skills": engine.skills_out(c, states, t), "counts": counts,
            "days": days, "streak": engine.streak(con, student_id, t),
            "stars": stars["total"], "starsThisWeek": stars["week"],
            "weeks": weeks, "tracks": by_track, "greatAt": great, "workingOn": working, "stuck": stuck_skills,
            "behind": lag, "catchingUp": len(lag) >= engine.CATCH_UP_AT,
            "masteredThisWeek": mastered_week, "targetMinutes": r["target_minutes"],
            "guidedMinutes28": round(sum(d["guidedSec"] for d in days) / 60, 1),
            "freeMinutes28": round(sum(d["freeSec"] for d in days) / 60, 1),
            "runway": engine.runway(con, c, student_id, states, t),
            # Songs I can play: every song learned (3 stars or more as written, at full speed), newest first
            "songsLearned": [{"pieceId": pid, "title": c.pieces[pid].title if pid in c.pieces else "(removed song)",
                              "stage": x["stage"], "learned": x["learned_date"], "stars": x["best_stars"]}
                             for pid, x in sorted(songs.items(), key=lambda kv: kv[1]["learned_date"] or "", reverse=True)
                             if x["learned_date"]],
            "patterns": [p for p in found if p["status"] != "resolved" or (p["resolvedDate"] or "") >= (t - timedelta(days=28)).isoformat()],
            "recent": [{"startedAt": a["started_at"], "pieceId": a["piece_id"], "mode": a["mode"], "completed": bool(a["completed"]),
                        "tempoPreset": a["tempo_preset"], "accuracyStars": a["accuracy_stars"], "timingStars": a["timing_stars"],
                        "context": a["context"]} for a in attempts[:12]],
        }
    finally:
        con.close()


def after_attempt(con, student_id: str, a, content: content_mod.Content | None) -> dict[str, Any] | None:
    """Called by POST /api/attempts inside its transaction, for a student's attempt."""
    # the song's own record first (§8.12): the lesson engine and the awards read it
    piece = content.pieces.get(a.pieceId) if content else None
    nota = content.notation(a.pieceId) if piece else None
    song = song_progress.update(con, student_id, {
        "piece_id": a.pieceId, "mode": a.mode, "completed": a.completed, "started_at": a.startedAt.isoformat(),
        "duration_sec": a.durationSec, "tempo_preset": a.conditions.tempoPreset, "content_version": a.contentVersion,
        "conditions": a.conditions.model_dump(), "accuracy_stars": a.evaluation.accuracyStars,
        "timing_stars": a.evaluation.timingStars, "per_phrase_errors": a.perPhraseErrors, "section": a.section,
        "tricky": a.tricky}, piece.hands if piece else None, (nota or {}).get("phrases"), (nota or {}).get("length"))
    if content is None:
        return None
    e = a.evaluation
    info = engine.AttemptInfo(
        piece_id=a.pieceId, day=local_day(a.startedAt), context=a.context, mode=a.mode, completed=a.completed,
        accuracy=e.accuracy, accuracy_stars=e.accuracyStars, timing_stars=e.timingStars, duration_sec=a.durationSec or 0,
        preset=a.conditions.tempoPreset, skill_id=a.skillId, item_id=a.itemId,
        tricky_phrase=(a.tricky or {}).get("phrase"), factor=e.factor,
        hand_step=a.conditions.hands != "both" and a.conditions.handsWritten == a.conditions.hands,
        scorer_stars={r["id"]: float(r["stars"]) for r in (e.model_extra or {}).get("scorers") or []
                      if isinstance(r, dict) and r.get("id") not in (None, "notes", "timing") and r.get("stars") is not None},
        note_errors=[{"kind": x.get("kind"), "bar": x.get("bar")} for x in a.noteErrors])
    # the attempt counts on whatever song was played; the items that replace a skill passed
    # mid-session come only from the songs this child may play (§10.1)
    fx = engine.record_attempt(con, content, student_id, info, caps_for(con, a.deviceId),
                               plan=library.content_for(con, student_id, content))
    fx.update(awards.after_attempt(con, content, student_id, a.id, a.pieceId, today(), song))
    if song and song["stage"] != song["stageBefore"]:
        fx["song"] = {"stage": song["stage"], "was": song["stageBefore"]}
    return fx
