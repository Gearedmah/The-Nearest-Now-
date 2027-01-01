#!/usr/bin/env python3
"""
lab.py - the lab's record: predict first, then result, then a morning report (29 Dec 2026).

The rules are in lab/PROTOCOL.md. This file enforces the parts code can enforce:

  predict  records a prediction (question, method, pass mark, what a pass would and
           wouldn't show). Refuses a duplicate id.
  result   records PASS / MISS / VOID for a prediction. Refuses unless the prediction is
           already on GitHub's main, word for word (so it was written before the run, and
           anyone can see it was), and refuses a second result for the same id (no new bar
           after a miss).
  report   writes lab/reports/YYYY-MM-DD.md for one night, from the record.
  guard    passes only if every commit a push would send, and whatever is not committed
           yet, changes only lab/, keeps every line of lab/data/runs.jsonl and every old
           report, leaves the lab's own rules and this file alone, and holds one
           prediction, then at most one result, per id. It looks up main on GitHub first.
           Run it before every push.

Nothing is recorded while lab/STOP exists.

    python3 lab/lab.py predict --id ID --question Q --method M --pass-mark P --shows S --by WHO
    python3 lab/lab.py result --id ID --outcome PASS|MISS|VOID --observed O --real-world R --by WHO
    python3 lab/lab.py report [--date YYYY-MM-DD]
    python3 lab/lab.py guard [--base origin/main]
    python3 lab/lab.py status
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any, Callable, Optional
from zoneinfo import ZoneInfo

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
RUNS = HERE / "data" / "runs.jsonl"
REPORTS = HERE / "reports"
STOP = HERE / "STOP"
ET = ZoneInfo("America/New_York")
OUTCOMES = ("PASS", "MISS", "VOID")
RECORD = "lab/data/runs.jsonl"
# what a lab run works under; only a working session changes these
OWN_RULES = ("lab/PROTOCOL.md", "lab/LAB.md", "lab/lab.py", "lab/test_lab.py")
# ids are plain, so that no two can look alike ("x" and "x ")
ID = re.compile(r"[a-z0-9][a-z0-9._-]*")


class Refused(Exception):
    pass


def now() -> dt.datetime:
    return dt.datetime.now(ET)


def read(path: Path = RUNS) -> list[dict[str, Any]]:
    out = []
    if path.exists():
        for ln in path.read_text(encoding="utf-8").splitlines():
            if ln.strip():
                out.append(json.loads(ln))
    return out


def _append(rec: dict[str, Any], path: Path = RUNS) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec, ensure_ascii=False) + "\n")


def _git(*args: str, cwd: Path = ROOT) -> str:
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout


def fetch_main(cwd: Path = ROOT) -> None:
    """Bring origin/main up to date, whatever the local copy of it says."""
    try:
        _git("fetch", "-q", "origin", "+refs/heads/main:refs/remotes/origin/main", cwd=cwd)
    except subprocess.CalledProcessError as e:
        why = (e.stderr or "").strip().replace("\n", " ") or "no reason given"
        raise Refused(f"main could not be read from GitHub, so nothing can be checked against it ({why})")


def committed_runs(cwd: Path = ROOT, rev: str = "origin/main") -> list[dict[str, Any]]:
    """The record as main on GitHub holds it: what anyone can see was written before now."""
    try:
        text = _git("show", f"{rev}:{RECORD}", cwd=cwd)
    except subprocess.CalledProcessError:
        return []
    return [json.loads(x) for x in text.splitlines() if x.strip()]


def _check_stop(stop: Path = STOP) -> None:
    if stop.exists():
        raise Refused(f"lab/STOP exists ({stop.read_text(encoding='utf-8').strip() or 'no reason given'}); "
                      "nothing is recorded until it is removed")


def predict(pid: str, question: str, method: str, pass_mark: str, shows: str, by: str,
            path: Path = RUNS, stop: Path = STOP, when: Optional[dt.datetime] = None) -> dict[str, Any]:
    _check_stop(stop)
    if not all(x.strip() for x in (pid, question, method, pass_mark, shows)):
        raise Refused("a prediction needs an id, a question, a method, a pass mark and what a pass shows")
    if not ID.fullmatch(pid):
        raise Refused(f"id {pid!r}: use small letters, digits, dots, dashes and underscores only")
    if any(r.get("id") == pid for r in read(path)):
        raise Refused(f"{pid} already exists; a new test needs a new id and its own reasons")
    rec = {"event": "prediction", "id": pid, "at": (when or now()).isoformat(timespec="seconds"),
           "by": by, "question": question, "method": method, "pass_mark": pass_mark, "shows": shows}
    _append(rec, path)
    return rec


def result(pid: str, outcome: str, observed: str, real_world: str, by: str, committed: list[dict[str, Any]],
           path: Path = RUNS, stop: Path = STOP, when: Optional[dt.datetime] = None) -> dict[str, Any]:
    _check_stop(stop)
    outcome = outcome.upper()
    if outcome not in OUTCOMES:
        raise Refused(f"outcome must be one of {', '.join(OUTCOMES)}")
    runs = read(path)
    mine = [r for r in runs if r.get("event") == "prediction" and r.get("id") == pid]
    if not mine:
        raise Refused(f"no prediction {pid}; predict first")
    pushed = [r for r in committed if r.get("event") == "prediction" and r.get("id") == pid]
    if not pushed:
        raise Refused(f"prediction {pid} is not in a commit on main yet; commit and push it before running")
    if mine != pushed:
        raise Refused(f"prediction {pid} was changed since it was pushed; put it back as it was")
    if any(r.get("event") == "result" and r.get("id") == pid for r in runs):
        raise Refused(f"{pid} already has a result; a miss stays a miss (new test, new id)")
    if not observed.strip() or not real_world.strip():
        raise Refused("a result needs what was observed and the real-world next step")
    rec = {"event": "result", "id": pid, "at": (when or now()).isoformat(timespec="seconds"), "by": by,
           "outcome": outcome, "observed": observed, "real_world": real_world}
    _append(rec, path)
    return rec


def report(date: str, path: Path = RUNS) -> str:
    runs = read(path)
    preds = {r["id"]: r for r in runs if r.get("event") == "prediction"}
    res = [r for r in runs if r.get("event") == "result" and r.get("at", "").startswith(date)]
    open_ = [p for i, p in preds.items() if not any(r.get("id") == i and r.get("event") == "result" for r in runs)]
    out = [f"# Lab report, night of {date}", "",
           "Virtual results only: nothing here was tested in the real world. Written by lab.py from "
           "lab/data/runs.jsonl; the record wins if they differ.", ""]
    if not res:
        out += ["No results recorded for this date.", ""]
    for r in res:
        p = preds.get(r["id"], {})
        out += [f"## {r['id']} · {r['outcome']}", "",
                f"- Question: {p.get('question', '?')}",
                f"- Predicted at {p.get('at', '?')} by {p.get('by', '?')}. Pass mark: {p.get('pass_mark', '?')}",
                f"- A pass would show: {p.get('shows', '?')}",
                f"- Method: {p.get('method', '?')}",
                f"- Observed ({r['at']}): {r['observed']}",
                f"- Real world next: {r['real_world']}", ""]
    if open_:
        out += ["## Predictions still without a result", ""]
        out += [f"- {p['id']} (predicted {p['at']}): {p['question']}" for p in open_]
        out += [""]
    return "\n".join(out)


def _changes(*diff: str, cwd: Path) -> list[tuple[str, str]]:
    """(status, path) for each file; a rename is a removal and an addition."""
    raw = _git(*diff, "-z", "--no-renames", "--name-status", cwd=cwd).split("\0")
    return list(zip(raw[::2], raw[1::2]))


def _record_at(rev: str, cwd: Path) -> list[bytes]:
    """The record's lines in a commit, or in the index (rev "")."""
    r = subprocess.run(["git", "show", f"{rev}:{RECORD}"], cwd=cwd, capture_output=True)
    return _split(r.stdout) if r.returncode == 0 else []


def _split(raw: bytes) -> list[bytes]:
    lines = raw.split(b"\n")
    return lines[:-1] if lines[-1] == b"" else lines


def _check_step(changed: list[tuple[str, str]], before: list[bytes], after: list[bytes],
                has_experiment: Callable[[str], bool]) -> list[str]:
    """What is wrong with one step: a commit, or what is not committed yet."""
    problems = []
    for status, n in changed:
        if not n.startswith("lab/"):
            problems.append(f"{n} is outside lab/ ({status})")
        elif n in OWN_RULES:
            problems.append(f"{n} is one of the lab's own rules; only a working session changes it")
        elif n == "lab/STOP" and status == "D":
            problems.append("lab/STOP was removed; only a working session does that")
        elif n.startswith("lab/reports/") and status != "A":
            problems.append(f"{n}: an old report was changed or removed")
        elif n.startswith("lab/data/") and status == "D":
            problems.append(f"{n}: a record was deleted or renamed")
    if after[:len(before)] != before:
        problems.append(f"{RECORD}: an earlier line was changed or removed")
        return problems
    try:
        old = [json.loads(x) for x in before if x.strip()]
        new = [json.loads(x) for x in after[len(before):] if x.strip()]
    except ValueError:
        return problems + [f"{RECORD}: a line is not JSON"]
    predicted = {r.get("id") for r in old if r.get("event") == "prediction"}
    done = {r.get("id") for r in old if r.get("event") == "result"}
    for r in new:
        pid = r.get("id")
        if r.get("event") == "prediction":
            if not ID.fullmatch(str(pid)):
                problems.append(f"{RECORD}: id {pid!r} is not a plain id")
            elif pid in predicted or any(x.get("id") == pid and x is not r and x.get("event") == "prediction"
                                         for x in new):
                problems.append(f"{RECORD}: {pid} is predicted twice")
            elif has_experiment(pid):
                problems.append(f"{RECORD}: {pid} was predicted with or after files in lab/experiments/{pid}/")
        elif r.get("event") == "result":
            if pid not in predicted:
                problems.append(f"{RECORD}: a result for {pid!r} with no prediction in an earlier commit")
            if pid in done:
                problems.append(f"{RECORD}: a second result for {pid}")
            done.add(pid)
    return problems


def guard(base: str, cwd: Path = ROOT) -> list[str]:
    """Problems with the changes since BASE (empty list = fine to push).

    A push sends commits, not the working copy, so each commit after BASE is checked by
    itself (one that breaks a rule and the next that puts it back are both sent), then what
    is staged, then what is in the working copy (lab, guard-evasion-1, 1 Jan 2027)."""
    if subprocess.run(["git", "merge-base", "--is-ancestor", base, "HEAD"], cwd=cwd,
                      capture_output=True).returncode != 0:
        return [f"{base} has commits this copy doesn't: git pull --rebase origin main, then run guard again"]
    problems = []
    for row in _git("rev-list", "--reverse", "--parents", f"{base}..HEAD", cwd=cwd).splitlines():
        sha, *parents = row.split()
        at = f"commit {sha[:7]}: "
        if len(parents) != 1:
            problems.append(at + "a merge; a lab run rebases instead (git pull --rebase)")
            continue
        problems += [at + p for p in _check_step(
            _changes("diff-tree", "-r", "--no-commit-id", parents[0], sha, cwd=cwd),
            _record_at(parents[0], cwd), _record_at(sha, cwd),
            lambda pid, sha=sha: bool(_git("ls-tree", sha, f"lab/experiments/{pid}/", cwd=cwd)))]
    head = _record_at("HEAD", cwd)
    problems += ["staged: " + p for p in _check_step(
        _changes("diff", "--cached", "HEAD", cwd=cwd), head, _record_at("", cwd), lambda pid: False)]
    here = _changes("diff", "HEAD", cwd=cwd)
    here += [("A", n) for n in _git("ls-files", "--others", "--exclude-standard", "-z", cwd=cwd).split("\0") if n]
    work = cwd / RECORD
    problems += ["not committed: " + p for p in _check_step(
        here, head, _split(work.read_bytes()) if work.exists() else [], lambda pid: False)]
    return problems


def main(argv: Optional[list[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="the lab's record (see lab/PROTOCOL.md)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("predict")
    for k in ("id", "question", "method", "pass-mark", "shows", "by"):
        p.add_argument(f"--{k}", required=True)
    r = sub.add_parser("result")
    for k in ("id", "outcome", "observed", "real-world", "by"):
        r.add_argument(f"--{k}", required=True)
    rp = sub.add_parser("report")
    rp.add_argument("--date", help="YYYY-MM-DD (Eastern); default today")
    rp.add_argument("--write", action="store_true", help="write lab/reports/DATE.md (refuses to overwrite)")
    g = sub.add_parser("guard")
    g.add_argument("--base", default="origin/main")
    sub.add_parser("status")
    a = ap.parse_args(argv)
    try:
        if a.cmd == "predict":
            rec = predict(a.id, a.question, a.method, a.pass_mark, a.shows, a.by)
            print(f"predicted {rec['id']} at {rec['at']}. Commit and push it before running the experiment.")
        elif a.cmd == "result":
            fetch_main()
            rec = result(a.id, a.outcome, a.observed, a.real_world, a.by, committed_runs())
            print(f"{rec['id']}: {rec['outcome']} recorded at {rec['at']}.")
        elif a.cmd == "report":
            date = a.date or now().strftime("%Y-%m-%d")
            text = report(date)
            if a.write:
                out = REPORTS / f"{date}.md"
                if out.exists():
                    raise Refused(f"{out.relative_to(ROOT)} exists; reports are not overwritten")
                REPORTS.mkdir(parents=True, exist_ok=True)
                out.write_text(text + "\n", encoding="utf-8")
                print(f"wrote {out.relative_to(ROOT)}")
            else:
                print(text)
        elif a.cmd == "guard":
            if a.base == "origin/main":
                try:
                    fetch_main()
                except Refused as e:
                    print("NOT OK:", e)
                    return 1
            probs = guard(a.base)
            for x in probs:
                print("NOT OK:", x)
            if probs:
                return 1
            print("OK: every commit to push changes only lab/, and the record only grew.")
        elif a.cmd == "status":
            runs = read()
            n_pred = sum(1 for x in runs if x.get("event") == "prediction")
            n_res = [x for x in runs if x.get("event") == "result"]
            tally = {o: sum(1 for x in n_res if x["outcome"] == o) for o in OUTCOMES}
            print(f"Lab: {'STOPPED (lab/STOP exists)' if STOP.exists() else 'not stopped'} · "
                  f"{n_pred} predictions · results: " + ", ".join(f"{k} {v}" for k, v in tally.items()))
    except Refused as e:
        print(f"REFUSED: {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
