"""This build's version (arch §11.5, v0.62): the architecture's version and the git commit.

    tools/build_version.py          # prints e.g. 0.62+1a2b3c4 (".dirty" with uncommitted changes)
    tools/build_version.py --api    # also writes api/app/build.json, which the API reads

tools/deploy.sh runs it once, so the app (client/vite.config.ts takes PIANO_BUILD_VERSION) and the
API of one deploy say the same version; every attempt records the app's, and /api/health the API's.
Until v0.62 both were typed by hand and had stopped at 0.5.0 and 0.6.0.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def version() -> str:
    m = re.search(r"^\*\*Version ([0-9.]+)\*\*", (ROOT / "docs" / "architecture.md").read_text(), re.M)
    arch = m.group(1) if m else "0"

    def git(*args: str) -> str:
        return subprocess.run(["git", *args], cwd=ROOT, check=True, capture_output=True, text=True).stdout.strip()
    try:
        return f"{arch}+{git('rev-parse', '--short=7', 'HEAD')}{'.dirty' if git('status', '--porcelain', '--untracked-files=no') else ''}"
    except (OSError, subprocess.CalledProcessError):
        return f"{arch}+unknown"            # not a git checkout


if __name__ == "__main__":
    v = version()
    if "--api" in sys.argv[1:]:
        (ROOT / "api" / "app" / "build.json").write_text(json.dumps({"version": v}) + "\n")
    print(v)
