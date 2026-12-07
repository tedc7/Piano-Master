"""What made the database grow (v0.62, arch §5, §11.2):

- every attempt's key presses (`raw_events`) are kept compressed (zlib; about a tenth the size).
  They're read only when one attempt is opened, for a fixture or a closer look; nothing is lost.
- the microphone's "Record and send" recordings leave the client log for files under
  <data>/recordings/<id>/<part>.json (recordings.py), which the database's backups don't carry.

Safe to run again: a row already compressed is left alone, and a recording's file is rewritten
with the same contents."""
from __future__ import annotations

import json
import zlib
from pathlib import Path


def run(con, data: Path) -> None:
    for r in con.execute("SELECT id, raw_events FROM attempts WHERE typeof(raw_events) = 'text'").fetchall():
        con.execute("UPDATE attempts SET raw_events = ? WHERE id = ?", (zlib.compress(r["raw_events"].encode(), 6), r["id"]))
    moved = []
    for r in con.execute("SELECT id, time, context FROM client_logs WHERE message = 'mic recording'").fetchall():
        try:
            c = json.loads(r["context"] or "null")
            rid, part = str(c["id"]), int(c["part"])
        except (ValueError, KeyError, TypeError):
            continue                                   # not a recording's part: stays in the log
        if not rid.replace("-", "").isalnum() or part < 0:
            continue
        d = data / "recordings" / rid
        d.mkdir(parents=True, exist_ok=True)
        (d / f"{part}.json").write_text(json.dumps({**c, "time": r["time"]}))
        moved.append((r["id"],))
    con.executemany("DELETE FROM client_logs WHERE id = ?", moved)
