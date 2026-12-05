"""Content build: skill-map validation, the ABC -> notation converter, and constraint checks."""
import build_content as bc
import notation as nt

ABC = """X:1
M:4/4
L:1/4
Q:1/4=100
K:C
!1!C D E F | G2 G2 | A A G2 | F4 |]
w: one two three four five six sev-en eight nine
"""


def skill(sid, seq, prereq=(), pieces=("p1", "p2", "p3"), placeholder=True):
    return {"id": sid, "name": sid, "sequence": seq, "track": "reading", "prerequisites": list(prereq), "pieces": list(pieces)}


def validate(skills, placeholder=True, pieces=("p1", "p2", "p3")):
    maps = [{"map": "basic", "level": "Level 0", "placeholder": placeholder, "skills": skills}]
    return bc.validate_skill_maps(maps, set(pieces))


def test_the_skill_map_is_valid():
    maps = bc.load_skill_maps()
    pieces = {p.stem for p in (bc.CONTENT / "pieces").glob("*.yaml")}
    _, errors, _ = bc.validate_skill_maps(maps, pieces)
    assert errors == []


def test_prerequisites_must_exist_and_come_earlier():
    _, errors, _ = validate([skill("placeholder.a", 20), skill("placeholder.b", 10, ["placeholder.a"]),
                             skill("placeholder.c", 30, ["placeholder.x"])])
    assert any("must have a lower sequence" in e for e in errors)
    assert any("placeholder.x does not exist" in e for e in errors)


def test_ids_and_sequences_are_unique_and_placeholders_are_marked():
    _, errors, _ = validate([skill("placeholder.a", 10), skill("placeholder.a", 10), skill("real.b", 20)])
    assert any("duplicate skill id" in e for e in errors)
    assert any("sequence 10 already used" in e for e in errors)
    assert any("must start with 'placeholder.'" in e for e in errors)


def test_each_skill_needs_two_practice_pieces_that_feature_it_and_need_only_earlier_skills():
    an = {"p1": {"featuredSkills": ["a"], "requiredSkills": ["a"], "beyondMap": []},
          "p2": {"featuredSkills": ["a"], "requiredSkills": ["a"], "beyondMap": []},
          "p3": {"featuredSkills": ["b"], "requiredSkills": ["b"], "beyondMap": []},
          "p4": {"featuredSkills": ["a", "c"], "requiredSkills": ["a", "c"], "beyondMap": []}}
    skills = [{"id": "a", "pieces": ["p1", "p2"], "prerequisites": []},
              {"id": "b", "pieces": ["p3"], "prerequisites": ["a"]},          # one piece
              {"id": "c", "pieces": ["p1"], "prerequisites": ["a"]},          # doesn't feature c
              {"id": "d", "pieces": ["p4"], "prerequisites": ["a"]}]          # features d? no; needs c, a sibling
    errors, _, featuring = bc.coverage(skills, an)
    assert not any(e.startswith("a:") for e in errors) and featuring["a"] == ["p1", "p2", "p4"]
    assert any(e.startswith("b:") and "at least 2" in e for e in errors)
    assert any(e.startswith("c:") and "not this skill" in e for e in errors)
    assert any(e.startswith("d:") and "needs c, which isn't before it" in e for e in errors)
    # the placeholder map only warns
    errors, warnings, _ = bc.coverage([{**skills[1], "placeholder": True}], an)
    assert not errors and any("at least 2" in w for w in warnings)


def test_a_piece_is_a_practice_piece_of_one_skill_only():
    _, errors, _ = validate([skill("placeholder.a", 10, pieces=("p1", "p2")), skill("placeholder.b", 20, pieces=("p2", "p3"))])
    assert any("p2 is already a practice piece of placeholder.a" in e for e in errors)


def test_constraints_that_do_not_parse_are_errors():
    bad = {**skill("placeholder.a", 10), "constraints": {"range": {"R": ["C4", "Z9"]}}}
    _, errors, _ = validate([bad])
    assert any("constraints don't parse" in e for e in errors)


def test_abc_converts_with_fingers_lyrics_and_two_bar_phrases():
    nota, warnings = nt.build_notation(nt.parse_abc(ABC), phrase_bars=2)
    assert not warnings
    assert [n["pitch"] for n in nota["notes"]][:5] == [60, 62, 64, 65, 67]
    assert nota["notes"][0]["finger"] == 1
    assert [ly["text"] for ly in nota["lyrics"]][:3] == ["one", "two", "three"]
    assert [float(p) for p in nota["phrases"]] == [0.0, 8.0]
    assert nota["header"]["tempo"] == 100


def test_repeats_are_passes_not_verses_without_lyrics():
    nota, _ = nt.build_notation(nt.parse_abc("X:1\nM:4/4\nL:1/4\nQ:1/2=60\nK:C\n|: C D E F :| G4 |]\n"))
    assert [(p["verse"], p["pass"]) for p in nota["playbackOrder"]] == [(1, 1), (1, 2), (1, 1)]
    assert nota["header"]["tempo"] == 120          # a half-note beat: 60 halves = 120 quarters a minute


def test_a_tie_on_one_chord_note_ties_only_that_note():
    nota, _ = nt.build_notation(nt.parse_abc("X:1\nM:4/4\nL:1/4\nK:C\n[C-E]2 C2 |]\n"))
    tied = {n["pitch"]: bool(n.get("tieToNext")) for n in nota["notes"] if n["start"] == 0}
    assert tied == {60: True, 64: False}


def test_triplets_graces_hands_and_clef_changes():
    abc = """X:1
M:4/4
L:1/8
Q:1/4=90
K:C
%%score {RH LH}
V:RH clef=treble
V:LH clef=bass
[V:RH] (3CDE F2 {g}A2 "_L"B2 | c8 |]
[V:LH] C,8 | [K:clef=treble] c8 |]
"""
    nota, warnings = nt.build_notation(nt.parse_abc(abc))
    rh = [n for n in nota["notes"] if n["staff"] == 0]
    assert [float(n["duration"]) for n in rh[:3]] == [1 / 3] * 3 and rh[0]["tuplet"] == [3, 2]
    assert [n["pitch"] for n in nota["notes"] if n["hand"] == "L" and n["staff"] == 0] == [71]   # B4 by the left hand
    assert [(g["pitch"], float(g["start"])) for g in nota["graces"]] == [(79, 2.0)]
    assert all(n["pitch"] != 79 for n in nota["notes"])                                          # never scored
    assert nota["measures"][1]["clefs"] == {1: "treble"} and "clefs" not in nota["measures"][0]


def test_the_tune_passes_to_a_left_hand_with_words():
    # as beginner books do it: the right hand sings a phrase, then the left hand carries the tune and its words
    abc = ("X:1\nM:4/4\nL:1/4\n%%score {RH LH}\nK:C\nV:RH clef=treble\nV:LH clef=bass\n"
           "[V:RH] C D E2 | z4 | E4 |]\nw: I sing high,\n[V:LH] z4 | C B, A,2 | C4 |]\nw: you sing low, hum\n")
    nota, _ = nt.build_notation(nt.parse_abc(abc))
    mel = [(n["pitch"], n["hand"]) for n in nota["notes"] if n.get("isMelody")]
    assert mel == [(60, "R"), (62, "R"), (64, "R"), (60, "L"), (59, "L"), (57, "L"), (64, "R")]
    words = [ly["text"] for ly in sorted(nota["lyrics"], key=lambda ly: nota["notes"][ly["note"]]["start"])]
    assert words == ["I", "sing", "high,", "you", "sing", "low,"]      # "hum" is under a held right-hand note


def test_chord_symbols_come_from_the_hand_that_plays():
    # Twinkle Twinkle shares the tune between the hands; the left hand's chord symbols were dropped,
    # and the backing stopped in its bars
    abc = ("X:1\nM:4/4\nL:1/4\n%%score {RH LH}\nK:C\nV:RH clef=treble\nV:LH clef=bass\n"
           "[V:RH] \"C\"E E \"G\"D2 | z4 |]\n[V:LH] \"F\"C,4 | \"D\"A, A, \"G\"G,2 |]\n")
    nota, _ = nt.build_notation(nt.parse_abc(abc))
    assert [(c["beat"], c["symbol"]) for c in nota["chordSymbols"]] == [(0, "C"), (2, "G"), (4, "D"), (6, "G")]
    # and never as grace notes: music21 reads a chord symbol as a chord of no length (v0.51: every song
    # with chord symbols drew each chord's notes as a grace-note cluster before its note)
    assert nota["graces"] == []


def test_a_letters_piece_is_marked_in_the_header():
    meta = {"title": "t", "hands": "R", "letters": True, "abc": "X:1\nM:4/4\nL:1/4\nK:C\nC D E2 |]\n"}
    nota, _, _ = bc.build_piece("t", meta)
    assert nota["header"]["letters"] is True
    assert "letters" not in bc.build_piece("t", {**meta, "letters": False})[0]["header"]


MARKS_ABC = """X:1
M:4/4
L:1/4
Q:1/4=100
K:C
(!1!C D E F) | .G .G !>!G2 | .[CE] z (E | C4) |]
"""


def test_level_one_marks_staccato_accents_slurs_and_written_fingers():
    """v0.58: staccato dots, accents, slurs and the finger numbers the file writes reach the notation."""
    nota, _ = nt.build_notation(nt.parse_abc(MARKS_ABC))
    notes = nota["notes"]
    assert notes[0]["finger"] == 1 and notes[0]["fingerWritten"] and not notes[1].get("fingerWritten")
    assert [bool(n.get("staccato")) for n in notes[4:8]] == [True, True, False, True]
    assert notes[6]["accent"] and not notes[5].get("accent")
    assert [(notes[x["from"]]["pitch"], notes[x["to"]]["pitch"]) for x in nota["slurs"]] == [(60, 65), (64, 60)]


def test_level_zero_songs_keep_their_notation():
    """Without `marks` (a Level 0 song) the notation is exactly as before v0.58, so its version holds."""
    nota, _ = nt.build_notation(nt.parse_abc(MARKS_ABC), marks=False)
    assert "slurs" not in nota
    assert not any(k in n for n in nota["notes"] for k in ("staccato", "accent", "fingerWritten"))


def test_pedal_words_and_dynamics_from_the_header():
    """v0.58: `pedal` spans, `marks` words and a dynamic from the middle of a bar, as written beats."""
    nota, _ = nt.build_notation(nt.parse_abc(ABC))
    bc.add_pedal(nota, [[1, 2], ["3:3", 4]])
    assert nota["pedal"] == [{"start": 0.0, "end": 8.0}, {"start": 10.0, "end": 16.0}]
    bc.add_marks(nota, {4: "rit."})
    assert nota["marks"] == [{"beat": 12.0, "text": "rit."}]
    bc.add_dynamics(nota, {1: "p", "4:3": "ff"})
    assert [d["beat"] for d in nota["dynamics"]] == [0.0, 14.0]
    assert nota["notes"][-1]["velocity"] == bc.DYNAMIC_VELOCITY["p"]          # F4 starts bar 4, before the ff
    for bad in ([[2, 1]], [[1, 9]], [[1]]):
        try:
            bc.add_pedal(nota, bad)
            raise AssertionError(f"{bad} accepted")
        except bc.ContentError:
            pass


def test_words_with_more_syllables_than_notes_are_reported():
    """Dec 4, 2026: a syllable past the last note of its line is dropped by the ABC reader, never
    shown or sung (Bouncing Ball's "park"); the build says so."""
    head = "X:1\nM:4/4\nL:1/4\nK:C\n"
    assert bc.written_syllables(head + "C D E F |]\nw: Up we go, * home~a-gain_ |\n") == 5
    _, warnings = bc.full_notation({"abc": head + "C D E F | G4 |]\nw: Climb-ing up the hill.\n"})
    assert not any("reach a note" in w for w in warnings)
    _, warnings = bc.full_notation({"abc": head + "C D E F | G4 |]\nw: Climb-ing up the hill, home.\n"})
    assert any("6 syllables but only 5 reach a note" in w for w in warnings)


def test_a_syllable_on_a_held_tied_note_is_reported():
    """Dec 4, 2026: a w: line gives the held half of a tie a syllable unless `_` holds the one
    before (Row Your Boat's "mer-" sung a bar early); the build says so."""
    head = "X:1\nM:3/4\nL:1/4\nK:C\n"
    _, warnings = bc.full_notation({"abc": head + "G3- | G3 | c c c |]\nw: stream, mer-ri-ly\n"})
    assert any("held half of a tied note (bar 2)" in w for w in warnings)
    _, warnings = bc.full_notation({"abc": head + "G3- | G3 | c c c |]\nw: stream,_ mer-ri-ly\n"})
    assert not any("tied note" in w for w in warnings)
