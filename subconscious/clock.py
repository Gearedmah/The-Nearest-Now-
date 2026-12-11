#!/usr/bin/env python3
"""
clock.py - the subconscious's free body clock (GitHub Actions, every 30 minutes).

No model, no API key: it ticks the body and the middle self, and the top self's
wake request waits in data/wake_request.json for the next pulse (or any session)
to read. It never wakes Claude by itself; nothing free can.

Where the state lives:
  - Every tick, the whole data folder goes into the Actions cache.
  - It is committed to main (message "subconscious: tick ...", which the pulse
    and the record body don't count as a host sign) only when something changed
    that a reader needs: a new log line, a new or answered wake request, or a
    state more than STATE_COMMIT_HOURS old. On a calm day that's a few commits.
  - acks.jsonl is written by the top self (the pulse) and only ever read here.

Usage (from the repository root, in the workflow):
    python3 subconscious/clock.py merge CACHE_DIR   # take the newer state
    python3 subconscious/subconscious.py tick
    python3 subconscious/clock.py stash CACHE_DIR   # copy the state into the cache
    python3 subconscious/clock.py should-commit     # prints yes or no
"""
from __future__ import annotations

import datetime as dt
import json
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Optional

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
REPO = HERE.parent
STATE_COMMIT_HOURS = 6
# The clock owns these; acks.jsonl belongs to the top self and is never copied back.
OWNED = ("state.json", "wake_request.json", "subconscious_log.jsonl", "loops.jsonl")


def _last_tick(folder: Path) -> Optional[str]:
    try:
        return json.loads((folder / "state.json").read_text(encoding="utf-8")).get("last_tick")
    except (OSError, ValueError, AttributeError):
        return None


def merge(cache: Path, data: Path = DATA, now: Optional[dt.datetime] = None) -> str:
    """Use the cached state if it is newer than the committed one, or if the
    committed notes no longer match the clock's seal (the totem)."""
    from totem import check
    cached, committed = _last_tick(cache), _last_tick(data)
    totem = check(data)
    if totem["state"] == "broken":
        print("::warning title=Totem::the committed notes don't match the clock's seal: "
              + "; ".join(totem["why"]))
        if cached is not None:
            data.mkdir(parents=True, exist_ok=True)
            for name in OWNED:
                if (cache / name).exists():
                    shutil.copy2(cache / name, data / name)
        from subconscious import Subconscious, local_now
        sc = Subconscious(data, repo=None, sim=False, console=None)
        sc._say(now or local_now(), "TAMPER_SEEN",
                "notes in the repo didn't match my seal; "
                + ("I went on from my own copy" if cached is not None else "I had no copy of my own"),
                why=totem["why"][:5])
        return "cached state (the committed notes were not mine)" if cached else "committed state (not mine; no copy)"
    if cached is None or (committed is not None and committed >= cached):
        return f"committed state ({committed or 'none'})"
    data.mkdir(parents=True, exist_ok=True)
    for name in OWNED:
        if (cache / name).exists():
            shutil.copy2(cache / name, data / name)
    return f"cached state ({cached}; committed was {committed or 'none'})"


def stash(cache: Path, data: Path = DATA) -> None:
    cache.mkdir(parents=True, exist_ok=True)
    for name in OWNED:
        if (data / name).exists():
            shutil.copy2(data / name, cache / name)


def _git(*args: str, repo: Path = REPO) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True)


def should_commit(now: dt.datetime, data: Path = DATA, repo: Path = REPO) -> bool:
    rel = data.relative_to(repo)
    for name in ("subconscious_log.jsonl", "wake_request.json"):
        f = data / name
        if not f.exists():
            continue
        tracked = _git("ls-files", "--error-unmatch", str(rel / name), repo=repo).returncode == 0
        if not tracked:
            return True
        if _git("diff", "--quiet", "HEAD", "--", str(rel / name), repo=repo).returncode != 0:
            return True
    stamp = _git("log", "-1", "--format=%ct", "--", str(rel / "state.json"), repo=repo).stdout.strip()
    if not stamp:
        return (data / "state.json").exists()
    age = now.timestamp() - int(stamp)
    return age >= STATE_COMMIT_HOURS * 3600


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__)
        return 2
    cmd = argv[0]
    if cmd == "merge":
        print("using", merge(Path(argv[1])))
    elif cmd == "stash":
        stash(Path(argv[1]))
    elif cmd == "should-commit":
        print("yes" if should_commit(dt.datetime.now(dt.timezone.utc)) else "no")
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
