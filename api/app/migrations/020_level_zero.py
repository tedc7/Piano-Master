"""The first level is Level 0 (v0.57), our own name for it: the songs in the library and the review
area (their rows, files and index) and the level and unit medals a child has earned, whose ids and
titles carry the level's name. Skill ids (prep-a.*) are unchanged. Safe to run again."""
from __future__ import annotations

import json
from pathlib import Path

OLD, NEW = "Prep A", "Level 0"
NOTE_OLD, NOTE_NEW = f"Curriculum song ({OLD}, ", f"Curriculum song ({NEW}, "


def renamed(v):
    """A piece's JSON with the level renamed wherever it appears (the entry, its info, the notes)."""
    if isinstance(v, dict):
        return {k: (NEW if k == "level" and x == OLD else renamed(x)) for k, x in v.items()}
    if isinstance(v, list):
        return [renamed(x) for x in v]
    if isinstance(v, str) and NOTE_OLD in v:
        return v.replace(NOTE_OLD, NOTE_NEW)
    return v


def run(con, data: Path) -> None:
    for table, key, cols in (("library", "piece_id", ("entry", "info")), ("staged_items", "id", ("info",))):
        for r in con.execute(f"SELECT {key}, {', '.join(cols)} FROM {table}").fetchall():
            for col in cols:
                j = json.loads(r[col]) if r[col] else None
                if j is not None and renamed(j) != j:
                    con.execute(f"UPDATE {table} SET {col} = ? WHERE {key} = ?", (json.dumps(renamed(j)), r[key]))
    for r in con.execute("SELECT student_id, id, kind, title FROM awards WHERE id LIKE ? OR id LIKE ?",
                         (f"level:{OLD}:%", f"unit:{OLD}|%")).fetchall():
        aid = r["id"].replace(f"level:{OLD}:", f"level:{NEW}:", 1).replace(f"unit:{OLD}|", f"unit:{NEW}|", 1)
        title = NEW if r["kind"] == "level" and r["title"] == OLD else r["title"]
        con.execute("DELETE FROM awards WHERE student_id = ? AND id = ? AND EXISTS "
                    "(SELECT 1 FROM awards a WHERE a.student_id = ? AND a.id = ?)", (r["student_id"], r["id"], r["student_id"], aid))
        con.execute("UPDATE awards SET id = ?, title = ? WHERE student_id = ? AND id = ?", (aid, title, r["student_id"], r["id"]))
    for f in [*data.glob("library/*/piece.json"), *data.glob("staging/*/*/piece.json")]:
        p = json.loads(f.read_text())
        if renamed(p) != p:
            f.write_text(json.dumps(renamed(p)))
    if (data / "library" / "index.json").exists():
        from app import library
        library.write_index(con)
