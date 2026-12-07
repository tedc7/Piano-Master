"""App API: health, devices, attempts (idempotent for the outbox), logs, and migrations."""
import json
import uuid

from app import db, main

from conftest import attempt


def test_health_reports_the_schema(client):
    r = client.get("/api/health")
    assert r.status_code == 200 and r.json()["ok"] is True
    assert r.json()["schema"] == db.migrations()[-1][0]


def test_device_register_and_refresh(client):
    d = str(uuid.uuid4())
    r = client.put(f"/api/devices/{d}", json={"userAgent": "iPad", "clientVersion": "0.2.0"})
    assert r.status_code == 200 and r.json()["userAgent"] == "iPad"
    r = client.put(f"/api/devices/{d}", json={})
    assert r.json()["userAgent"] == "iPad"
    assert client.put("/api/devices/not a uuid", json={}).status_code in (404, 422)


def test_attempt_is_stored_once_and_read_back(client, dev):
    a = attempt()
    r = client.post("/api/attempts", json=a)
    assert r.status_code == 201 and r.json()["stored"] is True
    r = client.post("/api/attempts", json=a)                 # an outbox resend
    assert r.status_code == 200 and r.json()["stored"] is False
    full = client.get(f"/api/attempts/{a['id']}", headers=dev).json()
    assert full["rawEvents"] == a["rawEvents"] and full["tempoPreset"] == "75" and full["accuracyStars"] == 3.0
    assert full["arrangementId"] == "twinkle-twinkle" and full["tricky"] == {"phrase": 1, "bars": [3, 4]}
    lst = client.get("/api/attempts", params={"piece_id": "twinkle-twinkle"}, headers=dev).json()["attempts"]
    assert [x["id"] for x in lst] == [a["id"]] and "rawEvents" not in lst[0]


def test_bad_attempts_are_rejected(client, dev):
    assert client.post("/api/attempts", json=attempt(pieceId="../etc")).status_code == 422
    bad = attempt()
    bad["conditions"]["tempoPreset"] = "60"
    assert client.post("/api/attempts", json=bad).status_code == 422
    assert client.get("/api/attempts/nope", headers=dev).status_code == 404


def test_logs_are_stored_and_listed(client, dev):
    r = client.post("/api/logs", json={"deviceId": str(uuid.uuid4()), "entries": [
        {"time": "2026-09-28T10:00:00Z", "level": "error", "message": "audio start failed", "context": {"state": "suspended"}},
        {"time": "2026-09-28T10:00:01Z", "level": "info", "message": "MIDI connected"}]})
    assert r.status_code == 201 and r.json()["stored"] == 2
    logs = client.get("/api/logs", params={"level": "error"}, headers=dev).json()["logs"]
    assert [x["message"] for x in logs] == ["audio start failed"]


def test_migrations_are_idempotent(tmp_path):
    path = str(tmp_path / "x.db")
    v = db.migrate(path)
    assert db.migrate(path) == v
    con = db.connect(path)
    assert con.execute("PRAGMA journal_mode").fetchone()[0] == "wal"


def test_index_page_says_what_the_api_holds_and_lists_nothing_private(client):
    a = attempt()
    client.post("/api/attempts", json=a)
    r = client.get("/api/")
    assert r.status_code == 200 and r.headers["content-type"].startswith("text/html")
    assert "Piano App API" in r.text and "1 attempts" in r.text
    assert "twinkle-twinkle" not in r.text and a["id"] not in r.text      # what was played is not for everyone (v0.62)


def test_what_was_recorded_needs_the_parent_or_a_dev_key(client, parent, dev):
    """v0.62 (arch §11.1): attempts and the client log were open to any device on the home network."""
    a = attempt()
    client.post("/api/attempts", json=a)
    client.post("/api/logs", json={"entries": [{"time": "2026-12-06T10:00:00Z", "level": "error", "message": "x"}]})
    for path in ("/api/attempts", f"/api/attempts/{a['id']}", "/api/logs", "/api/recordings"):
        assert client.get(path).status_code == 401, path
        assert client.get(path, headers={"Authorization": "Bearer pmdk_made-up"}).status_code == 401, path
        assert client.get(path, headers=parent).status_code == 200, path
        assert client.get(path, headers=dev).status_code == 200, path
    # a dev key only reads: it is no parent session and no skill token
    assert client.post("/api/students", json={"name": "Ann", "avatar": "🎹"}, headers=dev).status_code == 401
    assert client.get("/api/skill/library", headers=dev).status_code == 401
    # a skill token doesn't read them either (arch §10.9: no token reads student progress)
    token = client.post("/api/skill-tokens", json={"name": "skills"}, headers=parent).json()["token"]
    assert client.get("/api/attempts", headers={"Authorization": f"Bearer {token}"}).status_code == 401
    # the interactive docs, which load a script from the internet, aren't served
    assert client.get("/api/docs").status_code == 404 and client.get("/api/openapi.json").status_code == 404


def test_dev_keys_are_made_listed_and_revoked_on_the_server(client, tmp_path, capsys):
    from app import admin
    assert admin.main(["dev-key", "dev box"]) == 0
    key = capsys.readouterr().out.strip()
    assert key.startswith("pmdk_")
    h = {"Authorization": f"Bearer {key}"}
    assert client.get("/api/logs", headers=h).status_code == 200
    assert admin.main(["dev-keys"]) == 0 and "dev box" in capsys.readouterr().out
    con = db.connect()
    assert key not in str(con.execute("SELECT * FROM dev_keys").fetchall()[0][:])       # only its hash is kept
    con.close()
    assert admin.main(["revoke-dev-key", "dev box"]) == 0
    assert client.get("/api/logs", headers=h).status_code == 401
    assert admin.main(["revoke-dev-key", "dev box"]) == 1


def test_key_presses_are_stored_compressed_and_read_back_whole(client, dev):
    """v0.62: an attempt's raw events, the bulk of the database, are kept compressed."""
    events = [{"t": 1000.5 + 250 * i, "type": "on" if i % 2 == 0 else "off", "pitch": 60 + i % 12, "velocity": 80,
               "beat": i / 2, "pass": 0} for i in range(400)]
    a = attempt(rawEvents=events)
    client.post("/api/attempts", json=a)
    con = db.connect()
    kind, size = con.execute("SELECT typeof(raw_events), length(raw_events) FROM attempts WHERE id = ?", (a["id"],)).fetchone()
    con.close()
    assert kind == "blob" and size < len(json.dumps(events)) / 4
    assert client.get(f"/api/attempts/{a['id']}", headers=dev).json()["rawEvents"] == events


def test_a_database_with_data_is_copied_before_it_is_migrated(tmp_path, monkeypatch):
    """v0.62 (arch §11.2): migrations are one-way; the copy is the way back."""
    import sqlite3
    path = str(tmp_path / "x.db")
    newest = db.migrations()[-1][0]
    assert db.migrate(path) == newest
    assert not (tmp_path / "snapshots").exists()                 # a new database: nothing to copy
    con = db.connect(path)
    con.execute("INSERT INTO devices (id, created_at, last_seen) VALUES ('d1', 'x', 'x')")
    con.close()
    assert db.migrate(path) == newest and not (tmp_path / "snapshots").exists()      # nothing to apply: no copy
    # a new migration arrives with a deploy
    real = db.migrations
    extra = tmp_path / "999_more.sql"
    extra.write_text("ALTER TABLE devices ADD COLUMN extra TEXT;")
    monkeypatch.setattr(db, "migrations", lambda: [*real(), (999, extra)])
    assert db.migrate(path) == 999
    copies = list((tmp_path / "snapshots").glob("piano-schema*.db"))
    assert len(copies) == 1 and f"schema{newest:03d}" in copies[0].name
    old = sqlite3.connect(copies[0])
    assert old.execute("PRAGMA user_version").fetchone()[0] == newest            # as it was before
    assert old.execute("SELECT id FROM devices").fetchall() == [("d1",)]
    assert "extra" not in [r[1] for r in old.execute("PRAGMA table_info(devices)")]
    old.close()
    # only the newest few are kept
    for n in range(1000, 1000 + db.SNAPSHOTS_KEPT + 2):
        f = tmp_path / f"{n}_more.sql"
        f.write_text(f"CREATE TABLE t{n} (x);")
        monkeypatch.setattr(db, "migrations", lambda n=n, f=f: [*real(), (999, extra), *[(k, tmp_path / f"{k}_more.sql") for k in range(1000, n + 1)]])
        db.migrate(path)
    assert len(list((tmp_path / "snapshots").glob("piano-schema*.db"))) == db.SNAPSHOTS_KEPT


def test_a_failed_copy_stops_the_migration(tmp_path, monkeypatch):
    path = str(tmp_path / "x.db")
    newest = db.migrate(path)
    extra = tmp_path / "999_more.sql"
    extra.write_text("CREATE TABLE more (x);")
    real = db.migrations
    monkeypatch.setattr(db, "migrations", lambda: [*real(), (999, extra)])
    (tmp_path / "snapshots").write_text("in the way")            # the copy can't be made
    try:
        db.migrate(path)
        assert False, "migrated without a copy"
    except OSError:
        pass
    con = db.connect(path)
    assert con.execute("PRAGMA user_version").fetchone()[0] == newest
    con.close()


def test_old_key_presses_and_recordings_are_moved_by_the_migration(tmp_path):
    """Migration 024: attempts stored before v0.62 are compressed, and the microphone recordings
    leave the client log for files."""
    import importlib.util
    path = str(tmp_path / "x.db")
    db.migrate(path)
    con = db.connect(path)
    con.execute("INSERT INTO devices (id, created_at, last_seen) VALUES ('d1', 'x', 'x')")
    raw = json.dumps([{"t": 1, "type": "on", "pitch": 60}] * 50)
    con.execute("INSERT INTO attempts (id, device_id, piece_id, arrangement_id, context, mode, completed, started_at, received_at, "
                "tempo_preset, conditions, conditions_factor, raw_accuracy, accuracy, accuracy_stars, per_phrase_errors, note_errors, "
                "evaluation, raw_events, passes) VALUES ('a1', 'd1', 'p', 'p', 'free', 'play', 1, 'x', 'x', '100', '{}', 1, 1, 1, 5, "
                "'[]', '[]', '{}', ?, '[]')", (raw,))
    for part in (0, 1):
        con.execute("INSERT INTO client_logs (time, received_at, level, message, context) VALUES ('2026-11-01T10:00:00Z', 'x', 'info', "
                    "'mic recording', ?)", (json.dumps({"id": "rec-0001", "part": part, "parts": 2, "rate": 24000, "pcm16": "AAAA"}),))
    con.execute("INSERT INTO client_logs (time, received_at, level, message) VALUES ('t', 'x', 'info', 'MIDI connected')")
    spec = importlib.util.spec_from_file_location("m024", db.MIGRATIONS / "024_raw_events_recordings.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    for _ in range(2):                                           # safe to run again
        mod.run(con, tmp_path)
    assert con.execute("SELECT typeof(raw_events) FROM attempts").fetchone()[0] == "blob"
    assert main.unpack(con.execute("SELECT raw_events FROM attempts").fetchone()[0]) == json.loads(raw)
    assert [r[0] for r in con.execute("SELECT message FROM client_logs")] == ["MIDI connected"]
    part = json.loads((tmp_path / "recordings" / "rec-0001" / "1.json").read_text())
    assert part["pcm16"] == "AAAA" and part["time"] == "2026-11-01T10:00:00Z" and (tmp_path / "recordings" / "rec-0001" / "0.json").exists()
    con.close()


def test_recordings_are_files_only_the_parent_sends_and_the_dev_box_reads(client, parent, dev, tmp_path):
    """v0.62 (arch §4): the microphone's recordings are sound from the family's room."""
    part = {"parts": 2, "rate": 24000, "pcm16": "AAAA", "out16": "BBBB"}
    first = {**part, "keys": [{"t": 10, "type": "on", "pitch": 60}, {"t": 300, "type": "off", "pitch": 60}],
             "settings": {"voiceProcessing": True}, "context": {"where": "piano check"}}
    rid = "0b9f3c1e-aaaa-4bbb-8ccc-1234567890ab"
    assert client.put(f"/api/recordings/{rid}/parts/0", json=first).status_code == 401          # not without the parent
    assert client.put(f"/api/recordings/{rid}/parts/0", json=first, headers=dev).status_code == 401
    assert client.put(f"/api/recordings/{rid}/parts/0", json=first, headers=parent).status_code == 201
    assert client.put(f"/api/recordings/{rid}/parts/1", json=part, headers=parent).status_code == 201
    assert client.put(f"/api/recordings/{rid}/parts/2", json=part, headers=parent).status_code == 422
    assert client.put("/api/recordings/..%2Fx/parts/0", json=part, headers=parent).status_code in (404, 422)
    assert (tmp_path / "recordings" / rid / "1.json").exists()
    lst = client.get("/api/recordings", headers=dev).json()["recordings"]
    assert [(r["id"], r["have"], r["parts"], r["keysHeard"], r["settings"]) for r in lst] == [(rid, 2, 2, 1, {"voiceProcessing": True})]
    got = client.get(f"/api/recordings/{rid}/parts/1", headers=dev).json()
    assert got["pcm16"] == "AAAA" and got["out16"] == "BBBB" and got["part"] == 1
    assert client.get(f"/api/recordings/{rid}/parts/1").status_code == 401
    assert client.get(f"/api/recordings/{rid}/parts/7", headers=dev).status_code == 404
    con = db.connect()
    assert con.execute("SELECT COUNT(*) FROM client_logs").fetchone()[0] == 0                    # nothing of it in the log
    con.close()


def test_old_recordings_are_removed(client, parent, tmp_path):
    import os, time
    from app import recordings
    part = {"parts": 1, "rate": 24000, "pcm16": "AAAA"}
    assert client.put("/api/recordings/old-recording/parts/0", json=part, headers=parent).status_code == 201
    old = time.time() - (recordings.KEEP_DAYS + 1) * 86400
    os.utime(tmp_path / "recordings" / "old-recording", (old, old))
    assert client.put("/api/recordings/new-recording/parts/0", json=part, headers=parent).status_code == 201
    assert sorted(p.name for p in (tmp_path / "recordings").iterdir()) == ["new-recording"]
