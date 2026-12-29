#!/usr/bin/env python3
"""
lab.py - the lab's record: predict first, then result, then a morning report (29 Dec 2026).

The rules are in lab/PROTOCOL.md. This file enforces the parts code can enforce:

  predict  records a prediction (question, method, pass mark, what a pass would and
           wouldn't show). Refuses a duplicate id.
  result   records PASS / MISS / VOID for a prediction. Refuses unless the prediction is
           already in a commit (so it was written before the run, and git shows it), and
           refuses a second result for the same id (no new bar after a miss).
  report   writes lab/reports/YYYY-MM-DD.md for one night, from the record.
  guard    passes only if every change since BASE is under lab/ and no line of
           lab/data/runs.jsonl was changed or removed. Run it before every push.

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
import subprocess
import sys
from pathlib import Path
from typing import Any, Optional
from zoneinfo import ZoneInfo

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
RUNS = HERE / "data" / "runs.jsonl"
REPORTS = HERE / "reports"
STOP = HERE / "STOP"
ET = ZoneInfo("America/New_York")
OUTCOMES = ("PASS", "MISS", "VOID")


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


def committed_runs(cwd: Path = ROOT) -> list[dict[str, Any]]:
    """The record as it is in HEAD (what git can show was written before now)."""
    rel = RUNS.relative_to(ROOT).as_posix() if RUNS.is_relative_to(ROOT) else "lab/data/runs.jsonl"
    try:
        text = _git("show", f"HEAD:{rel}", cwd=cwd)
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
    if not any(r.get("event") == "prediction" and r.get("id") == pid for r in runs):
        raise Refused(f"no prediction {pid}; predict first")
    if not any(r.get("event") == "prediction" and r.get("id") == pid for r in committed):
        raise Refused(f"prediction {pid} is not in a commit yet; commit and push it before running")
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


def guard(base: str, cwd: Path = ROOT) -> list[str]:
    """Problems with the changes since BASE (empty list = fine to push)."""
    problems = []
    changed = _git("diff", "--name-status", base, "--", ".", cwd=cwd).splitlines()
    changed += [f"?\t{x}" for x in _git("ls-files", "--others", "--exclude-standard", cwd=cwd).splitlines()]
    for row in changed:
        parts = row.split("\t")
        status, names = parts[0], parts[1:]
        for n in names:
            if not n.startswith("lab/"):
                problems.append(f"{n} is outside lab/ ({status})")
        if status.startswith(("D", "R")) and any(n.startswith(("lab/data/", "lab/reports/")) for n in names):
            problems.append(f"{' '.join(names)}: a record was deleted or renamed")
    try:
        before = _git("show", f"{base}:lab/data/runs.jsonl", cwd=cwd).splitlines()
    except subprocess.CalledProcessError:
        before = []
    now_lines = (cwd / "lab/data/runs.jsonl").read_text(encoding="utf-8").splitlines() \
        if (cwd / "lab/data/runs.jsonl").exists() else []
    if now_lines[:len(before)] != before:
        problems.append("lab/data/runs.jsonl: an earlier line was changed or removed")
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
            probs = guard(a.base)
            for x in probs:
                print("NOT OK:", x)
            if probs:
                return 1
            print("OK: only lab/ changed, and the record only grew.")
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
