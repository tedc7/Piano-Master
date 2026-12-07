"""Fetch the microphone recordings sent from Config > Piano check (arch §4 "Microphone input",
v0.38), for tuning the note detector to a real keyboard and device.

    tools/.venv/bin/python tools/mic_recording.py              # list the recordings on the server
    tools/.venv/bin/python tools/mic_recording.py <id> [dir]   # write <dir>/<id>.wav, <id>.out.wav and <id>.json

Each recording is on the piano server as 5-second parts of 16-bit audio, one file a part (v0.62;
until then entries in the client log), read with this machine's dev key (tools/dev_key.sh). The
first part also has the keys the app heard (ms from the start), what the browser applied to the
microphone, and where it was made (the piano check, or a song on the Play screen). Recordings since
v0.43 also have what the app played meanwhile (<id>.out.wav), which the detector compares with
what it hears. The server keeps them 90 days. Written to tests-output/mic/ unless a folder is given.
tools/mic_replay.ts then replays one through the detector and scores it against the keys played.
"""
from __future__ import annotations

import base64
import json
import sys
import wave
from pathlib import Path

from server_config import api_get

OUT = Path(__file__).resolve().parent.parent / "tests-output" / "mic"


def recordings() -> list[dict]:
    """Every recording on the server, oldest first: id, time, parts (of how many), keys heard."""
    return api_get("/recordings")["recordings"]


def parts_of(rec: dict) -> list[dict]:
    return [api_get(f"/recordings/{rec['id']}/parts/{k}", timeout=60) for k in range(rec["parts"])]


def main() -> int:
    found = recordings()
    if len(sys.argv) < 2:
        for r in found:
            print(f"{r['id']}  {(r['time'] or '')[:19]}  {r['have']}/{r['parts']} parts  "
                  f"{r['keysHeard']} keys heard  voice processing {r['settings'].get('voiceProcessing')}")
        return 0
    rec = next((r for r in found if r["id"].startswith(sys.argv[1])), None)
    if not rec:
        raise SystemExit(f"no recording {sys.argv[1]}")
    if rec["have"] != rec["parts"]:
        raise SystemExit(f"recording {rec['id']} has {rec['have']} of {rec['parts']} parts")
    rid, parts = rec["id"], parts_of(rec)
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else OUT
    out.mkdir(parents=True, exist_ok=True)
    for name, field in ((f"{rid}.wav", "pcm16"), (f"{rid}.out.wav", "out16")):
        if not parts[0].get(field):
            continue
        with wave.open(str(out / name), "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(int(parts[0]["rate"]))
            for p in parts:
                w.writeframes(base64.b64decode(p.get(field) or ""))
    (out / f"{rid}.json").write_text(json.dumps({"rate": parts[0]["rate"], "time": parts[0]["time"], "keys": parts[0].get("keys", []),
                                                  "settings": parts[0].get("settings", {}), "context": parts[0].get("context")}, indent=1))
    print(f"wrote {out / rid}.wav" + (" and .out.wav" if parts[0].get("out16") else "") + " and .json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
