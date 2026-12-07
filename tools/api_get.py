"""Read from the piano server's App API with this machine's dev key (arch §11.1, v0.62).

    tools/.venv/bin/python tools/api_get.py /attempts?limit=10            # recent plays
    tools/.venv/bin/python tools/api_get.py "/attempts?student_id=<id>"
    tools/.venv/bin/python tools/api_get.py /attempts/<id>               # one play, with every key press
    tools/.venv/bin/python tools/api_get.py "/logs?level=error&limit=20" # the client log
    tools/.venv/bin/python tools/api_get.py /recordings                  # the microphone's recordings
    tools/.venv/bin/python tools/api_get.py /health                      # anything else the API serves

What was recorded is no longer open to every device on the home network: it needs the parent's
session, or a dev key. tools/dev_key.sh makes this machine's key and saves it beside server.env.
Prints the JSON, indented.
"""
from __future__ import annotations

import json
import sys

import server_config as sc


def main(argv: list[str]) -> int:
    if len(argv) != 2 or not argv[1].startswith("/"):
        print(__doc__.strip(), file=sys.stderr)
        return 2
    print(json.dumps(sc.api_get(argv[1]), indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
