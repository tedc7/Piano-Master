"""Server-side maintenance, run inside the API container:

    python -m app.admin reset-pin          # forget the parent PIN; the app then asks for a new one
    python -m app.admin skill-token NAME   # a token for a Claude skill on the dev box (Skill API, arch §10.9)
    python -m app.admin dev-key NAME       # a key for the dev box to read attempts, logs and recordings (§11.1)
    python -m app.admin dev-keys           # the dev keys there are
    python -m app.admin revoke-dev-key NAME
"""
from __future__ import annotations

import sys

from . import db, devkeys, library


def main(argv: list[str]) -> int:
    if argv[:1] in (["dev-key"], ["revoke-dev-key"]) and len(argv) == 2 or argv == ["dev-keys"]:
        db.migrate()
        con = db.connect()
        try:
            if argv[0] == "dev-key":
                print(devkeys.new_key(con, argv[1]))
            elif argv[0] == "revoke-dev-key":
                n = devkeys.revoke(con, argv[1])
                print(f"revoked {n} dev key(s) named {argv[1]}")
                return 0 if n else 1
            else:
                for k in devkeys.keys(con):
                    print(f"{k['name']}  made {k['created']}  last used {k['lastUsed'] or 'never'}")
        finally:
            con.close()
        return 0
    if argv[:1] == ["skill-token"] and len(argv) == 2:
        db.migrate()
        con = db.connect()
        try:
            print(library.new_token(con, argv[1]))
        finally:
            con.close()
        return 0
    if argv[:1] != ["reset-pin"]:
        print(__doc__.strip())
        return 2
    db.migrate()
    con = db.connect()
    try:
        con.execute("UPDATE parent SET pin_hash = NULL, failed_attempts = 0, lockouts = 0, locked_until = NULL WHERE id = 1")
        con.execute("DELETE FROM parent_sessions")
    finally:
        con.close()
    print("Parent PIN cleared: open Parent in the app to choose a new one.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
