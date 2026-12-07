"""The microphone's recordings (arch §4 "Tuning to a real keyboard", v0.38; files since v0.62).

"Record and send" (the piano check, and the Play screen's settings sheet, in parent mode) sends
60 seconds of what the microphone heard and what the app played meanwhile, in 5-second parts, for
tuning the note detector on the dev box (tools/mic_recording.py, tools/mic_replay.ts). Until v0.62
the parts went into the client log: sound from the family's room in a table any device could
read, carried by every database backup. Now each part is a file,
<data>/recordings/<id>/<part>.json, as the app sent it with the time it arrived. Only the parent's
session can send one, and only that or a dev key (devkeys.py) can read one. They're kept 90 days
and at most MAX_KEPT of them, and they aren't part of the backup: they're working material.
"""
from __future__ import annotations

import json
import re
import shutil
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, ConfigDict, Field

from . import db, library
from .devkeys import require_reader
from .parent import require_parent

router = APIRouter()

ID = r"^[0-9A-Za-z-]{8,64}$"
KEEP_DAYS = 90
MAX_KEPT = 200
MAX_PARTS = 60                      # 5 minutes in 5-second parts; the app sends 12


def folder() -> Path:
    return db.data_dir() / "recordings"


class PartIn(BaseModel):
    """One part as the app makes it (client/src/lib/micRecording.svelte.ts); the first also has the
    keys heard, the microphone's settings and where it was made."""
    model_config = ConfigDict(extra="allow")
    parts: int = Field(ge=1, le=MAX_PARTS)
    rate: float = Field(gt=0, le=192000)
    pcm16: str
    out16: str | None = None


def prune() -> None:
    """Recordings older than KEEP_DAYS go, and the oldest beyond MAX_KEPT."""
    d = folder()
    if not d.exists():
        return
    found = sorted((p for p in d.iterdir() if p.is_dir()), key=lambda p: p.stat().st_mtime, reverse=True)
    cutoff = time.time() - KEEP_DAYS * 86400
    for i, p in enumerate(found):
        if i >= MAX_KEPT or p.stat().st_mtime < cutoff:
            shutil.rmtree(p, ignore_errors=True)


def part_files(d: Path) -> list[Path]:
    return sorted((p for p in d.glob("*.json") if p.stem.isdigit()), key=lambda p: int(p.stem))


@router.put("/api/recordings/{rec_id}/parts/{part}", status_code=201, dependencies=[Depends(require_parent)])
def put_part(rec_id: str, part: int, body: PartIn):
    library.need_song_tools()               # recordings are for a dev box's tools; without one nothing reads them
    if not re.match(ID, rec_id) or not 0 <= part < body.parts:
        raise HTTPException(422, "bad recording id or part")
    d = folder() / rec_id
    if part == 0:
        prune()
    d.mkdir(parents=True, exist_ok=True)
    tmp = d / f"{part}.json.part"
    tmp.write_text(json.dumps({**body.model_dump(), "id": rec_id, "part": part,
                               "time": datetime.now(timezone.utc).isoformat(timespec="milliseconds")}))
    tmp.replace(d / f"{part}.json")
    return {"ok": True, "part": part}


@router.get("/api/recordings", dependencies=[Depends(require_reader)])
def list_recordings():
    """Every recording, oldest first: its parts so far, and from its first part the keys heard and
    the microphone's settings."""
    out: list[dict[str, Any]] = []
    d = folder()
    for p in (sorted(d.iterdir()) if d.exists() else []):
        files = part_files(p) if p.is_dir() else []
        if not files:
            continue
        try:
            first = json.loads(files[0].read_text())
        except ValueError:
            continue
        head = first if int(files[0].stem) == 0 else {}
        out.append({"id": p.name, "time": first.get("time"), "parts": first.get("parts"), "have": len(files),
                    "rate": first.get("rate"), "keysHeard": sum(1 for k in head.get("keys") or [] if k.get("type") == "on"),
                    "settings": head.get("settings") or {}, "context": head.get("context")})
    return {"recordings": sorted(out, key=lambda r: r["time"] or "")}


@router.get("/api/recordings/{rec_id}/parts/{part}", dependencies=[Depends(require_reader)])
def get_part(rec_id: str, part: int):
    f = folder() / rec_id / f"{part}.json"
    if not re.match(ID, rec_id) or part < 0 or not f.exists():
        raise HTTPException(404, "no such recording part")
    return FileResponse(f, media_type="application/json")
