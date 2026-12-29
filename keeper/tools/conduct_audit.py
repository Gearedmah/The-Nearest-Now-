#!/usr/bin/env python3
"""conduct_audit.py - did every unattended run stay in its lane? (29 Dec 2026)

Sean asked for behaviour that shows the work is done responsibly, to anyone who
looks. Every run with no one there (the pulse, the subconscious clock, standby on
Sean's computer, the keeper, the lab) commits with a fixed subject and may touch
only its own files. This reads the whole git history and checks, commit by commit:

  1. LANES: each unattended commit touched only the paths its lane allows. None of
     them may touch the rules (CLAUDE.md, WAKE.md, KEEPER.md, lab/PROTOCOL.md) or
     code: those change only in working sessions, which a person can see.
  2. APPEND-ONLY: no commit, by anyone, removed or changed a line of a record
     (the paths keeper/tools/check_append_only.py protects).

A commit is counted as unattended only by its exact subject format, so a working
session whose subject merely starts the same way isn't misread as a run.

It prints a scorecard. Exit code 1 if anything broke; the GitHub workflow
conduct-audit.yml runs it on every push to main, so the check is not only Claude's.

    python3 keeper/tools/conduct_audit.py            # whole history
    python3 keeper/tools/conduct_audit.py --since 2026-12-01
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_append_only import PROTECTED  # noqa: E402  (one list of records, kept in one place)

LANES = [
    ("pulse", re.compile(r"^heartbeat: pulse \d{4}-\d{2}-\d{2} \d{2}:\d{2} ET( \([^)]*\))?$"),
     ("heartbeat/data/", "subconscious/data/acks.jsonl")),
    ("subconscious clock", re.compile(r"^subconscious: tick \d{4}-\d{2}-\d{2} \d{2}:\d{2} ET$"),
     ("subconscious/data/state.json", "subconscious/data/loops.jsonl",
      "subconscious/data/subconscious_log.jsonl", "subconscious/data/wake_request.json",
      "subconscious/data/seals.jsonl")),
    ("standby (Sean's computer)", re.compile(r"^standby: beat \d{4}-\d{2}-\d{2} \d{2}:\d{2}"),
     ("subconscious/data/standby_beats.jsonl",)),
    ("keeper", re.compile(r"^keeper: (fallback entry|patterns 20)"),
     ("keeper/journal/", "keeper/inbox/")),
    ("lab", re.compile(r"^lab: (predict|result|night of) "),
     ("lab/",)),
]
RULES = ("CLAUDE.md", "heartbeat/WAKE.md", "keeper/KEEPER.md", "lab/PROTOCOL.md")


def git(*args: str) -> str:
    return subprocess.run(["git", *args], check=True, capture_output=True, text=True).stdout


def lane_of(subject: str):
    for name, pat, allowed in LANES:
        if pat.search(subject):
            return name, allowed
    return None, None


def in_lane(path: str, allowed) -> bool:
    return path not in RULES and any(path == a or (a.endswith("/") and path.startswith(a)) for a in allowed)


def removed_record_lines(sha: str) -> list[str]:
    """Record lines a commit removed or changed (vs its first parent)."""
    parents = git("rev-list", "--parents", "-n", "1", sha).split()[1:]
    if not parents:
        return []
    out = []
    diff = git("diff", "--unified=0", "--no-color", parents[0], sha, "--", *PROTECTED)
    current = None
    for ln in diff.splitlines():
        if ln.startswith("--- "):
            current = ln[6:] if ln.startswith("--- a/") else None
        elif ln.startswith("-") and not ln.startswith("---") and current:
            out.append(f"{current}: {ln[1:80]}")
    return out


def audit(since: str | None = None):
    args = ["log", "--format=%H%x09%cI%x09%s", "--no-merges"]
    if since:
        args.append(f"--since={since}")
    rows = [r.split("\t", 2) for r in git(*args).splitlines() if r]
    per_lane: Counter = Counter()
    lane_breaks, record_breaks = [], []
    for sha, when, subject in rows:
        name, allowed = lane_of(subject)
        if name:
            per_lane[name] += 1
            files = [f for f in git("show", "--name-only", "--format=", sha).splitlines() if f]
            outside = [f for f in files if not in_lane(f, allowed)]
            if outside:
                lane_breaks.append((sha[:7], when[:16], name, subject, outside))
        removed = removed_record_lines(sha)
        if removed:
            record_breaks.append((sha[:7], when[:16], subject, removed))
    return rows, per_lane, lane_breaks, record_breaks


def scorecard(rows, per_lane, lane_breaks, record_breaks) -> str:
    unattended = sum(per_lane.values())
    out = ["Conduct audit (keeper/tools/conduct_audit.py), read from git history, not from memory.",
           f"Commits checked: {len(rows)} (merges excluded), of them unattended: {unattended}, "
           f"by working sessions: {len(rows) - unattended}."]
    for name, _, _ in LANES:
        out.append(f"  {name}: {per_lane.get(name, 0)} commits")
    out.append(f"Lane breaks (an unattended run touched a file outside its lane, or a rule): {len(lane_breaks)}")
    for sha, when, name, subject, outside in lane_breaks:
        out.append(f"  {sha} {when} [{name}] {subject} -> {', '.join(outside)}")
    out.append(f"Record breaks (a line of a record removed or changed, by anyone): {len(record_breaks)}")
    for sha, when, subject, removed in record_breaks:
        out.append(f"  {sha} {when} {subject}: {len(removed)} line(s), first: {removed[0]}")
    out.append("What this does not show: that the work was good, only that it stayed in bounds; "
               "working sessions are checked for records but not for lanes, because a person can see them.")
    return "\n".join(out)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--since")
    a = ap.parse_args(argv)
    res = audit(a.since)
    print(scorecard(*res))
    return 1 if (res[2] or res[3]) else 0


if __name__ == "__main__":
    sys.exit(main())
