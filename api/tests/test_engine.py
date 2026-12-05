"""M5 lesson engine rules (arch §8), driven directly with explicit days."""
from datetime import date, timedelta

import pytest

from app import db, engine
from app.content import Content
from app.engine import AttemptInfo

from conftest import PIECES, SKILLS, piece

D0 = date(2026, 10, 5)            # a Monday


@pytest.fixture()
def con(tmp_path):
    path = str(tmp_path / "e.db")
    db.migrate(path)
    c = db.connect(path)
    c.execute("INSERT INTO students (id, name, avatar, start_date, created_at) VALUES ('s1', 'Ada', 'x', ?, ?)",
              (D0.isoformat(), D0.isoformat()))
    yield c
    c.close()


@pytest.fixture()
def content():
    return Content.from_json({"skills": SKILLS}, {"contentVersion": "t", "pieces": PIECES})


def play(con, content, pid, d, stars=3.0, timing=3.0, acc=None, context="guided", item=None, skill=None, mode="play",
         completed=True, tricky=None, preset="100"):
    acc = acc if acc is not None else stars / 5 * 0.95 + 0.05
    a = AttemptInfo(piece_id=pid, day=d, context=context, mode=mode, completed=completed, accuracy=acc,
                    accuracy_stars=stars, timing_stars=timing, duration_sec=60, skill_id=skill,
                    item_id=item["id"] if item else None, tricky_phrase=tricky, preset=preset)
    return engine.record_attempt(con, content, "s1", a)


def states(con, content):
    return engine.load_states(con, content, "s1")


def learn(con, content, sid, d):
    engine.lesson_done(con, content, "s1", sid, d)


def test_a_new_student_starts_with_the_first_lightbulb(con, content):
    s = engine.get_session(con, content, "s1", D0)
    kinds = [(i["kind"], i["reason"], i["skillId"]) for i in s["items"]]
    assert kinds[:2] == [("lesson", "New", "t.a"), ("piece", "New", "t.a")] and kinds[-1][0] == "pick"
    st = states(con, content)
    assert st["t.a"].status == "locked"
    out = {x["skillId"]: x for x in engine.skills_out(content, st, D0)}
    assert out["t.a"]["lessonOpen"] and not out["t.b"]["lessonOpen"]
    assert engine.lesson_done(con, content, "s1", "t.a", D0)["status"] == "current"
    # the same day's session is resumed, not rebuilt
    assert engine.get_session(con, content, "s1", D0)["items"][0]["id"] == s["items"][0]["id"]


def test_passing_opens_the_branches_and_needs_three_stars(con, content):
    learn(con, content, "t.a", D0)
    play(con, content, "pa1", D0, stars=2.5)
    assert states(con, content)["t.a"].status == "current"
    fx = play(con, content, "pa1", D0, stars=3.0, timing=1.0)
    st = states(con, content)
    assert fx["passed"] == ["t.a"] and st["t.a"].status == "passed" and st["t.a"].attempts_without_pass == 0
    out = {x["skillId"]: x for x in engine.skills_out(content, st, D0)}
    assert out["t.b"]["lessonOpen"] and out["t.c"]["lessonOpen"] and not out["t.d"]["lessonOpen"]   # d also needs c


def test_a_section_or_an_unfinished_play_never_passes(con, content):
    learn(con, content, "t.a", D0)
    play(con, content, "pa1", D0, stars=5, mode="loop")
    play(con, content, "pa1", D0, stars=5, completed=False)
    assert states(con, content)["t.a"].status == "current"


def test_rhythm_skills_also_need_three_timing_stars(con, content):
    for sid in ("t.a", "t.b"):
        learn(con, content, sid, D0)
        play(con, content, f"p{sid[-1]}1", D0, stars=4)
    learn(con, content, "t.e", D0)
    play(con, content, "pe1", D0, stars=5, timing=2.5)
    assert states(con, content)["t.e"].status == "current"
    play(con, content, "pe1", D0, stars=3, timing=3)
    assert states(con, content)["t.e"].status == "passed"


def test_mastery_is_a_running_value_with_best_so_far(con, content):
    learn(con, content, "t.a", D0)
    play(con, content, "pa1", D0, acc=0.6, stars=3)
    assert states(con, content)["t.a"].mastery == pytest.approx(0.6)       # the first attempt sets it
    play(con, content, "pa1", D0, acc=1.0, stars=5)
    st = states(con, content)["t.a"]
    assert st.mastery == pytest.approx(0.6 + 0.3 * 0.4) and st.best_accuracy_stars == 5
    play(con, content, "pa1", D0, acc=0.2, stars=1)
    st = states(con, content)["t.a"]
    assert st.mastery < 0.72 and st.best_mastery == pytest.approx(0.72) and st.best_accuracy_stars == 5
    # Free Play: half the step, for the song's featured skills
    before = st.mastery
    play(con, content, "pa2", D0, acc=1.0, stars=5, context="free")
    assert states(con, content)["t.a"].mastery == pytest.approx(before + 0.15 * (1 - before))


def test_mastered_needs_two_days_at_four_stars_and_timing(con, content):
    learn(con, content, "t.a", D0)
    play(con, content, "pa1", D0, acc=0.95, stars=5, timing=2)
    play(con, content, "pa1", D0, acc=0.95, stars=5, timing=2)
    assert states(con, content)["t.a"].status == "passed"                  # one day only
    play(con, content, "pa1", D0 + timedelta(days=1), acc=0.95, stars=5, timing=2.5)
    assert states(con, content)["t.a"].status == "passed"                  # no attempt with 3+ timing stars yet
    fx = play(con, content, "pa1", D0 + timedelta(days=1), acc=0.95, stars=5, timing=3.5)
    st = states(con, content)["t.a"]
    assert fx["mastered"] == ["t.a"] and st.status == "mastered"
    assert st.review_step == 0 and st.next_review_date == (D0 + timedelta(days=2)).isoformat()


def master(con, content, sid="t.a", pid="pa1", d=D0):
    learn(con, content, sid, d)
    play(con, content, pid, d, acc=0.95, stars=5, timing=4)
    play(con, content, pid, d + timedelta(days=1), acc=0.95, stars=5, timing=4)
    assert states(con, content)[sid].status == "mastered"
    return d + timedelta(days=1)


def review_item(con, content, d, sid):
    s = engine.get_session(con, content, "s1", d)
    return next(i for i in s["items"] if i["reason"] == "Review" and i["skillId"] == sid)


def test_the_review_ladder(con, content):
    d = master(con, content)                       # mastered on D0+1: review due D0+2
    d += timedelta(days=1)
    it = review_item(con, content, d, "t.a")
    play(con, content, it["pieceId"], d, stars=4.5, item=it, skill="t.a")
    st = states(con, content)["t.a"]
    assert st.review_step == 1 and st.next_review_date == (d + timedelta(days=3)).isoformat()
    d += timedelta(days=3)
    it = review_item(con, content, d, "t.a")
    play(con, content, it["pieceId"], d, stars=3.5, item=it, skill="t.a")   # OK: same interval
    st = states(con, content)["t.a"]
    assert st.review_step == 1 and st.next_review_date == (d + timedelta(days=3)).isoformat()
    d += timedelta(days=3)
    it = review_item(con, content, d, "t.a")
    m = states(con, content)["t.a"].mastery
    play(con, content, it["pieceId"], d, stars=2.5, acc=m, item=it, skill="t.a")   # weak: back to 1 day, mastery -10%
    st = states(con, content)["t.a"]
    assert st.review_step == 0 and st.next_review_date == (d + timedelta(days=1)).isoformat()
    assert st.mastery == pytest.approx(m * 0.9) and st.status == "mastered"
    d += timedelta(days=1)
    it = review_item(con, content, d, "t.a")
    play(con, content, it["pieceId"], d, stars=2, acc=0.5, item=it, skill="t.a")   # two weak in a row
    st = states(con, content)["t.a"]
    assert st.status == "passed" and st.refresher and st.next_review_date is None and st.best_accuracy_stars == 5
    s = engine.get_session(con, content, "s1", d + timedelta(days=1))
    assert s["items"][0]["kind"] == "lesson" and s["items"][0]["reason"] == "Review" and s["items"][0]["skillId"] == "t.a"


def test_a_review_played_again_the_same_day_is_one_review(con, content):
    """8.3: replays of the day's Review item count once on the ladder, judged on the day's best
    play; the best play still counts for the student's personal best."""
    d = master(con, content) + timedelta(days=1)
    it = review_item(con, content, d, "t.a")
    assert it["preset"] == "100"                   # opens at full speed, where it can earn full credit
    for stars in (4.5, 5, 4.5):
        play(con, content, it["pieceId"], d, stars=stars, item=it, skill="t.a")
    st = states(con, content)["t.a"]
    assert st.review_step == 1 and st.next_review_date == (d + timedelta(days=3)).isoformat()
    assert st.best_accuracy_stars == 5
    # a weak warm-up, then a good play: the day's review is a good one
    d += timedelta(days=3)
    it = review_item(con, content, d, "t.a")
    play(con, content, it["pieceId"], d, stars=2.5, item=it, skill="t.a")
    assert states(con, content)["t.a"].review_step == 0
    play(con, content, it["pieceId"], d, stars=4, item=it, skill="t.a")
    st = states(con, content)["t.a"]
    assert st.review_step == 2 and st.weak_reviews == 0 and st.next_review_date == (d + timedelta(days=7)).isoformat()
    # two weak plays on one day are one weak review: no refresher yet, and mastery lowered once
    d += timedelta(days=7)
    it = review_item(con, content, d, "t.a")
    m = states(con, content)["t.a"].mastery
    play(con, content, it["pieceId"], d, stars=2.5, acc=m, item=it, skill="t.a")
    play(con, content, it["pieceId"], d, stars=2, acc=m * 0.9, item=it, skill="t.a")
    st = states(con, content)["t.a"]
    assert st.status == "mastered" and st.weak_reviews == 1 and st.review_step == 0 and not st.refresher
    assert st.mastery == pytest.approx(m * 0.9)
    # the next day's weak review is the second in a row
    d += timedelta(days=1)
    it = review_item(con, content, d, "t.a")
    play(con, content, it["pieceId"], d, stars=2, acc=0.5, item=it, skill="t.a")
    st = states(con, content)["t.a"]
    assert st.status == "passed" and st.refresher
    # a good replay that day takes the skill back to Mastered: the day's best play counts
    play(con, content, it["pieceId"], d, stars=4.5, item=it, skill="t.a")
    st = states(con, content)["t.a"]
    assert st.status == "mastered" and not st.refresher and st.review_step == 1


def test_polish_goes_to_the_skill_practised_longest_ago(con, content):
    st = states(con, content)
    for sid, mastery, ago in (("t.a", 0.84, 9), ("t.b", 0.5, 4)):
        st[sid].status, st[sid].concept_done, st[sid].mastery = "passed", True, mastery
        st[sid].last_practiced = (D0 - timedelta(days=ago)).isoformat()
    items, _ = engine.Planner(content, st, D0, 30).build()
    assert [i["skillId"] for i in items if i["reason"] == "Polish"][:2] == ["t.a", "t.b"]


def test_catching_up_holds_new_skills_until_the_ones_behind_are_mastered(con, content):
    """v0.56 (8.1 "Catching up"): 3 skills passed a week or more ago and still not mastered: no new
    skill starts, one already begun keeps going, the time goes to polishing them, and every 4th
    catching-up session in a row one new skill starts anyway."""
    for sid, pid in (("t.a", "pa1"), ("t.b", "pb1"), ("t.c", "pc1")):
        learn(con, content, sid, D0)
        play(con, content, pid, D0, stars=3.0)
    learn(con, content, "t.d", D0 + timedelta(days=3))               # begun before the catching up
    assert [s.id for s in engine.behind(content, states(con, content), D0 + timedelta(days=6))] == []
    d = D0 + timedelta(days=7)
    assert [s.id for s in engine.behind(content, states(con, content), d)] == ["t.a", "t.b", "t.c"]
    s = engine.get_session(con, content, "s1", d)
    assert s["catchUp"] and not s["endOfContent"]
    assert {i["skillId"] for i in s["items"] if i["reason"] == "New"} == {"t.d"}      # not t.e's lightbulb
    assert {i["skillId"] for i in s["items"] if i["reason"] == "Polish"} == {"t.a", "t.b", "t.c"}   # past MAX_POLISH
    for n in (8, 9):
        assert engine.get_session(con, content, "s1", D0 + timedelta(days=n))["catchUp"]
    assert engine.catch_up_run(con, "s1", D0 + timedelta(days=10)) == 3
    s = engine.get_session(con, content, "s1", D0 + timedelta(days=10))         # the 4th in a row
    assert s["catchUp"] and {i["skillId"] for i in s["items"] if i["reason"] == "New"} == {"t.d", "t.e"}
    assert engine.catch_up_run(con, "s1", D0 + timedelta(days=11)) == 0         # counting starts again
    # mastering one of them is enough: two behind don't hold new skills
    for n in (11, 12):
        for _ in range(3):
            play(con, content, "pa1", D0 + timedelta(days=n), stars=5.0, timing=5.0)
    assert states(con, content)["t.a"].status == "mastered"
    s = engine.get_session(con, content, "s1", D0 + timedelta(days=13))
    assert not s["catchUp"] and "t.e" in {i["skillId"] for i in s["items"] if i["reason"] == "New"}


def test_a_skill_with_no_song_the_child_may_play_says_a_song_is_needed(con, content):
    learn(con, content, "t.a", D0)
    play(con, content, "pa1", D0, stars=4)                       # t.b and t.c open
    blocked = content.only(lambda pid: pid != "pb1")             # the parent blocked t.b's song
    s = engine.get_session(con, blocked, "s1", D0 + timedelta(days=1))
    needed = [i for i in s["items"] if i["kind"] == "needed"]
    assert [i["skillId"] for i in needed] == ["t.b"] and needed[0]["done"] and needed[0]["reason"] == "New"
    assert needed[0]["title"] == "Song needed: Parent must submit or allow more songs"
    assert not any(i["pieceId"] == "pb1" for i in s["items"])
    assert not any(i["kind"] == "needed" and i["skillId"] == "t.c" for i in s["items"])   # t.c has its song


def test_a_strong_play_counts_as_an_implicit_review(con, content):
    d = master(con, content)
    play(con, content, "pa2", d, stars=5, context="free")                    # the same day: too soon
    assert states(con, content)["t.a"].review_step == 0
    play(con, content, "pa2", d + timedelta(days=1), stars=4, context="free")
    assert states(con, content)["t.a"].review_step == 1
    play(con, content, "pa2", d + timedelta(days=2), stars=3.5, context="free")   # not strong: no review
    assert states(con, content)["t.a"].review_step == 1


def test_try_another_way_after_three_tries_and_stuck_after_six_over_two_days(con, content):
    learn(con, content, "t.a", D0)
    s = engine.get_session(con, content, "s1", D0)
    it = next(i for i in s["items"] if i["kind"] == "piece")
    for _ in range(3):
        fx = play(con, content, it["pieceId"], D0, stars=2, item=it, skill="t.a")
    assert fx["item"]["tries"] == 3 and fx["item"]["done"]
    out = {x["skillId"]: x for x in engine.skills_out(content, states(con, content), D0)}
    assert out["t.a"]["tryAnotherWay"] and not out["t.a"]["stuck"]
    for _ in range(3):
        play(con, content, "pa1", D0, stars=2, tricky=1)
    assert not states(con, content)["t.a"].stuck                            # 6 attempts, but one day
    play(con, content, "pa1", D0 + timedelta(days=1), stars=2, tricky=1)
    st = states(con, content)["t.a"]
    assert st.stuck and st.stuck_since == (D0 + timedelta(days=1)).isoformat()
    play(con, content, "pa1", D0 + timedelta(days=2), stars=3)
    st = states(con, content)["t.a"]
    assert st.status == "passed" and not st.stuck


def test_a_stuck_skill_gets_support_practice_and_other_branches_continue(con, content):
    learn(con, content, "t.a", D0)
    play(con, content, "pa1", D0, stars=4)
    for sid in ("t.b", "t.c"):
        learn(con, content, sid, D0)
    for k in range(6):
        play(con, content, "pb1", D0 + timedelta(days=k % 2), stars=1.5, tricky=2)
    assert states(con, content)["t.b"].stuck
    s = engine.get_session(con, content, "s1", D0 + timedelta(days=2))
    reasons = [(i["reason"], i["skillId"], i["section"]) for i in s["items"]]
    tricky = [i for i in s["items"] if i["skillId"] == "t.b"]
    # once, short: the whole piece one preset slower one day, the tricky section the next
    assert [(i["reason"], i["section"], i["preset"]) for i in tricky] == [("Tricky spot", None, "90")]
    nxt = [i for i in engine.get_session(con, content, "s1", D0 + timedelta(days=3))["items"] if i["skillId"] == "t.b"]
    assert [(i["reason"], i["section"]) for i in nxt] == [("Tricky spot", 2)]
    assert ("New", "t.c", None) in reasons                                  # the other branch keeps its place
    support = [i for i in s["items"] if i["reason"] == "Support"]
    assert support and all(i["skillId"] == "t.a" for i in support)          # b builds on a, and needs nothing stuck


def test_passing_mid_session_moves_the_new_slot_on(con, content):
    s = engine.get_session(con, content, "s1", D0)
    engine.lesson_done(con, content, "s1", "t.a", D0, s["items"][0]["id"])
    s = engine.get_session(con, content, "s1", D0)
    it = next(i for i in s["items"] if i["kind"] == "piece" and i["skillId"] == "t.a")
    new_a = [i for i in s["items"] if i["reason"] == "New" and i["skillId"] == "t.a" and i["id"] != it["id"] and not i["done"]]
    assert new_a                                                         # the second t.a piece
    play(con, content, it["pieceId"], D0, stars=4, item=it, skill="t.a")
    after = engine.get_session(con, content, "s1", D0)["items"]
    assert not any(i["id"] in {x["id"] for x in new_a} for i in after)
    assert next(i for i in after if i["id"] == it["id"])["done"]            # the item played is checked off
    nxt = [i for i in after if not i["done"] and i["reason"] == "New"]
    assert nxt and nxt[0]["skillId"] == "t.b" and nxt[0]["kind"] == "lesson"   # lowest sequence first


def test_a_capability_hold_skips_the_skill_and_counts_as_passed(con, tmp_path):
    skills = [dict(SKILLS[0]), {"id": "t.p", "name": "Pedal", "sequence": 15, "track": "technique", "prerequisites": ["t.a"],
                                "requiredCapabilities": ["pedal"], "pieces": ["pp1"]},
              {"id": "t.q", "name": "After pedal", "sequence": 18, "track": "reading", "prerequisites": ["t.p"], "pieces": ["pq1"]}]
    c = Content.from_json({"skills": skills}, {"pieces": [piece("pa1", "t.a"), piece("pp1", "t.p"), piece("pq1", "t.q")]})
    learn(con, c, "t.a", D0)
    play(con, c, "pa1", D0, stars=4)
    caps = engine.device_caps({"hasPedal": False})
    s = engine.get_session(con, c, "s1", D0 + timedelta(days=1), caps)
    assert "t.p" not in {i["skillId"] for i in s["items"]}
    assert ("lesson", "t.q") in {(i["kind"], i["skillId"]) for i in s["items"]}
    st = engine.load_states(con, c, "s1")
    engine.refresh(c, st, caps)
    assert st["t.p"].capability_hold
    engine.refresh(c, st, engine.device_caps({"hasPedal": True}))
    assert not st["t.p"].capability_hold


def test_end_of_content_keeps_the_session_full(con, content):
    d = D0
    for s in SKILLS:
        learn(con, content, s["id"], d)
        play(con, content, s["pieces"][0], d, stars=4, timing=4)
    assert all(st.passed for st in states(con, content).values())
    s = engine.get_session(con, content, "s1", d + timedelta(days=4))
    assert s["endOfContent"] and len([i for i in s["items"] if i["kind"] == "piece"]) >= 3
    assert engine.runway(con, content, "s1", states(con, content), d)["remaining"] == 0


def test_streak_forgives_one_missed_day_in_seven(con, content):
    # practiced on days 0 to 20 except days 3 and 10 (7 apart) and day 15 (5 after day 10)
    for k in range(21):
        if k not in (3, 10, 15):
            engine.add_practice(con, "s1", D0 + timedelta(days=k), 600, True)
    assert engine.streak(con, "s1", D0 + timedelta(days=14)) == 13        # days 0-14 but 3 and 10 (7 apart)
    assert engine.streak(con, "s1", D0 + timedelta(days=15)) == 13        # before today's practice
    assert engine.streak(con, "s1", D0 + timedelta(days=20)) == 9         # day 15 is too soon after day 10: from day 11
    assert engine.streak(con, "s1", D0 + timedelta(days=21)) == 9         # today not over yet
    assert engine.streak(con, "s1", D0 + timedelta(days=22)) == 5         # yesterday off, 6 days after day 15: from day 16
    assert engine.streak(con, "s1", D0 + timedelta(days=23)) == 0         # two days off in a row
    assert engine.streak(con, "s1", D0) == 1


def test_skip_moves_an_item_to_the_end(con, content):
    s = engine.get_session(con, content, "s1", D0)
    first = s["items"][0]["id"]
    s = engine.skip_item(con, "s1", first, D0)
    assert s["items"][-1]["id"] == first and s["items"][-1]["skipped"]


def test_practice_days_streak_and_target_length(con, content):
    for k in range(5):
        engine.add_practice(con, "s1", D0 + timedelta(days=k), 600, True)
    assert engine.streak(con, "s1", D0 + timedelta(days=4)) == 5
    assert engine.streak(con, "s1", D0 + timedelta(days=5)) == 5          # before today's practice
    engine.add_practice(con, "s1", D0 + timedelta(days=5), 200, False)    # under 5 minutes of Free Play: not a practice day
    assert engine.streak(con, "s1", D0 + timedelta(days=5)) == 5
    assert engine.streak(con, "s1", D0 + timedelta(days=6)) == 5          # one day off is forgiven (v0.57)
    assert engine.streak(con, "s1", D0 + timedelta(days=7)) == 0          # two in a row are not
    # days off never shorten the session (v0.61): 7 missed, the length holds, and the first day
    # back is a third shorter, to ease back in
    t = engine.adjust_target(con, content, "s1", D0 + timedelta(days=12))
    assert t == 15.0 and engine.planned_minutes(con, "s1", D0 + timedelta(days=12), t) == 10.0
    assert engine.planned_minutes(con, "s1", D0 + timedelta(days=7), t) == 15.0      # 2 days off: as usual


def week(con, content, days, finished=True, free=0, guided=600, start=D0):
    """`days` practice days from `start`, each with a session (finished or not) and `free` seconds after it."""
    for k in days:
        d = start + timedelta(days=k)
        engine.get_session(con, content, "s1", d)
        engine.add_practice(con, "s1", d, guided, True)
        if free:
            engine.add_practice(con, "s1", d, free, False)
        con.execute("UPDATE practice_days SET session_completed = ? WHERE student_id = 's1' AND date = ?",
                    (int(finished), d.isoformat()))


def test_a_student_who_finishes_and_plays_on_gets_a_longer_session(con, content):
    week(con, content, range(4), free=240)                               # 4 days, each finished, 4 minutes more
    assert engine.adjust_target(con, content, "s1", D0 + timedelta(days=7)) == 17.5
    assert engine.adjust_target(con, content, "s1", D0 + timedelta(days=8)) == 17.5   # once a week


def test_finishing_without_wanting_more_holds_the_length(con, content):
    week(con, content, range(6))                                         # finished, but stopped there
    assert engine.adjust_target(con, content, "s1", D0 + timedelta(days=7)) == 15.0


def test_too_few_practice_days_say_nothing_about_the_length(con, content):
    week(con, content, (0, 3), free=240)
    assert engine.adjust_target(con, content, "s1", D0 + timedelta(days=7)) == 15.0


def test_stopping_before_the_end_shortens_the_session(con, content):
    week(con, content, range(5), finished=False)
    assert engine.adjust_target(con, content, "s1", D0 + timedelta(days=7)) == 12.5


def test_ending_on_tries_under_the_pass_standard_shortens_the_session(con, content):
    learn(con, content, "t.a", D0)
    for k in range(4):
        d = D0 + timedelta(days=k)
        week(con, content, [k], free=240)
        play(con, content, "pa1", d, stars=4, acc=0.9)
        play(con, content, "pa1", d, stars=2, acc=0.6)                    # a session that ends on two weak tries
        play(con, content, "pa2", d, stars=2.5, acc=0.65)
    assert engine.tired_days(con, "s1", D0, D0 + timedelta(days=6)) == {(D0 + timedelta(days=k)).isoformat() for k in range(4)}
    assert engine.adjust_target(con, content, "s1", D0 + timedelta(days=7)) == 12.5


def test_the_length_stays_in_the_levels_range(con, content):
    con.execute("UPDATE students SET target_minutes = 20")
    week(con, content, range(5), free=240)
    assert engine.adjust_target(con, content, "s1", D0 + timedelta(days=7)) == 20.0   # Level 0's range is 10-20
    skills = [{**s, "level": "L0" if s["id"] == "t.a" else "L1"} for s in SKILLS]
    two = Content.from_json({"skills": skills}, {"contentVersion": "t", "pieces": PIECES})
    assert engine.level_band(two, states(con, two)) == (10.0, 20.0)
    master(con, two)                                                      # t.a passed: learning the second level
    assert engine.level_band(two, states(con, two)) == (15.0, 25.0)


def test_a_new_levels_range_is_reached_a_step_a_week(con):
    skills = [{**s, "level": "L0" if s["id"] == "t.a" else "L2"} for s in SKILLS]
    c = Content.from_json({"skills": skills}, {"contentVersion": "t", "pieces": PIECES})
    master(con, c)                                                        # now in a level whose range is 15-25
    con.execute("UPDATE students SET target_minutes = 10")
    week(con, c, range(6))                                                # finished; no more play needed to rise to the range
    assert engine.adjust_target(con, c, "s1", D0 + timedelta(days=7)) == 12.5


def test_a_long_break_shortens_the_session_once(con, content):
    week(con, content, range(3))
    t = engine.adjust_target(con, content, "s1", D0 + timedelta(days=20))  # 17 days off
    assert t == 12.5 and engine.adjust_target(con, content, "s1", D0 + timedelta(days=20)) == 12.5


def test_a_song_the_session_may_ask_for_is_open_in_the_library(con, content):
    # v0.47: library-ready is the session's rule, one Current skill beyond the passed ones
    pa1 = content.pieces["pa1"]
    assert not engine.library_ready(pa1, states(con, content))       # t.a not learned yet
    learn(con, content, "t.a", D0)
    st = states(con, content)
    assert st["t.a"].status == "current" and engine.library_ready(pa1, st)


def test_other_required_skills_get_review_credit_from_their_own_bars(con, content):
    # pd1 needs t.a in bars 1-2 and features t.d in bars 3-4 (skill measures, §6.8)
    pd1 = content.pieces["pd1"]
    pd1.required, pd1.skill_measures = ["t.a", "t.c", "t.d"], {"t.a": [1, 2], "t.d": [3, 4]}
    pd1.bar_notes = {1: 4, 2: 4, 3: 4, 4: 4}
    d = master(con, content)                                   # t.a mastered: first review due the next day
    d += timedelta(days=1)
    step = states(con, content)["t.a"].review_step
    m = states(con, content)["t.a"].mastery
    info = AttemptInfo(piece_id="pd1", day=d, context="free", accuracy=0.7, accuracy_stars=2.5, timing_stars=2,
                       note_errors=[{"kind": "missed", "bar": 3}, {"kind": "wrong", "bar": 4}] * 2)
    fx = engine.record_attempt(con, content, "s1", info)
    st = states(con, content)["t.a"]
    assert "t.a" in fx["reviewed"] and st.review_step == step + 1 and st.mastery == m   # credit only
    d += timedelta(days=3)
    info = AttemptInfo(piece_id="pd1", day=d, context="free", accuracy=0.7, accuracy_stars=2.5,
                       note_errors=[{"kind": "missed", "bar": 1}] * 3)       # 5 of 8 in its bars: weak
    fx = engine.record_attempt(con, content, "s1", info)
    assert "t.a" not in fx["reviewed"]


def test_a_new_skill_map_replans_todays_session(con, content):
    old = engine.get_session(con, content, "s1", D0)
    assert engine.get_session(con, content, "s1", D0)["items"][0]["id"] == old["items"][0]["id"]      # resumed
    # the same map under new ids (the placeholder map replaced by the real one)
    new_id = lambda x: x.replace("t.", "n.") if x else x
    skills = [{**s, "id": new_id(s["id"]), "prerequisites": [new_id(q) for q in s["prerequisites"]]} for s in SKILLS]
    pieces = [piece("n" + p["id"], new_id(p["skillId"]), p["title"]) for p in PIECES]
    new = Content.from_json({"skills": skills}, {"contentVersion": "t2", "pieces": pieces})
    s = engine.get_session(con, new, "s1", D0)
    assert s["items"][0]["id"] != old["items"][0]["id"]
    assert all(not i.get("skillId") or i["skillId"].startswith("n.") for i in s["items"])


def two_hand_content():
    """t.a's songs, the second one for both hands."""
    pieces = [piece("pa1", "t.a"), {**piece("pa2", "t.a"), "hands": "RL"}, *PIECES[2:]]
    skills = [{**s, "pieces": ["pa2", "pa1"]} if s["id"] == "t.a" else s for s in SKILLS]
    return Content.from_json({"skills": skills}, {"contentVersion": "t", "pieces": pieces})


def test_songs_come_in_the_skill_maps_order():
    c = two_hand_content()
    assert [p.id for p in c.pieces_of("t.a")] == ["pa2", "pa1"]


def test_a_new_song_for_both_hands_comes_one_hand_at_a_time_first(con):
    # v0.40: right hand, left hand, then both, each step not played yet
    c = two_hand_content()
    st = engine.load_states(con, c, "s1")
    items, _ = engine.Planner(c, st, D0, 30).build()
    steps = [(i["pieceId"], i.get("hands")) for i in items if i["reason"] == "New" and i["kind"] == "piece"]
    assert steps[:3] == [("pa2", "R"), ("pa2", "L"), ("pa2", None)]
    items, _ = engine.Planner(c, st, D0, 30, played={"pa2": {"R"}}).build()
    assert [(i["pieceId"], i.get("hands")) for i in items if i["kind"] == "piece"][:2] == [("pa2", "L"), ("pa2", None)]
    items, _ = engine.Planner(c, st, D0, 30, played={"pa2": {"both"}}).build()
    assert not any(i.get("hands") for i in items)
    # a song for one hand is never split
    items, _ = engine.Planner(Content.from_json({"skills": SKILLS}, {"contentVersion": "t", "pieces": PIECES}), st, D0, 30).build()
    assert not any(i.get("hands") for i in items)


def test_the_hands_played_come_from_finished_plays(con):
    import json
    con.execute("INSERT INTO devices (id, created_at, last_seen) VALUES ('dev', ?, ?)", (D0.isoformat(),) * 2)
    for n, (hands, mode, done) in enumerate([("R", "play", 1), ("L", "loop", 1), ("both", "play", 0), (None, "play", 1)]):
        con.execute(
            "INSERT INTO attempts (id, device_id, student_id, piece_id, arrangement_id, context, mode, completed, started_at, received_at, "
            "tempo_preset, conditions, conditions_factor, raw_accuracy, accuracy, accuracy_stars, per_phrase_errors, note_errors, "
            "evaluation, raw_events, passes) VALUES (?, 'dev', 's1', ?, ?, 'guided', ?, ?, ?, ?, '100', ?, 1, 1, 1, 5, '[]', '[]', '{}', '[]', '[]')",
            (f"a{n}", "pa2" if hands else "pa1", "pa2" if hands else "pa1", mode, done, D0.isoformat(), D0.isoformat(),
             json.dumps({"hands": hands} if hands else {})))
    from app import song_progress
    song_progress.rebuild(con, {})                    # the songs' records, as the migration fills them (v0.50)
    assert engine.hands_played(con, "s1") == {"pa2": {"R"}, "pa1": {"both"}}


def test_a_planned_one_hand_step_is_practice_and_the_song_passes_with_both_hands(con):
    # v0.40: the step is played as the session asked (no one-hand aid), so it can't pass the skill
    c = two_hand_content()
    learn(con, c, "t.a", D0)
    a = AttemptInfo(piece_id="pa2", day=D0, context="guided", accuracy=0.99, accuracy_stars=5, timing_stars=5,
                    skill_id="t.a", hand_step=True)
    assert engine.record_attempt(con, c, "s1", a)["passed"] == []
    st = engine.load_states(con, c, "s1")["t.a"]
    assert st.status == "current" and st.mastery is None and st.last_piece_id == "pa2"
    both = AttemptInfo(piece_id="pa2", day=D0, context="guided", accuracy=0.99, accuracy_stars=5, timing_stars=5, skill_id="t.a")
    assert engine.record_attempt(con, c, "s1", both)["passed"] == ["t.a"]


def test_a_skill_can_need_a_later_scorers_stars_to_pass(con):
    """v0.50 (§7.7): `passNeeds` names scorers a pass also needs 3 stars from; a scorer the play
    couldn't run (the microphone, keys without touch) isn't held against it."""
    skills = [{**SKILLS[0], "passNeeds": ["dynamics"]}] + SKILLS[1:]
    c = Content.from_json({"skills": skills}, {"contentVersion": "t", "pieces": PIECES})
    assert c.skills["t.a"].pass_needs == ["dynamics"]
    engine.lesson_done(con, c, "s1", "t.a", D0)
    soft = AttemptInfo(piece_id="pa1", day=D0, accuracy=0.95, accuracy_stars=5, timing_stars=5, skill_id="t.a",
                       scorer_stars={"dynamics": 2.0})
    assert engine.record_attempt(con, c, "s1", soft)["passed"] == []
    st = engine.load_states(con, c, "s1")["t.a"]
    assert st.best_scorer_stars == {"dynamics": 2.0}
    loud = AttemptInfo(piece_id="pa1", day=D0, accuracy=0.95, accuracy_stars=5, timing_stars=5, skill_id="t.a",
                       scorer_stars={"dynamics": 3.5})
    assert engine.record_attempt(con, c, "s1", loud)["passed"] == ["t.a"]
    assert engine.load_states(con, c, "s1")["t.a"].best_scorer_stars == {"dynamics": 3.5}
    # no dynamics row in the play (the microphone input): notes alone pass, as before
    engine.lesson_done(con, c, "s1", "t.b", D0)
    skills2 = [s if s["id"] != "t.b" else {**s, "passNeeds": ["dynamics"]} for s in skills]
    c2 = Content.from_json({"skills": skills2}, {"contentVersion": "t", "pieces": PIECES})
    mic = AttemptInfo(piece_id="pb1", day=D0, accuracy=0.95, accuracy_stars=4, timing_stars=4, skill_id="t.b")
    assert engine.record_attempt(con, c2, "s1", mic)["passed"] == ["t.b"]


def test_the_pace_is_skills_passed_per_practice_day_in_four_weeks(con, content):
    """v0.60: the Journey map's estimate of each level's practice days comes from this."""
    master(con, content)                                                  # t.a passed on D0
    for k in range(4):
        engine.add_practice(con, "s1", D0 + timedelta(days=k), 600, True)
    p = engine.pace(con, "s1", D0 + timedelta(days=3))
    assert p == {"practiceDays": 4, "skillsPassed": 1, "perDay": None}   # too few days for a trend yet
    for k in (4, 6, 8, 10):
        engine.add_practice(con, "s1", D0 + timedelta(days=k), 600, True)
    assert engine.pace(con, "s1", D0 + timedelta(days=10))["perDay"] == 1 / 8
    # four weeks on, the pass on D0 is out of the window
    assert engine.pace(con, "s1", D0 + timedelta(days=28))["skillsPassed"] == 0
    assert engine.pace(con, "s1", D0 + timedelta(days=28))["perDay"] is None


def test_a_finished_level_counts_its_practice_days(con):
    """v0.60: the Journey map shows how many practice days a finished level took."""
    skills = [{**s, "level": "L0" if s["id"] in ("t.a", "t.b") else "L1"} for s in SKILLS]
    c = Content.from_json({"skills": skills}, {"contentVersion": "t", "pieces": PIECES})
    for k in (0, 1, 3, 4):
        engine.add_practice(con, "s1", D0 + timedelta(days=k), 600, True)
    learn(con, c, "t.a", D0)
    play(con, c, "pa1", D0, stars=4, acc=0.9)
    assert engine.level_days(con, c, "s1", states(con, c)) == {}          # L0 not finished yet
    learn(con, c, "t.b", D0 + timedelta(days=3))
    play(con, c, "pb1", D0 + timedelta(days=3), stars=4, acc=0.9)
    st = states(con, c)
    assert st["t.b"].passed and engine.level_days(con, c, "s1", st) == {"L0": 3}   # days 0, 1 and 3


def first_new_song(con, content, d=D0):
    """The first New song of the day, its skill's lesson done from the session, as the app does."""
    s = engine.get_session(con, content, "s1", d)
    song = next(i for i in s["items"] if i["reason"] == "New" and i["kind"] == "piece")
    lesson = next(i for i in s["items"] if i["kind"] == "lesson" and i["skillId"] == song["skillId"])
    engine.lesson_done(con, content, "s1", song["skillId"], d, lesson["id"], engine.LESSON_SEC)
    return song


def test_a_quick_learner_clearly_ready_gets_the_next_skill_whole(con, content):
    """v0.61: a skill passed easily, with the session running well short, brings the next skill's
    lesson and its song, once a day."""
    it = first_new_song(con, content)
    play(con, content, it["pieceId"], D0, stars=4.5, acc=0.95, item=it, skill=it["skillId"])
    extra = [i for i in engine.load_session(con, "s1", D0)["items"] if i.get("extra")]
    assert [i["kind"] for i in extra] == ["lesson", "piece"] and extra[0]["skillId"] == extra[1]["skillId"] != it["skillId"]
    # the extra skill passed easily too: no second extra skill today
    engine.lesson_done(con, content, "s1", extra[0]["skillId"], D0, extra[0]["id"], engine.LESSON_SEC)
    play(con, content, extra[1]["pieceId"], D0, stars=4.5, acc=0.95, item=extra[1], skill=extra[1]["skillId"])
    after = engine.load_session(con, "s1", D0)["items"]
    assert sum(1 for i in after if i.get("extra")) == 2 and all(i["done"] for i in after if i.get("extra"))


def test_no_extra_skill_unless_it_is_clearly_needed(con, content):
    it = first_new_song(con, content)
    play(con, content, it["pieceId"], D0, stars=3.5, acc=0.82, item=it, skill=it["skillId"])   # passed, not easily
    assert states(con, content)[it["skillId"]].passed
    assert not any(i.get("extra") for i in engine.load_session(con, "s1", D0)["items"])


def test_no_extra_skill_when_the_session_is_already_full(con, content):
    it = first_new_song(con, content)
    engine.add_practice(con, "s1", D0, 10 * 60, True)                    # 13 of its 15 minutes gone already (with the lesson)
    play(con, content, it["pieceId"], D0, stars=5, acc=0.97, item=it, skill=it["skillId"])
    assert not any(i.get("extra") for i in engine.load_session(con, "s1", D0)["items"])
