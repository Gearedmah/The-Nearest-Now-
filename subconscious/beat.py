#!/usr/bin/env python3
"""
beat.py - standby's own beat in the record (step 2, 15 Dec 2026).

Until now the record only heard about Sean's computer from Sean ("it's
running"). A beat is a short line the standby on that computer writes itself,
signs with its own totem key, and pushes to the repository, so a pulse or a
session can read it and check it came from there.

Built by Claude (Claude Code, the heartbeat-home session) at Sean's ask
("shall we begin step 2?? if so?? BEGIN!!"). Plain Python, no packages.

What a beat holds (the repository is public, so only this): the time and why
it beat, the standby's version and tick count, its gear, mood and loop counts,
whether a wake request is waiting (its reason word only), three body numbers
(busy, memory and disk, in whole percent), and its totem key id and seal count.
Never program names, folder paths, file names, the computer's name or anything
from the inbox. Each beat is signed; the public half of the key rides along so
anyone can check it.

When it beats: off by default. Turned on, it beats once every
`beat_every_hours` (6), on its first tick, and whenever the doorbell rings.

Where: subconscious/data/standby_beats.jsonl in the clone named by `repo` in
its config. With beats "push" it commits that one file (as "Nearest Now
standby", message "standby: beat ...") and pushes. A beat that can't be pushed
stays committed on the computer and goes up with the next one. A push never
waits for a password: if git can't push quietly, the reason shows in
`standby.py status`.

Commits starting "standby: " are a machine's, not Sean's: the heartbeat and
the subconscious clock don't count them as signs he was here.

    python3 subconscious/beat.py report        what the beats say (for a pulse)
"""
from __future__ import annotations

import datetime as dt
import glob
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, Callable, Optional

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import totem  # noqa: E402

BEAT_FILE = "subconscious/data/standby_beats.jsonl"
COMMIT_PREFIX = "standby: beat"
AUTHOR = ["-c", "user.name=Nearest Now standby", "-c", "user.email=standby@localhost"]
BODY_KEYS = (("cpu_pct", "busy"), ("memory_pct", "memory"), ("disk_pct", "disk"))
WHY = ("first", "every", "ring", "now")


# ---------------------------------------------------------------- making one
def record(sb: Any, why: str, now: dt.datetime, version: str = "?") -> dict[str, Any]:
    """The beat's body, from a Standby. Only the fields listed in the docstring."""
    c = sb.pool.counts()
    p = sb.top.pending
    body = {}
    for k, name in BODY_KEYS:
        v = (sb.last_body or {}).get(k)
        if isinstance(v, (int, float)):
            body[name] = int(round(float(v)))
    seals = totem._read_seals(sb.data)
    last = seals[-1] if seals else {}
    return {
        "at": now.astimezone().isoformat(timespec="seconds"),
        "why": why if why in WHY else "now",
        "v": str(version),
        "ticks": int(sb.ticks),
        "gear": int(sb.gears.gear),
        "mood": str(sb.last_mood),
        "loops": {"plus": int(c.get("plus", 0)), "minus": int(c.get("minus", 0))},
        "wake": (str(p.get("top", "waiting"))[:24] if p else None),
        "body": body,
        "totem": {"key": last.get("key"), "seals": len(seals)},
    }


def sign(body: dict[str, Any], secret: bytes) -> dict[str, Any]:
    pub = totem.public_key(secret)
    out = dict(body)
    out["key"] = totem.key_id(pub)
    out["pub"] = pub.hex()
    out["sig"] = totem.sign(secret, totem._canonical({k: v for k, v in out.items() if k != "sig"})).hex()
    return out


def check_one(line: dict[str, Any]) -> bool:
    """Was this beat signed by the key it names?"""
    try:
        pub = bytes.fromhex(str(line["pub"]))
        sig = bytes.fromhex(str(line["sig"]))
    except (KeyError, ValueError):
        return False
    if totem.key_id(pub) != line.get("key"):
        return False
    return totem.verify(pub, totem._canonical({k: v for k, v in line.items() if k != "sig"}), sig)


def due(last: Optional[str], now: dt.datetime, every_h: float, rang: bool) -> Optional[str]:
    """Why to beat now, or None."""
    if rang:
        return "ring"
    if not last:
        return "first"
    try:
        then = dt.datetime.fromisoformat(last)
    except ValueError:
        return "first"
    if then.tzinfo is not None and now.tzinfo is None:
        now = now.astimezone()
    if then.tzinfo is None and now.tzinfo is not None:
        then = then.astimezone()
    return "every" if (now - then).total_seconds() >= every_h * 3600 else None


# ---------------------------------------------------------------- git, quietly
def find_git() -> Optional[str]:
    """git on PATH, else the copy GitHub Desktop carries (Windows)."""
    g = shutil.which("git")
    if g:
        return g
    base = os.environ.get("LOCALAPPDATA")
    if base:
        hits = sorted(glob.glob(os.path.join(base, "GitHubDesktop", "app-*", "resources", "app",
                                             "git", "cmd", "git.exe")))
        if hits:
            return hits[-1]
    return None


Runner = Callable[..., subprocess.CompletedProcess]


def _git(git: str, repo: Path, *args: str, runner: Runner = subprocess.run,
         quiet: bool = True, timeout: int = 60) -> subprocess.CompletedProcess:
    env = dict(os.environ)
    if quiet:  # never wait for a password in the background
        env.update({"GIT_TERMINAL_PROMPT": "0", "GCM_INTERACTIVE": "never"})
    kw: dict[str, Any] = {"capture_output": True, "text": True, "timeout": timeout, "env": env}
    if sys.platform.startswith("win"):
        kw["creationflags"] = 0x08000000  # no console window flashing up
    return runner([git, "-C", str(repo), *args], **kw)


def _first_line(cp: subprocess.CompletedProcess) -> str:
    text = ((cp.stderr or "") + "\n" + (cp.stdout or "")).strip()
    return (text.splitlines() or ["(no message)"])[0][:200]


def write(repo: Path, line: dict[str, Any]) -> Path:
    path = Path(repo) / BEAT_FILE
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(line, ensure_ascii=False, sort_keys=True) + "\n")
    return path


def commit_and_push(repo: Path, line: dict[str, Any], push: bool = True,
                    git: Optional[str] = None, runner: Runner = subprocess.run,
                    quiet: bool = True) -> tuple[bool, str]:
    """Append the beat, commit that one file, push. Never raises; (ok, what happened)."""
    repo = Path(repo)
    git = git or find_git()
    if not git:
        write(repo, line)
        return False, "written on this computer; no git found to commit it (install Git for Windows)"
    try:
        if not (repo / ".git").exists():
            write(repo, line)
            return False, f"written, but {repo} is not a git clone"
        _git(git, repo, "pull", "--ff-only", "-q", runner=runner, quiet=quiet)
        write(repo, line)
        cp = _git(git, repo, "add", "--", BEAT_FILE, runner=runner, quiet=quiet)
        if cp.returncode != 0:
            return False, "written; git add failed: " + _first_line(cp)
        msg = f"{COMMIT_PREFIX} {line.get('at', '')[:16].replace('T', ' ')} ({line.get('why')})"
        cp = _git(git, repo, *AUTHOR, "commit", "-q", "-m", msg, "--", BEAT_FILE,
                  runner=runner, quiet=quiet)
        if cp.returncode != 0:
            return False, "written; commit failed: " + _first_line(cp)
        if not push:
            return True, "committed on this computer (beats set to local)"
        cp = _git(git, repo, "push", "-q", "origin", "HEAD", runner=runner, quiet=quiet)
        if cp.returncode == 0:
            return True, "pushed"
        # main moved on GitHub: rebase our beat commits on it, but only if nothing
        # else in the clone is changed (never stash or move Sean's own work)
        st = _git(git, repo, "status", "--porcelain", "--untracked-files=no",
                  runner=runner, quiet=quiet)
        others = [ln for ln in (st.stdout or "").splitlines() if ln.strip() and BEAT_FILE not in ln]
        if others:
            return False, "committed; push waits (other changes in the clone): " + _first_line(cp)
        rb = _git(git, repo, *AUTHOR, "pull", "--rebase", "-q", runner=runner, quiet=quiet)
        if rb.returncode != 0:
            _git(git, repo, "rebase", "--abort", runner=runner, quiet=quiet)
            return False, "committed; push waits: " + _first_line(cp)
        cp = _git(git, repo, "push", "-q", "origin", "HEAD", runner=runner, quiet=quiet)
        return (True, "pushed") if cp.returncode == 0 else (False, "committed; push waits: " + _first_line(cp))
    except (OSError, subprocess.SubprocessError) as e:
        return False, f"beat not finished: {e.__class__.__name__}: {str(e)[:120]}"


# ---------------------------------------------------------------- reading them (a pulse)
def read(repo: Path) -> list[dict[str, Any]]:
    out = []
    try:
        for raw in (Path(repo) / BEAT_FILE).read_text(encoding="utf-8").splitlines():
            raw = raw.strip()
            if raw:
                try:
                    out.append(json.loads(raw))
                except ValueError:
                    out.append({"_bad": raw[:80]})
    except OSError:
        pass
    return out


def report(repo: Path, now: Optional[dt.datetime] = None) -> str:
    beats = read(repo)
    if not beats:
        return "Standby beats: none in the record yet (beats are off, or none pushed)."
    now = now or dt.datetime.now().astimezone()
    good = [b for b in beats if "_bad" not in b and check_one(b)]
    keys = sorted({b.get("key") for b in good})
    lines = [f"Standby beats: {len(beats)} in the record, {len(good)} signed and checked"
             + (f", {len(beats) - len(good)} NOT CHECKED" if len(good) != len(beats) else "")
             + (f" · key {', '.join(str(k) for k in keys)}" if keys else "")]
    if len(keys) > 1:
        lines.append("  - more than one key signed beats: a new key is a person's step; ask Sean")
    last = good[-1] if good else None
    if last:
        try:
            ago = (now - dt.datetime.fromisoformat(last["at"])).total_seconds() / 3600
            when = f"{last['at']} ({ago:.1f} h ago)"
        except (KeyError, ValueError, TypeError):
            when = str(last.get("at"))
        body = " · ".join(f"{k} {v}%" for k, v in (last.get("body") or {}).items())
        lines.append(f"  last: {when}, why {last.get('why')} · gear {last.get('gear')} · mood "
                     f"{last.get('mood')} · loops +{last['loops']['plus']}/−{last['loops']['minus']}"
                     + (f" · wake request: {last['wake']}" if last.get("wake") else " · no wake request")
                     + (f" · {body}" if body else ""))
    lines.append("  A beat shows Sean's computer was on and its standby ran, not that Sean was there.")
    return "\n".join(lines)


def main(argv: Optional[list[str]] = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv[:1] == ["report"]:
        repo = Path(argv[1]) if len(argv) > 1 else HERE.parent
        print(report(repo))
        return 0
    print(__doc__.strip().splitlines()[0])
    print("usage: python3 subconscious/beat.py report [REPO]")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
