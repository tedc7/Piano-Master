"""This install's piano server, for the dev box's Python tools (tools/server.env.example).

The settings come from ~/.config/piano-master/server.env (or $PIANO_CONFIG), never from the repo:
the repo is public. A variable already set in the environment wins. The skill token is beside it,
in ~/.config/piano-master/skill-token (or $PIANO_SKILL_TOKEN), and so is this machine's dev key,
in ~/.config/piano-master/dev-key (or $PIANO_DEV_KEY; tools/dev_key.sh makes it, v0.62).
"""
from __future__ import annotations

import json
import os
import ssl
import urllib.error
import urllib.request
from pathlib import Path

CONFIG = Path(os.environ.get("PIANO_CONFIG", Path.home() / ".config" / "piano-master" / "server.env"))
TOKEN_FILE = Path.home() / ".config" / "piano-master" / "skill-token"
DEV_KEY_FILE = Path.home() / ".config" / "piano-master" / "dev-key"


def setting(name: str) -> str:
    if os.environ.get(name):
        return os.environ[name]
    if CONFIG.exists():
        for line in CONFIG.read_text().splitlines():
            k, sep, v = line.strip().partition("=")
            if sep and k.strip() == name and not k.lstrip().startswith("#"):
                v = v.split(" #")[0].strip().strip("'\"")
                if v:
                    return v
    raise SystemExit(f"{name} isn't set: copy tools/server.env.example to {CONFIG} and fill it in")


def server() -> str:
    """The piano site's address, like https://piano.example.lan (no trailing slash)."""
    return setting("PIANO_SERVER").rstrip("/")


def ssl_context() -> ssl.SSLContext:
    """Verifies the server with its own certificate authority: never skipped."""
    ca = Path(os.path.expanduser(setting("CADDY_ROOT_CA")))
    if not ca.exists():
        raise SystemExit(f"no root certificate at {ca} (CADDY_ROOT_CA): copy the server certificate authority's root there")
    return ssl.create_default_context(cafile=str(ca))


def skill_token() -> str:
    t = os.environ.get("PIANO_SKILL_TOKEN") or (TOKEN_FILE.read_text().strip() if TOKEN_FILE.exists() else "")
    if not t:
        raise SystemExit(f"no skill token: make one in the app (Config > Dev box connection) and save it in {TOKEN_FILE}")
    return t


def dev_key() -> str:
    """This machine's key for reading what the app recorded: attempts with their key presses, the
    client log and the microphone's recordings (api/app/devkeys.py). Not a skill token: it only
    reads those, and the Skill API refuses it."""
    k = os.environ.get("PIANO_DEV_KEY") or (DEV_KEY_FILE.read_text().strip() if DEV_KEY_FILE.exists() else "")
    if not k:
        raise SystemExit(f"no dev key: run tools/dev_key.sh (it makes one on the piano server and saves it in {DEV_KEY_FILE})")
    return k


def api_open(path: str, timeout: float = 30):
    """Open GET <server>/api<path> with this machine's dev key; the caller reads and closes it."""
    req = urllib.request.Request(server() + "/api" + path, headers={"Authorization": f"Bearer {dev_key()}"})
    try:
        return urllib.request.urlopen(req, context=ssl_context(), timeout=timeout)
    except urllib.error.HTTPError as e:
        if e.code == 401:
            raise SystemExit("the piano server refused this machine's dev key: it was revoked, or the server was rebuilt; "
                             "run tools/dev_key.sh for a new one") from None
        raise
    except urllib.error.URLError as e:
        raise SystemExit(cert_failure(e) or f"can't reach {server()}: {e.reason}") from None


def api_get(path: str, timeout: float = 30):
    """The JSON of GET <server>/api<path>, read with this machine's dev key."""
    with api_open(path, timeout) as r:
        return json.load(r)


def cert_failure(e: BaseException) -> str | None:
    """A clear message when a request failed because the server's certificate didn't verify."""
    reason = getattr(e, "reason", e)
    if isinstance(reason, ssl.SSLCertVerificationError):
        return (f"{server()}'s certificate doesn't verify with CADDY_ROOT_CA: a rebuilt server has a new certificate "
                "authority unless its Caddy data was restored; copy its new root to the dev box and every device")
    return None
