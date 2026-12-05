"""The session's length (v0.61, arch §8.6): each practice day keeps the stars of its last two Today's
Practice tries (a JSON list), so the length can tell a student tiring, or finding the work too
hard by the end. A column already there is left alone."""
from __future__ import annotations

from pathlib import Path


def run(con, data: Path) -> None:
    have = {r["name"] for r in con.execute("PRAGMA table_info(practice_days)")}
    if "end_stars" not in have:
        con.execute("ALTER TABLE practice_days ADD COLUMN end_stars TEXT")
