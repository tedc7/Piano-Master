"""The session's length starts again at 15 minutes for every student the rule before v0.61 had
lowered (the parent, Dec 5, 2026): it took 2.5 minutes off for every 3 days missed, and a parent
who practised 3 or 4 days a week had come down to the 10-minute minimum. From here the v0.61 rule
(arch §8.6) adjusts it from the student's own pattern. Runs once, with the migration."""
from __future__ import annotations

from pathlib import Path

START = 15.0


def run(con, data: Path) -> None:
    con.execute("UPDATE students SET target_minutes = ? WHERE target_minutes < ?", (START, START))
