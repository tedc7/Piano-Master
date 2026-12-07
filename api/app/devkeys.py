"""Dev keys (arch §11.1, v0.62): the dev box's own key for reading what the app recorded.

Attempts with every key press, the client log and the microphone's recordings are for tuning and
troubleshooting. Until v0.62 any device on the home network could read them. Now they need the
parent's session (the app's own pages) or a dev key (the dev box's tools: tools/server_config.py
sends it as `Authorization: Bearer pmdk_...`).

A dev key only reads those. It can't change anything, approve a song or act as the parent, and it
is not a skill token (the Skill API refuses it). It's made on the piano server itself, so only
someone who can log in to the server can have one:

    python -m app.admin dev-key NAME       # prints the key once; only its hash is kept
    python -m app.admin dev-keys           # the keys there are, and when each was last used
    python -m app.admin revoke-dev-key NAME
"""
from __future__ import annotations

import hashlib
import secrets
from datetime import datetime, timezone

from fastapi import Header, HTTPException

from . import db, parent

PREFIX = "pmdk_"


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def new_key(con, name: str) -> str:
    key = PREFIX + secrets.token_urlsafe(32)
    con.execute("INSERT INTO dev_keys (token_hash, name, created_at) VALUES (?, ?, ?)", (token_hash(key), name, now()))
    return key


def keys(con) -> list[dict]:
    return [{"name": r["name"], "created": r["created_at"], "lastUsed": r["last_used"]}
            for r in con.execute("SELECT name, created_at, last_used FROM dev_keys ORDER BY created_at")]


def revoke(con, name: str) -> int:
    return con.execute("DELETE FROM dev_keys WHERE name = ?", (name,)).rowcount


def key_ok(con, authorization: str | None) -> bool:
    token = (authorization or "").removeprefix("Bearer ").strip()
    if not token.startswith(PREFIX):
        return False
    th = token_hash(token)
    if not con.execute("SELECT 1 FROM dev_keys WHERE token_hash = ?", (th,)).fetchone():
        return False
    con.execute("UPDATE dev_keys SET last_used = ? WHERE token_hash = ?", (now(), th))
    return True


def require_reader(x_parent_token: str | None = Header(default=None), authorization: str | None = Header(default=None)) -> None:
    """Dependency for the routes that read what was recorded: the parent's session, or a dev key."""
    con = db.connect()
    try:
        if not (parent.session_ok(con, x_parent_token) or key_ok(con, authorization)):
            raise HTTPException(401, "parent login or a dev key is needed (python -m app.admin dev-key NAME on the piano server)")
    finally:
        con.close()
