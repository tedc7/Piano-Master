"""The lesson engine (arch §8): skill states and unlocking, mastery, spaced review and polish,
stuck handling, today's session queue, and the adaptive session length.

Everything takes `today` (the local calendar day) so the practice simulator can run months of
days in seconds. The numbers are the first version from the architecture, tuned with the
simulator and with the children (§7.10, §11.4). Diagnostics (diagnostics.py) runs when each
day's session is built, and its remedies lead the Practice slot (8.8).
"""
from __future__ import annotations

import json
import math
import secrets
import sqlite3
from dataclasses import asdict, dataclass, field, fields
from datetime import date, timedelta
from typing import Any

from . import diagnostics, song_progress
from .content import Content, Piece, Skill

# 8.1, 8.2
PASS_STARS = 3.0
MASTERY_STEP = 0.3
FREE_STEP = 0.15
MASTERY_LEVEL = 0.86                  # 4 stars
MASTERY_DAYS = 2
TRY_ANOTHER_WAY = 3                   # completed attempts at an item without passing
STUCK_ATTEMPTS = 6
# 8.3
REVIEW_DAYS = [1, 3, 7, 14, 30, 60, 120]
GOOD_REVIEW = 4.0
WEAK_REVIEW = 3.0
POLISH_PASSED_DAYS = 3
POLISH_MASTERED_DAYS = 10
MAX_POLISH = 2
CATCH_UP_DAYS = 7                     # passed this many days ago and not yet mastered: behind (v0.56)
CATCH_UP_AT = 3                       # this many skills behind: no new skill starts until they catch up
CATCH_UP_TRICKLE = 4                  # ...except one, every 4th catching-up session in a row: a few skills
                                      # that won't master slow the map down, never stop it
# 8.5, 8.6
SLOTS = {"review": 0.25, "new": 0.40, "practice": 0.20, "reward": 0.15}
STUCK_PRACTICE = 0.30
TARGET_START, TARGET_MIN, TARGET_MAX, TARGET_STEP = 15.0, 10.0, 45.0, 2.5
# the session's length (v0.61): each level's range (Level 0 10-20 minutes, Level 1 15-25, Level 2
# 20-30, each level after 5 more, to 35-45), and the student's own pattern within it
BAND_FIRST, BAND_WIDTH, BAND_PER_LEVEL = 10.0, 10.0, 5.0
JUDGE_DAYS = 3                        # practice days in a week before it says anything about the length
FINISHED_SHARE = 0.8                  # ...most sessions finished, for a longer one
STOPPED_SHARE = 0.4                   # ...this share stopped before the end, for a shorter one
TIRED_SHARE = 0.5                     # ...or this share ending on two tries under the pass standard
MORE_PLAY_SEC = 180                   # played on 3 minutes or more after finishing: wanted more
FULL_SHARE = 0.9                      # Today's Practice that took 90% of the length: the plan was full
WELCOME_BACK_DAYS = 4                 # after this many days off, the first session back is shorter...
WELCOME_BACK = 2 / 3                  # ...by a third; the length itself isn't changed
LONG_BREAK_DAYS = 14                  # a break this long steps the length down once
# a quick learner's extra skill (v0.61): when a skill passes easily and the session would end well short
EASY_PASS_STARS = 4.0
EXTRA_SPARE_SEC = 5 * 60
FREE_DAY_SEC = 5 * 60                 # Free Play makes a practice day from 5 minutes (8.7)
# item time estimates, seconds
LESSON_SEC = 180
PICK_SEC = 150
SECTION_SEC = 90
ITEM_OVERHEAD_SEC = 45
# 8.10
RUNWAY_SKILLS, RUNWAY_DAYS = 15, 21
SLOWER = {"100": "90", "90": "75", "75": "50", "50": "50"}
PRESETS = ("50", "75", "90", "100")
# 7.6: score -> stars
# the session's note when every skill left to learn waits for a song the parent hasn't approved (v0.51)
WAITING_NOTE = "Waiting for songs: the parent approves them in the Review list"

STAR_TABLE = [(0.96, 5.0), (0.91, 4.5), (0.86, 4.0), (0.80, 3.5), (0.74, 3.0), (0.67, 2.5), (0.60, 2.0), (0.50, 1.5), (0.40, 1.0)]


def stars(score: float) -> float:
    return next((s for lo, s in STAR_TABLE if score >= lo - 1e-9), 0.5)


def iso(d: date | None) -> str | None:
    return d.isoformat() if d else None


def day(s: str | None) -> date | None:
    return date.fromisoformat(s) if s else None


# ------------------------------------------------------------------------------ skill states

@dataclass
class SkillState:
    skill_id: str
    status: str = "locked"
    concept_done: bool = False
    capability_hold: bool = False
    mastery: float | None = None
    best_mastery: float | None = None
    best_accuracy_stars: float | None = None
    best_timing_stars: float | None = None
    attempts_without_pass: int = 0
    first_try_day: str | None = None
    stuck: bool = False
    stuck_since: str | None = None
    high_days: list[str] = field(default_factory=list)
    high_timing: bool = False
    passed_date: str | None = None
    mastered_date: str | None = None
    last_practiced: str | None = None
    last_piece_id: str | None = None
    last_preset: str | None = None
    last_tricky_phrase: int | None = None
    review_step: int | None = None
    next_review_date: str | None = None
    last_review_date: str | None = None
    weak_reviews: int = 0
    refresher: bool = False
    # a Review item played again the same day is one review, judged on the day's best play (8.3)
    review_day: str | None = None
    review_best: float | None = None
    review_base: dict | None = None       # the ladder as it stood before that day's review
    best_scorer_stars: dict = field(default_factory=dict)   # the best stars from each later scorer (v0.50, §7.7)
    # no song in the library practises it yet (v0.51, 8.1): worked out from the content each time,
    # never stored
    waiting: bool = field(default=False, metadata={"transient": True})
    # ...and its own prerequisites count as passed, so it stands aside for the skills after it
    waiting_open: bool = field(default=False, metadata={"transient": True})

    @property
    def passed(self) -> bool:
        return self.status in ("passed", "mastered")

    @property
    def counts_passed(self) -> bool:
        """For unlocking: passed, mastered and capability-held skills count as passed (8.1), and so
        does a skill waiting for a song once its own prerequisites are passed (v0.51): a song the
        parent hasn't approved yet, or deleted, never holds up the skills after it, and never lets a
        child skip ahead of the skills before it."""
        return self.passed or self.capability_hold or self.waiting_open


BOOL = {"concept_done", "capability_hold", "stuck", "high_timing", "refresher"}
JSON = {"high_days": "[]", "review_base": "null", "best_scorer_stars": "{}"}
COLUMNS = [f.name for f in fields(SkillState) if not f.metadata.get("transient")]


def load_states(con: sqlite3.Connection, content: Content, student_id: str) -> dict[str, SkillState]:
    rows = {r["skill_id"]: r for r in con.execute("SELECT * FROM skill_states WHERE student_id = ?", (student_id,))}
    out = {}
    for s in content.order:
        r = rows.get(s.id)
        if r is None:
            out[s.id] = SkillState(s.id, waiting=s.id in content.waiting)
            continue
        kw = {c: r[c] for c in COLUMNS}
        for c in BOOL:
            kw[c] = bool(kw[c])
        for c, empty in JSON.items():
            kw[c] = json.loads(kw[c] or empty)
        out[s.id] = SkillState(**kw, waiting=s.id in content.waiting)
    return out


def save_states(con: sqlite3.Connection, student_id: str, states: dict[str, SkillState]) -> None:
    cols = ", ".join(COLUMNS)
    marks = ", ".join("?" for _ in COLUMNS)
    rows = []
    for st in states.values():
        v = asdict(st)
        for c in JSON:
            v[c] = json.dumps(v[c])
        rows.append((student_id, *[int(v[c]) if c in BOOL else v[c] for c in COLUMNS]))
    con.executemany(f"INSERT OR REPLACE INTO skill_states (student_id, {cols}) VALUES (?, {marks})", rows)


def device_caps(profile: dict | None) -> dict[str, bool]:
    """What this setup is known to lack. Unknown capabilities are not held against a skill."""
    p = profile or {}
    caps = {}
    if p.get("hasPedal") is not None:
        caps["pedal"] = bool(p["hasPedal"])
    if p.get("velocitySensitive") is not None:
        caps["velocity"] = bool(p["velocitySensitive"])
    if p.get("keyboardSize"):
        caps["88 keys"] = int(p["keyboardSize"]) >= 88
    return caps


def refresh(content: Content, states: dict[str, SkillState], caps: dict[str, bool] | None = None) -> None:
    """Unlocking (8.1): a skill opens when its prerequisites count as passed, and is Current once
    its concept lesson is done. A skill needing a capability this setup lacks is on hold."""
    caps = caps or {}
    for s in content.order:
        states[s.id].waiting = s.id in content.waiting
    changed = True
    while changed:                     # a waiting skill stands aside once the skills before it count
        changed = False
        for s in content.order:
            st = states[s.id]
            open_ = st.waiting and prerequisites_met(s, states)
            if open_ != st.waiting_open:
                st.waiting_open, changed = open_, True
    for s in content.order:
        st = states[s.id]
        st.capability_hold = any(caps.get(c) is False for c in s.capabilities) and not st.passed
        if st.status == "locked" and prerequisites_met(s, states) and (st.concept_done or not s.has_lesson):
            st.status = "current"


def prerequisites_met(s: Skill, states: dict[str, SkillState]) -> bool:
    return all(states[p].counts_passed for p in s.prerequisites if p in states)


def lesson_open(s: Skill, states: dict[str, SkillState]) -> bool:
    """The lightbulb opens when the prerequisites are passed (§3 "Teaching concepts")."""
    return prerequisites_met(s, states)


def behind(content: Content, states: dict[str, SkillState], today: date) -> list[Skill]:
    """Skills the student is behind on (v0.56, 8.1 "Catching up"): passed CATCH_UP_DAYS or more
    days ago and still not mastered, with a song the child may play to polish them."""
    out = []
    for s in content.order:
        st = states[s.id]
        if st.status != "passed" or st.waiting:
            continue
        since = day(st.passed_date)
        if since is not None and (today - since).days < CATCH_UP_DAYS:
            continue
        if any(guided_ready(p, states) for p in content.pieces_of(s.id)):
            out.append(s)
    return out


def started(s: Skill, st: SkillState) -> bool:
    """A Current skill the student has begun: its concept lesson done, or one of its songs played.
    While catching up it keeps its place in the New slot; a skill not begun yet waits."""
    return st.status == "current" and (st.concept_done or st.last_practiced is not None)


def guided_ready(p: Piece, states: dict[str, SkillState], learning: str | None = None) -> bool:
    """Guided sessions may use pieces that need one Current skill beyond the passed ones (8.1).
    `learning` is a skill whose concept lesson comes just before, in the same session."""
    if p.beyond:
        return False
    beyond = [r for r in p.required if r in states and not states[r].counts_passed]
    return len(beyond) == 0 or (len(beyond) == 1 and (states[beyond[0]].status == "current" or beyond[0] == learning))


def library_ready(p: Piece, states: dict[str, SkillState]) -> bool:
    """Free Play, the song library and the Reward slot (6.8): since v0.47 what Guided sessions may
    ask for, so a song a session plays is open in the library too."""
    return guided_ready(p, states)


# ------------------------------------------------------------------------------ attempts

@dataclass
class AttemptInfo:
    """The parts of an attempt the engine uses (arch §5 Attempt)."""
    piece_id: str
    day: date
    context: str = "free"                 # guided or free
    mode: str = "play"                    # play or loop
    completed: bool = True
    accuracy: float = 0.0                 # after the practice-aid factor, 0..1
    accuracy_stars: float = 0.0
    timing_stars: float | None = None
    duration_sec: float = 0.0
    preset: str = "100"
    skill_id: str | None = None           # the skill the session item was for
    item_id: str | None = None
    tricky_phrase: int | None = None
    factor: float = 1.0                   # the practice-aid factor (7.5)
    hand_step: bool = False               # one hand of a song for both, as its session item asked (v0.40)
    scorer_stars: dict[str, float] = field(default_factory=dict)   # the later scorers' stars (v0.50, §7.7)
    note_errors: list[dict] = field(default_factory=list)   # {kind: missed or wrong, bar}


def passes(skill: Skill, a: AttemptInfo) -> bool:
    """A completed attempt of the whole item with 3+ accuracy stars; rhythm skills also need 3+
    timing stars in the same attempt (8.1). A skill can name other scorers its pass needs
    (`passNeeds`, v0.50, §7.7): each needs 3+ stars in the same attempt, when the play ran it. A
    scorer this setup can't run (the microphone, keys without touch) is not held against the pass:
    missing hardware never blocks progress (2.4)."""
    if not a.completed or a.mode != "play" or a.accuracy_stars < PASS_STARS:
        return False
    if (skill.track == "rhythm" or "timing" in skill.pass_needs) and (a.timing_stars or 0) < PASS_STARS:
        return False
    return all(a.scorer_stars[n] >= PASS_STARS for n in skill.pass_needs if n != "timing" and n in a.scorer_stars)


def record_attempt(con: sqlite3.Connection, content: Content, student_id: str, a: AttemptInfo,
                   caps: dict[str, bool] | None = None, plan: Content | None = None) -> dict[str, Any]:
    """Update practice time, skill states and today's session after one attempt. Returns what
    changed, for the client: skills passed or mastered, and the session item's new state.
    `plan` is the content the child may be offered (their song rules, §10.1): the items that
    replace a skill passed mid-session come from it. The attempt itself counts on any song."""
    add_practice(con, student_id, a.day, a.duration_sec, a.context == "guided")
    note_ending(con, student_id, a)
    effects: dict[str, Any] = {"passed": [], "mastered": [], "reviewed": [], "item": None}
    piece = content.pieces.get(a.piece_id)
    states = load_states(con, content, student_id)
    item = find_item(con, student_id, a.item_id, a.day) if a.item_id else None

    if a.completed and piece:
        assigned = a.skill_id if a.skill_id in content.skills else None
        hit = [assigned] if assigned else []
        hit += [f for f in piece.featured if f in content.skills and f not in hit]
        for sid in hit:
            st, skill = states[sid], content.skills[sid]
            if st.status == "locked":
                continue                      # not reachable yet (a map change); nothing to learn from it
            explicit = item is not None and item.get("reason") == "Review" and item.get("skillId") == sid
            if explicit and a.mode == "play" and st.review_day == iso(a.day) and st.review_base:
                restore_review(st)            # played again today: the day's review is judged again, below
            st.last_piece_id = piece.id
            st.last_preset = a.preset
            st.last_practiced = iso(a.day)
            if a.tricky_phrase is not None and a.mode == "play":
                st.last_tricky_phrase = a.tricky_phrase
            if a.mode != "play" or a.hand_step:
                continue                      # a section, or a planned one-hand step, is practice: it neither
                                              # passes nor moves mastery (v0.40: the song is passed with both hands)
            step = MASTERY_STEP if (a.context == "guided" or sid == assigned) else FREE_STEP
            st.mastery = a.accuracy if st.mastery is None else st.mastery + step * (a.accuracy - st.mastery)
            st.best_mastery = max(st.best_mastery or 0, st.mastery)
            st.best_accuracy_stars = max(st.best_accuracy_stars or 0, a.accuracy_stars)
            if a.timing_stars is not None:
                st.best_timing_stars = max(st.best_timing_stars or 0, a.timing_stars)
            for k, v in a.scorer_stars.items():
                st.best_scorer_stars[k] = max(st.best_scorer_stars.get(k, 0), v)

            if st.status == "current":
                if passes(skill, a):
                    st.status, st.passed_date = "passed", iso(a.day)
                    st.stuck, st.stuck_since, st.attempts_without_pass, st.first_try_day = False, None, 0, None
                    effects["passed"].append(sid)
                else:
                    st.attempts_without_pass += 1
                    st.first_try_day = st.first_try_day or iso(a.day)
                    if (st.attempts_without_pass >= STUCK_ATTEMPTS and st.first_try_day != iso(a.day)
                            and not st.stuck):
                        st.stuck, st.stuck_since = True, iso(a.day)

            if st.status == "passed":
                if st.mastery >= MASTERY_LEVEL:
                    if iso(a.day) not in st.high_days:
                        st.high_days.append(iso(a.day))
                    if (a.timing_stars or 0) >= PASS_STARS:
                        st.high_timing = True
                if len(st.high_days) >= MASTERY_DAYS and (st.high_timing or not skill.needs_timing):
                    st.status, st.mastered_date = "mastered", iso(a.day)
                    st.review_step, st.last_review_date = 0, iso(a.day)
                    st.next_review_date = iso(a.day + timedelta(days=REVIEW_DAYS[0]))
                    st.weak_reviews = 0
                    effects["mastered"].append(sid)
            elif st.status == "mastered" and sid not in effects["mastered"]:
                if explicit:
                    daily_review(st, a.accuracy_stars, a.day)
                    effects["reviewed"].append(sid)
                elif a.accuracy_stars >= GOOD_REVIEW and implicit_review_due(st, a.day):
                    review(st, a.accuracy_stars, a.day)      # implicit review (8.4): only ever a good one
                    effects["reviewed"].append(sid)

        if a.mode == "play":
            for sid in piece.required:
                st = states.get(sid)
                if (st is None or sid in hit or st.status != "mastered" or not implicit_review_due(st, a.day)
                        or bars_accuracy(piece, sid, a) < MASTERY_LEVEL):
                    continue
                review(st, GOOD_REVIEW, a.day)        # review credit only; its mastery is not changed (8.4)
                effects["reviewed"].append(sid)
        refresh(content, states, caps)
        save_states(con, student_id, states)
        if effects["passed"]:
            continue_new_slot(con, plan or content, student_id, a.day, states, set(effects["passed"]), keep=a.item_id,
                              stars=a.accuracy_stars)

    if item is not None:
        effects["item"] = update_item(con, content, student_id, a, item, states)
    return effects


def bars_accuracy(piece: Piece, skill_id: str, a: AttemptInfo) -> float:
    """How well the bars that use a skill went on their own (skill measures, §6.8), after the
    practice-aid factor: 1 less the missed notes and half the wrong ones, per note in those bars."""
    bars = set(piece.skill_measures.get(skill_id, []))
    expected = sum(piece.bar_notes.get(b, 0) for b in bars)
    if not expected:
        return 0.0
    missed = sum(1 for e in a.note_errors if e.get("bar") in bars and e.get("kind") == "missed")
    wrong = sum(1 for e in a.note_errors if e.get("bar") in bars and e.get("kind") == "wrong")
    return max(0.0, 1 - (missed + wrong / 2) / expected) * a.factor


REVIEW_BASE = ("status", "review_step", "next_review_date", "last_review_date", "weak_reviews", "refresher",
               "high_days", "high_timing", "mastered_date")


def daily_review(st: SkillState, stars: float, today: date) -> None:
    """A Review item's play (8.3). Playing it again the same day is the same review, judged on the
    day's best play, so replays can't climb the ladder (or knock a skill back) more than once a
    day. record_attempt has put the ladder back as it stood before the day's first play."""
    t = iso(today)
    cut = True
    if st.review_day == t and st.review_base:
        cut = (st.review_best or 0) >= WEAK_REVIEW      # a weak play today already lowered mastery
        stars = max(stars, st.review_best or 0)
    else:
        st.review_base = {k: list(getattr(st, k)) if k == "high_days" else getattr(st, k) for k in REVIEW_BASE}
    st.review_day, st.review_best = t, stars
    review(st, stars, today, cut=cut)


def restore_review(st: SkillState) -> None:
    """Back to how the ladder stood before today's review, to judge it again with another play."""
    for k, v in (st.review_base or {}).items():
        setattr(st, k, list(v) if k == "high_days" else v)


def review(st: SkillState, stars: float, today: date, cut: bool = True) -> None:
    """The review ladder (8.3). `cut`: a weak review lowers the running mastery by 10%."""
    step = st.review_step or 0
    if stars >= GOOD_REVIEW:
        step = min(step + 1, len(REVIEW_DAYS) - 1)
        st.weak_reviews = 0
    elif stars >= WEAK_REVIEW:
        st.weak_reviews = 0
    else:
        step = 0
        st.weak_reviews += 1
        if st.mastery is not None and cut:
            st.mastery *= 0.9
        if st.weak_reviews >= 2:
            # back to Passed until it meets the mastery rule again; the concept lesson is offered
            st.status, st.refresher = "passed", True
            st.high_days, st.high_timing = [], False
            st.review_step = st.next_review_date = st.mastered_date = None
            st.last_review_date = iso(today)
            return
    st.review_step = step
    st.last_review_date = iso(today)
    st.next_review_date = iso(today + timedelta(days=REVIEW_DAYS[step]))


def implicit_review_due(st: SkillState, today: date) -> bool:
    """A strong use counts as a review once at least half the current interval has passed, so a
    run of good plays on one day cannot climb the whole ladder."""
    last = day(st.last_review_date)
    if last is None:
        return True
    return (today - last).days >= math.ceil(REVIEW_DAYS[st.review_step or 0] / 2)


def lesson_done(con: sqlite3.Connection, content: Content, student_id: str, skill_id: str, today: date,
                item_id: str | None = None, seconds: float = 0, caps: dict[str, bool] | None = None,
                check: tuple[int, float] | None = None) -> dict[str, Any]:
    """A concept lesson gone through: the skill becomes Current (8.1); a refresher is cleared.
    `check` is its Check cards' result (questions, points; 7.8): it is kept, and for a theory
    skill, which has no play-along piece, 3 stars pass it and move its mastery."""
    if skill_id not in content.skills:
        raise KeyError(skill_id)
    states = load_states(con, content, student_id)
    st = states[skill_id]
    st.concept_done, st.refresher = True, False
    refresh(content, states, caps)
    result = None
    if check and check[0] > 0:
        score = max(0.0, min(1.0, check[1] / check[0]))
        result = {"questions": check[0], "points": check[1], "stars": stars(score)}
        con.execute("INSERT INTO lesson_results (student_id, skill_id, date, questions, points, stars, created) "
                    "VALUES (?, ?, ?, ?, ?, ?, datetime('now'))", (student_id, skill_id, iso(today), check[0], check[1], result["stars"]))
        if content.skills[skill_id].track == "theory" and st.status in ("current", "passed"):
            st.mastery = score if st.mastery is None else st.mastery + MASTERY_STEP * (score - st.mastery)
            st.best_mastery = max(st.best_mastery or 0, st.mastery)
            st.best_accuracy_stars = max(st.best_accuracy_stars or 0, result["stars"])
            st.last_practiced = iso(today)
            if st.status == "current" and result["stars"] >= PASS_STARS:
                st.status, st.passed_date = "passed", iso(today)
            if st.status == "passed" and st.mastery >= MASTERY_LEVEL and iso(today) not in st.high_days:
                st.high_days.append(iso(today))
            if st.status == "passed" and len(st.high_days) >= MASTERY_DAYS:
                st.status, st.mastered_date = "mastered", iso(today)
                st.review_step, st.last_review_date = 0, iso(today)
                st.next_review_date = iso(today + timedelta(days=REVIEW_DAYS[0]))
            refresh(content, states, caps)
    save_states(con, student_id, states)
    if seconds:
        add_practice(con, student_id, today, seconds, guided=item_id is not None)
    out: dict[str, Any] = {"status": st.status, "item": None, "check": result}
    item = find_item(con, student_id, item_id, today) if item_id else None
    if item is not None and item["kind"] == "lesson":
        out["item"] = mark_done(con, student_id, item, None)
    return out


# ------------------------------------------------------------------------------ practice days

def add_practice(con: sqlite3.Connection, student_id: str, d: date, seconds: float, guided: bool) -> None:
    target = current_target(con, student_id)
    con.execute("INSERT OR IGNORE INTO practice_days (student_id, date, target_minutes) VALUES (?, ?, ?)",
                (student_id, iso(d), target))
    col = "guided_sec" if guided else "free_sec"
    con.execute(f"UPDATE practice_days SET {col} = {col} + ? WHERE student_id = ? AND date = ?",
                (max(0.0, seconds or 0), student_id, iso(d)))


def current_target(con: sqlite3.Connection, student_id: str) -> float:
    r = con.execute("SELECT target_minutes FROM students WHERE id = ?", (student_id,)).fetchone()
    return float(r[0]) if r else TARGET_START


def practiced(guided_sec: float, free_sec: float) -> bool:
    """A practice day: any Guided practice, or 5+ minutes of Free Play (8.7)."""
    return guided_sec > 0 or free_sec >= FREE_DAY_SEC


def practice_days(con: sqlite3.Connection, student_id: str, since: date, until: date) -> dict[str, sqlite3.Row]:
    return {r["date"]: r for r in con.execute(
        "SELECT * FROM practice_days WHERE student_id = ? AND date >= ? AND date <= ?", (student_id, iso(since), iso(until)))}


STREAK_GRACE_DAYS = 7     # one missed day in any 7 keeps the streak going (v0.57)


def streak(con: sqlite3.Connection, student_id: str, today: date) -> int:
    """The practice days in the current streak, up to today (8.6). A missed day doesn't end the
    streak as long as it is the only one in any 7 days in a row (v0.57): a day off or a sick day
    is forgiven, but doesn't count. Today isn't missed before it's over, so before today's
    practice the streak runs to yesterday, and yesterday can be the day off."""
    rows = practice_days(con, student_id, today - timedelta(days=800), today)
    done = {d for d, r in rows.items() if practiced(r["guided_sec"], r["free_sec"])}
    d = today if iso(today) in done else today - timedelta(days=1)
    first = min(done, default=None)
    n, missed = 0, None
    while first is not None and iso(d) >= first:
        if iso(d) in done:
            n += 1
        elif missed is not None and (missed - d).days < STREAK_GRACE_DAYS:
            break                                     # a second missed day within 7: the streak ends
        else:
            missed = d
        d -= timedelta(days=1)
    return n


def level_band(content: Content, states: dict[str, SkillState]) -> tuple[float, float]:
    """The session's range for the level the student is learning (v0.61): the level of the first
    skill in the map's order not passed yet (the last level once all are)."""
    levels = list(dict.fromkeys(s.level for s in content.order))
    here = next((s.level for s in content.order if not states[s.id].passed), levels[-1] if levels else "")
    i = levels.index(here) if here in levels else 0
    lo = min(BAND_FIRST + BAND_PER_LEVEL * i, TARGET_MAX - BAND_WIDTH)
    return lo, lo + BAND_WIDTH


def tired_days(con: sqlite3.Connection, student_id: str, since: date, until: date) -> set[str]:
    """Days whose Today's Practice ended on two tries in a row under the pass standard: the student
    was tiring, or the work was too hard by the end (v0.61)."""
    out = set()
    for x in con.execute("SELECT date, end_stars FROM practice_days WHERE student_id = ? AND date >= ? AND date <= ?",
                         (student_id, iso(since), iso(until))):
        xs = json.loads(x["end_stars"] or "[]")
        if len(xs) >= 2 and all(v < PASS_STARS for v in xs[-2:]):
            out.add(x["date"])
    return out


def note_ending(con: sqlite3.Connection, student_id: str, a: "AttemptInfo") -> None:
    """Keep the day's last two Today's Practice tries' stars (`tired_days`)."""
    if a.context != "guided" or a.mode != "play" or not a.completed:
        return
    con.execute("INSERT OR IGNORE INTO practice_days (student_id, date, target_minutes) VALUES (?, ?, ?)",
                (student_id, iso(a.day), current_target(con, student_id)))
    r = con.execute("SELECT end_stars FROM practice_days WHERE student_id = ? AND date = ?", (student_id, iso(a.day))).fetchone()
    xs = (json.loads(r["end_stars"] or "[]") + [a.accuracy_stars])[-2:]
    con.execute("UPDATE practice_days SET end_stars = ? WHERE student_id = ? AND date = ?", (json.dumps(xs), student_id, iso(a.day)))


def days_off(con: sqlite3.Connection, student_id: str, today: date) -> int | None:
    """Days without practice before today (None before the first practice day)."""
    for x in con.execute("SELECT * FROM practice_days WHERE student_id = ? AND date < ? ORDER BY date DESC LIMIT 60",
                         (student_id, iso(today))):
        if practiced(x["guided_sec"], x["free_sec"]):
            return (today - day(x["date"])).days - 1
    return None


def adjust_target(con: sqlite3.Connection, content: Content, student_id: str, today: date) -> float:
    """The student's session length (8.6, v0.61), from their own pattern, once a week, within their
    level's range. Only practice days count: days off never shorten it, except a break of 2 weeks
    or more, once. With 3 or more practice days in the week:
    - shorter (2.5 minutes) when the student often stops before the end, or ends on two tries in a
      row under the pass standard: tiring, or the work too hard;
    - longer when they finish nearly every session and either play on afterwards (wanting more) or
      have work waiting (catching up, a stuck skill) with their sessions full, Today's Practice
      taking 90% of its time on most days; and towards a new level's range, 2.5 a week;
    - the same otherwise. Never above the level's range; never below 10 minutes."""
    r = con.execute("SELECT target_minutes, target_checked, start_date FROM students WHERE id = ?", (student_id,)).fetchone()
    target = float(r["target_minutes"])
    checked = day(r["target_checked"]) or day(r["start_date"]) or today
    off = days_off(con, student_id, today)
    if off is not None and off >= LONG_BREAK_DAYS and checked <= today - timedelta(days=off + 1):
        target -= TARGET_STEP                 # once: the check moves past the break's last practice day
        checked = today
    states = load_states(con, content, student_id)
    lo, hi = level_band(content, states)
    if (today - checked).days >= 7:
        since = today - timedelta(days=7)
        week = [x for x in con.execute("SELECT * FROM practice_days WHERE student_id = ? AND date >= ? AND date < ?",
                                       (student_id, iso(since), iso(today)))
                if practiced(x["guided_sec"], x["free_sec"])]
        n = len(week)
        if n >= JUDGE_DAYS:
            finished = sum(1 for x in week if x["session_completed"])
            more = sum(1 for x in week if x["session_completed"] and x["free_sec"] >= MORE_PLAY_SEC)
            full = sum(1 for x in week if x["guided_sec"] >= FULL_SHARE * 60 * float(x["target_minutes"] or target))
            tired = len(tired_days(con, student_id, since, today - timedelta(days=1)) & {x["date"] for x in week})
            refresh(content, states)
            # work waiting (catching up, a stuck skill) that the sessions, full, didn't leave time for
            waiting = (len(behind(content, states, today)) >= CATCH_UP_AT or any(st.stuck for st in states.values())) \
                and full >= n / 2
            if n - finished >= STOPPED_SHARE * n or tired >= TIRED_SHARE * n:
                target -= TARGET_STEP
            elif finished >= FINISHED_SHARE * n and (more >= n / 2 or waiting or target < lo):
                target += TARGET_STEP
        checked = today
    target = max(TARGET_MIN, min(hi, target))
    con.execute("UPDATE students SET target_minutes = ?, target_checked = ? WHERE id = ?", (target, iso(checked), student_id))
    return target


def planned_minutes(con: sqlite3.Connection, student_id: str, today: date, target: float) -> float:
    """Today's session length: the student's, or a third shorter on the first day back after 4 or
    more days off, to ease back in (v0.61)."""
    off = days_off(con, student_id, today)
    if off is not None and WELCOME_BACK_DAYS <= off:
        return max(TARGET_MIN, round(target * WELCOME_BACK / TARGET_STEP) * TARGET_STEP)
    return target


# ------------------------------------------------------------------------------ sessions

def new_item(kind: str, reason: str, *, skill: Skill | None = None, piece: Piece | None = None, title: str | None = None,
             preset: str | None = None, section: int | None = None, est: float = 0) -> dict[str, Any]:
    return {"id": secrets.token_hex(6), "kind": kind, "reason": reason, "skillId": skill.id if skill else None,
            "pieceId": piece.id if piece else None, "title": title or (piece.title if piece else skill.name if skill else ""),
            "preset": preset, "section": section, "est": round(est), "done": False, "result": None, "tries": 0}


def piece_seconds(p: Piece, preset: str | None = None) -> float:
    """About two plays plus getting ready and the result screen."""
    return ITEM_OVERHEAD_SEC + 2 * p.play_seconds(preset or "100")


class Planner:
    """Builds one day's queue in slot order: warm-up review, new, practice, reward (8.5)."""

    def __init__(self, content: Content, states: dict[str, SkillState], today: date, target_minutes: float,
                 remedies: list[dict[str, Any]] | None = None, played: dict[str, set[str]] | None = None,
                 songs: dict[str, dict[str, Any]] | None = None, catch_up_run: int = 0):
        self.c, self.states, self.today = content, states, today
        self.catch_up_run = catch_up_run       # catching-up sessions in a row before today, none starting a skill
        self.remedies = remedies or []
        self.played = played or {}             # the hands each song has been played with (hands_played)
        self.songs = songs or {}               # each song's record (§8.12): its tricky phrase and last preset
        self.total = target_minutes * 60
        self.items: list[dict[str, Any]] = []
        self.used: set[str] = set()
        self.polish = 0
        self.catch_up = False                  # new skills wait while the student catches up (v0.56)
        self.trickle = False                   # ...and today one starts anyway

    def piece_for(self, s: Skill, *, library: bool = False) -> Piece | None:
        """A piece for the skill, different from the last one used when there is a choice."""
        st = self.states[s.id]
        ok = [p for p in self.c.pieces_of(s.id) if p.id not in self.used and self.ready(p, s, library)]
        if not ok:
            return None
        fresh = [p for p in ok if p.id != st.last_piece_id]
        return (fresh or ok)[0]

    def add(self, item: dict[str, Any]) -> float:
        self.items.append(item)
        if item["pieceId"]:
            self.used.add(item["pieceId"])
        return item["est"]

    def add_piece(self, reason: str, s: Skill, p: Piece, **kw) -> float:
        est = SECTION_SEC if kw.get("section") is not None else piece_seconds(p, kw.get("preset"))
        return self.add(new_item("piece", reason, skill=s, piece=p, est=est, **kw))

    def add_song(self, reason: str, s: Skill, p: Piece) -> float:
        """A song for a skill being learned (v0.40). A song for both hands that the student hasn't
        yet played with both comes one hand at a time first: the right hand, then the left (the app
        plays the other hand), then both, each step not played yet, in the same session. The
        one-hand steps are practice, scored with the one-hand aid (7.5)."""
        spent = 0.0
        done = self.played.get(p.id, set())
        if p.hands == "RL" and "both" not in done:
            for h in ("R", "L"):
                if h not in done:
                    spent += self.add({**new_item("piece", reason, skill=s, piece=p, est=piece_seconds(p)), "hands": h})
        return spent + self.add_piece(reason, s, p)

    def build(self) -> tuple[list[dict[str, Any]], bool]:
        c, states, today = self.c, self.states, self.today
        # a skill on hold for missing hardware, or waiting for a song (v0.51), isn't planned
        order = [s for s in c.order if not states[s.id].capability_hold and not states[s.id].waiting]
        stuck = [s for s in order if states[s.id].status == "current" and states[s.id].stuck]
        # catching up (v0.56, 8.1): several skills passed a week or more ago and still not mastered.
        # No new skill starts; the New slot's time goes to polishing them, behind ones first
        lag = {s.id for s in behind(c, states, today)}
        self.catch_up = len(lag) >= CATCH_UP_AT
        share = dict(SLOTS)
        if stuck:
            share["new"] -= STUCK_PRACTICE - share["practice"]
            share["practice"] = STUCK_PRACTICE

        # warm-up: due reviews, most overdue and weakest first; refreshers after two weak reviews
        budget = share["review"] * self.total
        spent = 0.0
        for s in order:
            if states[s.id].refresher and spent < budget:
                spent += self.add(new_item("lesson", "Review", skill=s, title=s.name, est=LESSON_SEC))
        due = [s for s in order if states[s.id].status == "mastered" and day(states[s.id].next_review_date) and
               day(states[s.id].next_review_date) <= today]
        due.sort(key=lambda s: (-(today - day(states[s.id].next_review_date)).days, states[s.id].mastery or 0))
        for s in due:
            if spent >= budget:
                break
            p = self.piece_for(s)
            if p:
                # at full speed, where a review can earn full credit; the student can still slow it down
                spent += self.add_piece("Review", s, p, preset="100")
            else:
                self.song_needed("Review", s)

        # new: Current skills and open lightbulbs, lowest sequence first; a stuck skill waits in Practice
        budget = share["new"] * self.total + max(0.0, share["review"] * self.total - spent)
        spent = 0.0
        learning = [s for s in order if not states[s.id].stuck and (
            states[s.id].status == "current" or
            (states[s.id].status == "locked" and s.has_lesson and not states[s.id].concept_done and lesson_open(s, states)))]
        if self.catch_up:
            begun = [s for s in learning if started(s, states[s.id])]        # one begun keeps going
            fresh = [s for s in learning if s not in begun]
            self.trickle = bool(fresh) and self.catch_up_run >= CATCH_UP_TRICKLE - 1
            learning = begun + fresh[:1] if self.trickle else begun
        nothing_new = not learning
        # skills waiting for a song aren't the end of the content: the parent's approval is still to come
        waits = [s for s in c.order if states[s.id].waiting and not states[s.id].passed and not states[s.id].capability_hold]
        end_of_content = nothing_new and not stuck and not waits and not self.catch_up
        if nothing_new and waits and not self.catch_up:
            it = new_item("needed", "New", skill=waits[0], title=WAITING_NOTE)
            it["done"] = True
            it["waiting"] = [s.id for s in waits]   # when one has a song, the day is planned again (stale)
            self.add(it)
        for s in learning:
            if spent >= budget:
                break
            spent += self.add_new(s)
        # a longer session has room for more of the new skills' pieces
        added = not self.catch_up            # (while catching up, the time goes to polish)
        while added and spent < budget * 0.8:
            added = False
            for s in learning:
                if spent >= budget * 0.8:
                    break
                if any(i["skillId"] == s.id for i in self.items):
                    p = self.piece_for(s)
                    if p:
                        spent += self.add_song("New", s, p)
                        added = True
        left_over = max(0.0, budget - spent)

        # practice: Diagnostics' remedies, support for a stuck skill, polish, a tricky spot, polish of mastered skills
        budget = share["practice"] * self.total + left_over
        spent = 0.0
        # with nothing new to learn, the New slot's time goes to polish (8.10). While catching up
        # (v0.56) polish isn't capped either, and the skills behind come first, every day, before
        # a stuck skill's support pieces
        cap = 10 ** 6 if nothing_new or self.catch_up else MAX_POLISH
        every = 1 if self.catch_up else POLISH_PASSED_DAYS
        polish = sorted((s for s in order if states[s.id].status == "passed" and self.polish_due(s, every)),
                        key=lambda s: (s.id not in lag, *self.longest_unpractised(s)))

        def polish_some(skills: list[Skill]) -> None:
            nonlocal spent
            for s in skills:
                if spent >= budget or self.polish >= cap:
                    break
                p = self.piece_for(s) if not any(i["skillId"] == s.id for i in self.items) else None
                if p:
                    spent += self.add_piece("Polish", s, p)
                    self.polish += 1

        for it in self.remedies:
            spent += self.add(it)
        if self.catch_up:
            polish_some([s for s in polish if s.id in lag])
        for s in stuck:
            st = states[s.id]
            p = next((x for x in c.pieces_of(s.id) if guided_ready(x, states)), None)
            if p:
                # short, low-pressure contact: the tricky section one day, the whole piece one preset
                # slower the next (a section alone can never pass the skill). The tricky phrase and
                # the last preset are this song's own (§8.12, v0.50; they were the skill's, so the
                # phrase could be another song's)
                since = (today - (day(st.stuck_since) or today)).days
                tp, last = self.tricky(p, st)
                if tp is not None and since % 2 == 0:
                    spent += self.add_piece("Tricky spot", s, p, section=tp)
                else:
                    spent += self.add_piece("Tricky spot", s, p, preset=SLOWER.get(last or st.last_preset or "90", "50"))
            for sp in self.support(s):
                if spent >= budget:
                    break
                spent += self.add_piece("Support", c.skills[sp.skill_id] if sp.skill_id in c.skills else s, sp)
        polish_some(polish)
        for s in order:
            st = states[s.id]
            if spent >= budget:
                break
            if st.status == "current" and not st.stuck:
                p = next((x for x in c.pieces_of(s.id) if x.id == st.last_piece_id), None)
                tp = self.tricky(p, st)[0] if p else None
                if p and tp is not None and not any(i["pieceId"] == p.id and i["section"] is not None for i in self.items):
                    spent += self.add(new_item("piece", "Tricky spot", skill=s, piece=p, section=tp, est=SECTION_SEC))
        mastered = sorted((s for s in order if states[s.id].status == "mastered" and (states[s.id].best_accuracy_stars or 0) < 5
                           and self.polish_due(s, POLISH_MASTERED_DAYS)), key=self.longest_unpractised)
        for s in mastered:
            if spent >= budget or self.polish >= cap:
                break
            p = self.piece_for(s)
            if p:
                spent += self.add_piece("Polish", s, p)
                self.polish += 1
        if nothing_new:
            # the New slot's time goes to polish, repertoire and review (8.10)
            for s in order:
                if spent >= budget:
                    break
                if states[s.id].passed and not any(i["skillId"] == s.id for i in self.items):
                    p = self.piece_for(s, library=True)
                    if p:
                        spent += self.add_piece("Polish", s, p)

        # reward: the student's choice from the library, with any time still unplanned
        spare = max(0.0, self.total * (1 - share["reward"]) - sum(i["est"] for i in self.items))
        picks = max(1, min(4, round((share["reward"] * self.total + spare) / (PICK_SEC * 1.5)))) if c.pieces else 0
        for _ in range(picks):                # (none while the library has no song this child may play)
            self.add(new_item("pick", "Your pick", title="Any song you like", est=PICK_SEC))
        return self.items, end_of_content

    def tricky(self, p: Piece, st: SkillState) -> tuple[int | None, str | None]:
        """The song's own tricky phrase (from its record, when it is one of the song's phrases now)
        and the preset it was last played at. A song with no record yet (the engine driven alone, as
        the practice simulator does) takes the skill's, only when the skill's last song was this one."""
        rec = self.songs.get(p.id)
        if rec is not None:
            tp, last = (rec.get("tricky") or {}).get("phrase"), rec.get("last_preset")
        else:
            mine = st.last_piece_id == p.id
            tp, last = (st.last_tricky_phrase if mine else None), (st.last_preset if mine else None)
        return (tp if tp is not None and tp < p.phrases else None), last

    def add_new(self, s: Skill) -> float:
        st = self.states[s.id]
        spent = 0.0
        if s.has_lesson and not st.concept_done:
            spent += self.add(new_item("lesson", "New", skill=s, title=s.name, est=LESSON_SEC))
        p = self.piece_for(s)
        if p:
            spent += self.add_song("New", s, p)
        else:
            self.song_needed("New", s)
        return spent

    def song_needed(self, reason: str, s: Skill) -> None:
        """No song this child may play practises the skill (the parent blocked them, or none is
        approved yet): a note in the session, not something to play. It is done from the start, so
        it never holds up the day's session. Not when a song is only taken by another item today."""
        if any(self.ready(p, s) for p in self.c.pieces_of(s.id)):
            return
        it = new_item("needed", reason, skill=s, title="Song needed: Parent must submit or allow more songs")
        it["done"] = True
        self.add(it)

    def ready(self, p: Piece, s: Skill, library: bool = False) -> bool:
        return library_ready(p, self.states) if library else guided_ready(p, self.states, learning=s.id)

    def longest_unpractised(self, s: Skill) -> tuple[str, float]:
        """Polish order (8.3): the skill practised longest ago first, then the lowest mastery."""
        st = self.states[s.id]
        return st.last_practiced or "", st.mastery or 0

    def polish_due(self, s: Skill, every: int) -> bool:
        if any(i["skillId"] == s.id for i in self.items):
            return False
        last = day(self.states[s.id].last_practiced)
        return last is None or (self.today - last).days >= every

    def support(self, stuck: Skill) -> list[Piece]:
        """Guided-ready pieces that exercise what the stuck skill builds on (its prerequisites and
        skills on the same track) without needing the stuck skill itself (8.1)."""
        near = set(stuck.prerequisites) | {s.id for s in self.c.order if s.track == stuck.track and s.id != stuck.id}
        out = [p for p in self.c.pieces.values() if p.id not in self.used and stuck.id not in p.required
               and set(p.featured) & near and guided_ready(p, self.states)
               and all(self.states[f].status != "locked" for f in p.featured if f in self.states)]
        out.sort(key=lambda p: self.states[p.featured[0]].last_practiced or "")
        one_each, seen = [], set()
        for p in out:
            if p.featured[0] not in seen:
                seen.add(p.featured[0])
                one_each.append(p)
        return one_each


def load_session(con: sqlite3.Connection, student_id: str, d: date) -> dict[str, Any] | None:
    r = con.execute("SELECT * FROM sessions WHERE student_id = ? AND date = ?", (student_id, iso(d))).fetchone()
    if not r:
        return None
    return {"date": r["date"], "targetMinutes": r["target_minutes"], "items": json.loads(r["queue"]),
            "endOfContent": bool(r["end_of_content"]), "catchUp": bool(r["catch_up"])}


def save_queue(con: sqlite3.Connection, student_id: str, d: str, items: list[dict[str, Any]]) -> None:
    con.execute("UPDATE sessions SET queue = ?, updated_at = datetime('now') WHERE student_id = ? AND date = ?",
                (json.dumps(items), student_id, d))
    done = bool(items) and all(i["done"] for i in items)
    con.execute("UPDATE practice_days SET session_completed = ? WHERE student_id = ? AND date = ?", (int(done), student_id, d))


def stale(content: Content, session: dict[str, Any]) -> bool:
    """Whether a saved session names a skill, or a piece to play, that the content no longer has; or
    it waited for songs (v0.51) and one of those skills has a song now (the parent approved it today)."""
    return any((i.get("skillId") and i["skillId"] not in content.skills)
               or (i.get("kind") == "piece" and i.get("pieceId") and i["pieceId"] not in content.pieces)
               or any(sid not in content.waiting for sid in i.get("waiting") or [])
               for i in session["items"])


def get_session(con: sqlite3.Connection, content: Content, student_id: str, today: date,
                caps: dict[str, bool] | None = None) -> dict[str, Any]:
    """Today's session: built on the first request of the day, then resumed on any device (8.5)."""
    s = load_session(con, student_id, today)
    if s is not None and not stale(content, s):
        return s
    if s is not None:
        # new content took away a skill or piece the session names (a new skill map): plan again
        con.execute("DELETE FROM sessions WHERE student_id = ? AND date = ?", (student_id, iso(today)))
    target = planned_minutes(con, student_id, today, adjust_target(con, content, student_id, today))
    states = load_states(con, content, student_id)
    refresh(content, states, caps)
    save_states(con, student_id, states)
    diagnostics.run(con, content, student_id, today)       # after the last session, before this one (8.8)
    remedies = diagnostics.remedy_items(con, content, student_id, states, today, target, new_item, piece_seconds)
    planner = Planner(content, states, today, target, remedies, hands_played(con, student_id),
                      song_progress.load(con, student_id), catch_up_run(con, student_id, today))
    items, end = planner.build()
    con.execute("INSERT INTO sessions (student_id, date, target_minutes, queue, end_of_content, catch_up, created_at, "
                "updated_at) VALUES (?, ?, ?, ?, ?, ?, datetime('now'), datetime('now'))",
                (student_id, iso(today), target, json.dumps(items), int(end),
                 2 if planner.trickle else int(planner.catch_up)))
    con.execute("INSERT OR IGNORE INTO practice_days (student_id, date, target_minutes) VALUES (?, ?, ?)",
                (student_id, iso(today), target))
    con.execute("UPDATE practice_days SET target_minutes = ? WHERE student_id = ? AND date = ?", (target, student_id, iso(today)))
    return load_session(con, student_id, today)


def catch_up_run(con: sqlite3.Connection, student_id: str, today: date) -> int:
    """The sessions before today planned while catching up, in a row, since one that started a new
    skill anyway (v0.56): every CATCH_UP_TRICKLE-th starts one."""
    n = 0
    for r in con.execute("SELECT catch_up FROM sessions WHERE student_id = ? AND date < ? ORDER BY date DESC",
                         (student_id, iso(today))):
        if r["catch_up"] != 1:
            break
        n += 1
    return n


def hands_played(con: sqlite3.Connection, student_id: str) -> dict[str, set[str]]:
    """The hands the student has played each song to the end with, in Play mode: "R", "L" or "both"
    (Planner.add_song), from each song's record (§8.12, v0.50)."""
    return song_progress.hands_done(con, student_id)


def find_item(con: sqlite3.Connection, student_id: str, item_id: str | None, d: date) -> dict[str, Any] | None:
    """The session item, today's or (an outbox resend after midnight) the day before."""
    for when in (d, d - timedelta(days=1)):
        s = load_session(con, student_id, when)
        if s:
            for it in s["items"]:
                if it["id"] == item_id:
                    return {**it, "_date": s["date"]}
    return None


def mark_done(con: sqlite3.Connection, student_id: str, item: dict[str, Any], result: dict | None,
              tries: int | None = None) -> dict[str, Any]:
    s = load_session(con, student_id, date.fromisoformat(item["_date"]))
    for it in s["items"]:
        if it["id"] != item["id"]:
            continue
        it["done"] = True
        if result is not None:
            old = it.get("result")
            if not old or (result.get("accuracyStars") or 0) >= (old.get("accuracyStars") or 0):
                it["result"] = result
        if tries is not None:
            it["tries"] = tries
        save_queue(con, student_id, s["date"], s["items"])
        return it
    return item


def update_item(con: sqlite3.Connection, content: Content, student_id: str, a: AttemptInfo, item: dict[str, Any],
                states: dict[str, SkillState]) -> dict[str, Any] | None:
    """An attempt made for a session item checks it off: a song played to the end, or one time
    round the item's section. Tries count toward "Try it another way" while the skill is not passed."""
    if not a.completed:
        return None
    if item["kind"] == "piece" and (item.get("section") is not None or item.get("bars")):
        if a.mode != "loop":
            return None
    elif a.mode != "play":
        return None
    if item.get("patternId"):
        diagnostics.remedy_tried(con, item["patternId"], a.day)
    piece = content.pieces.get(a.piece_id)
    result = {"accuracyStars": a.accuracy_stars, "timingStars": a.timing_stars}
    if item["kind"] == "pick" and piece:
        result["title"] = piece.title
    tries = item.get("tries", 0)
    sid = item.get("skillId")
    if sid in states and not states[sid].passed:
        tries += 1
    return mark_done(con, student_id, item, result, tries)


def continue_new_slot(con: sqlite3.Connection, content: Content, student_id: str, d: date,
                      states: dict[str, SkillState], passed: set[str], keep: str | None = None,
                      stars: float | None = None) -> None:
    """When a Current skill passes mid-session, the New slot continues with the next available
    skill (8.1): its remaining New items (other than the one just played) are replaced, in no more
    than their time. A quick learner clearly ready for more gets the next skill whole, its lesson
    and its songs, in the session's spare time (v0.61, `extra_room`)."""
    s = load_session(con, student_id, d)
    if not s:
        return
    items = s["items"]
    stale = [i for i, it in enumerate(items) if not it["done"] and it["reason"] == "New" and it["skillId"] in passed
             and it["id"] != keep]
    room = sum(items[i]["est"] for i in stale)
    extra = extra_room(con, student_id, d, s, states, stars, room, keep)
    if not stale and not extra:
        return
    queued = {it["skillId"] for it in items}
    p = Planner(content, states, d, s["targetMinutes"], played=hands_played(con, student_id),
                songs=song_progress.load(con, student_id))
    p.used = {it["pieceId"] for it in items if it["pieceId"]}
    for s2 in content.order:
        st = states[s2.id]
        if s2.id in queued or st.capability_hold or st.waiting or st.stuck:
            continue
        if s.get("catchUp") and not started(s2, st):
            continue                          # catching up (v0.56): only a skill already begun
        if st.status == "current" or (st.status == "locked" and s2.has_lesson and not st.concept_done and lesson_open(s2, states)):
            p.add_new(s2)
            break
    # no longer than what it replaces, so the session still ends near its length; or, for a quick
    # learner clearly ready for more, as long as the session's spare time
    budget, fresh = max(room * 1.25, room + extra), []
    for it in p.items:
        if it["est"] and fresh and sum(x["est"] for x in fresh) + it["est"] > budget:
            break                             # (a "Song needed" note takes no time)
        fresh.append(it)
    if not fresh:
        return
    if extra and sum(x["est"] for x in fresh) > room * 1.25:
        for it in fresh:
            it["extra"] = True                # one a day (`extra_room`)
    at = stale[0] if stale else next((i for i, it in enumerate(items) if not it["done"] and it["reason"] not in ("Review", "New")),
                                     len(items))
    rest = [it for i, it in enumerate(items) if i not in stale]
    rest[at:at] = fresh
    save_queue(con, student_id, s["date"], rest)


def extra_room(con: sqlite3.Connection, student_id: str, d: date, s: dict, states: dict[str, SkillState],
               stars: float | None, room: float, keep: str | None = None) -> float:
    """The spare seconds a quick learner's next skill may take, whole, today (v0.61), or 0. Only when
    it's clearly needed, so the work never piles up past what the student can do: the skill just
    passed easily (4 stars or more); not catching up (8.1), nothing stuck and no skill at "Try it
    another way"; no extra skill yet today; and the session would otherwise end 5 minutes or more
    short of its length."""
    if stars is None or stars < EASY_PASS_STARS or s.get("catchUp") or any(it.get("extra") for it in s["items"]):
        return 0.0
    if any(st.stuck or (st.status == "current" and st.attempts_without_pass >= TRY_ANOTHER_WAY) for st in states.values()):
        return 0.0
    r = con.execute("SELECT guided_sec FROM practice_days WHERE student_id = ? AND date = ?", (student_id, iso(d))).fetchone()
    left = sum(it["est"] for it in s["items"] if not it["done"] and it["id"] != keep) - room    # (the one just played is done)
    spare = s["targetMinutes"] * 60 - (r["guided_sec"] if r else 0) - left
    return spare if spare >= EXTRA_SPARE_SEC else 0.0


def skip_item(con: sqlite3.Connection, student_id: str, item_id: str, today: date) -> dict[str, Any] | None:
    """Skip once: the item moves to the end of the queue (8.5)."""
    s = load_session(con, student_id, today)
    if not s:
        return None
    items = s["items"]
    i = next((k for k, it in enumerate(items) if it["id"] == item_id and not it["done"]), None)
    if i is None:
        return s
    it = items.pop(i)
    it["skipped"] = True
    items.append(it)
    save_queue(con, student_id, s["date"], items)
    return load_session(con, student_id, today)


# ------------------------------------------------------------------------------ reports

def skills_out(content: Content, states: dict[str, SkillState], today: date, session: dict | None = None) -> list[dict]:
    in_session = {it["skillId"] for it in (session or {}).get("items", []) if not it["done"]}
    out = []
    for s in content.order:
        st = states[s.id]
        out.append({
            "skillId": s.id, "status": st.status, "lessonOpen": lesson_open(s, states), "conceptDone": st.concept_done,
            "hold": st.capability_hold, "mastery": st.mastery, "bestMastery": st.best_mastery,
            "accuracyStars": st.best_accuracy_stars, "timingStars": st.best_timing_stars, "stuck": st.stuck,
            "due": st.status == "mastered" and bool(st.next_review_date) and day(st.next_review_date) <= today,
            "today": s.id in in_session, "attemptsWithoutPass": st.attempts_without_pass,
            "tryAnotherWay": st.status == "current" and st.attempts_without_pass >= TRY_ANOTHER_WAY,
            "refresher": st.refresher, "nextReview": st.next_review_date, "waiting": st.waiting,
        })
    return out


def runway(con: sqlite3.Connection, content: Content, student_id: str, states: dict[str, SkillState], today: date) -> dict:
    """Skills left before the end of the authored content, and an estimate at the current pace (8.10)."""
    remaining = [s for s in content.order if not states[s.id].passed and not states[s.id].capability_hold]
    waiting = sum(1 for s in remaining if states[s.id].waiting)
    since = today - timedelta(days=28)
    recent = sum(1 for st in states.values() if st.passed_date and day(st.passed_date) >= since)
    per_day = recent / 28
    days_left = round(len(remaining) / per_day) if per_day else None
    return {"remaining": len(remaining), "passedLast28Days": recent, "daysLeft": days_left,
            "alert": len(remaining) < RUNWAY_SKILLS or (days_left is not None and days_left < RUNWAY_DAYS),
            "heldBy": sorted({c for s in content.order if states[s.id].capability_hold for c in s.capabilities}),
            "waitingForSongs": waiting}


PACE_DAYS = 28            # the window the student's pace is measured over (v0.60)
PACE_MIN_DAYS = 5         # practice days in it before the Journey map shows an estimate


def pace(con: sqlite3.Connection, student_id: str, today: date) -> dict:
    """The student's current pace (v0.60): skills passed per practice day over the last 4 weeks,
    for the Journey map's estimate of each level's practice days; `perDay` is None until there are
    PACE_MIN_DAYS practice days and a skill passed in the window."""
    since = today - timedelta(days=PACE_DAYS - 1)
    rows = practice_days(con, student_id, since, today)
    days = sum(1 for x in rows.values() if practiced(x["guided_sec"], x["free_sec"]))
    passed = con.execute("SELECT COUNT(*) FROM skill_states WHERE student_id = ? AND passed_date >= ? AND passed_date <= ?",
                         (student_id, iso(since), iso(today))).fetchone()[0]
    per = passed / days if days >= PACE_MIN_DAYS and passed else None
    return {"practiceDays": days, "skillsPassed": passed, "perDay": per}


def level_days(con: sqlite3.Connection, content: Content, student_id: str, states: dict[str, SkillState]) -> dict[str, int]:
    """Each finished level's practice days (v0.60), for the Journey map: from the student's first
    day, or the day after the level before was finished, to the day its last skill passed. A skill
    held for a capability has no pass of its own and doesn't count; a level with nothing passed of
    its own isn't listed."""
    out: dict[str, int] = {}
    r = con.execute("SELECT start_date FROM students WHERE id = ?", (student_id,)).fetchone()
    start = day(r["start_date"]) if r and r["start_date"] else None
    levels = list(dict.fromkeys(s.level for s in content.order))
    for lv in levels:
        mine = [states[s.id] for s in content.order if s.level == lv]
        if not mine or not all(st.passed for st in mine):
            break                         # the levels come in order: none after an unfinished one is done
        dates = [day(st.passed_date) for st in mine if st.passed_date and not st.capability_hold]
        if not dates:
            continue
        end = max(dates)
        first = start or min(dates)
        rows = practice_days(con, student_id, first, end)
        out[lv] = max(1, sum(1 for x in rows.values() if practiced(x["guided_sec"], x["free_sec"])))
        start = end + timedelta(days=1)
    return out


def day_out(con: sqlite3.Connection, student_id: str, today: date, session: dict | None) -> dict:
    r = con.execute("SELECT * FROM practice_days WHERE student_id = ? AND date = ?", (student_id, iso(today))).fetchone()
    items = (session or {}).get("items", [])
    return {"date": iso(today), "guidedSec": r["guided_sec"] if r else 0, "freeSec": r["free_sec"] if r else 0,
            "targetMinutes": (session or {}).get("targetMinutes") or current_target(con, student_id),
            "streak": streak(con, student_id, today), "completed": bool(items) and all(i["done"] for i in items),
            "pace": pace(con, student_id, today)}
