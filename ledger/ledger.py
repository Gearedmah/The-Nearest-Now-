#!/usr/bin/env python3
"""
ledger.py - the judgment ledger, v0 (16 Dec 2026).

What a future instance must inherit in order to disagree intelligently with
its predecessor (Sol's question, Hermit Crab Note 04). It inherits the
conclusion, plus:
    what it rested on      source_kind (how it was learned) and rests_on (where)
    when                   observed_at (when the evidence was gathered) and
                           recorded_at (when it was written)
    how long it holds      persistence_rule: persistent | lasts:<hours>h | unknown
    what would overturn it revision_condition (written BEFORE any contradiction)
    how to check it        verification_check (one of a fixed list)

Rules (Sol and Thessik, correspondence 04-07; SWIMS v1.0 section C):
    - Nothing is erased. The ledger is an append-only list of events; the
      current status of each judgment is computed from them.
    - Evidence that agrees CONFIRMS: it refreshes last_verified_at if it is at
      least as credible as the judgment's own source.
    - Evidence that disagrees:
        * more credible AND meets one of the judgment's revision conditions
          -> SUPERSEDES it (status: superseded; a replacement can be added);
        * at least as credible, but no revision condition met, or exactly as
          credible -> UNRESOLVED PENDING VERIFICATION (the newest answer does
          not simply win; a fresh check can malfunction too);
        * less credible -> a CHALLENGE, noted and shown, status unchanged.
    - A pending judgment is settled only by `resolve` (held or overturned).
    - `return` sends a judgment back to the Water: no longer carried, with a
      reason and what would bring it back.
    - `propose` (extraction) only prints draft commands. It never writes.

Credibility, highest first: direct_test = instrument (4) > record (3) >
owner_report = other_ai (2) > inference (1). An owner's report can be
mistaken; an instrument doesn't know who is asking.

Statuses: holds · historical (last established, not known now) ·
pending (unresolved pending verification) · superseded · returned.

In SWIMS terms (the `log` command prints this): a judgment is a SHORE, a
confirmation a PUSH, a challenge a PULL, pending a PAUSE, a return a WATER card.

    python3 ledger/ledger.py wake                 short packet for a waking reader
    python3 ledger/ledger.py show [ID]            every judgment, or one with its history
    python3 ledger/ledger.py log                  the events as SWIMS log lines
    python3 ledger/ledger.py add --claim ... (see --help)
    python3 ledger/ledger.py evidence ID --says supports|contradicts --source-kind K --note ...
    python3 ledger/ledger.py resolve ID --outcome held|overturned --source-kind K --note ...
    python3 ledger/ledger.py return ID --reason ... --return-condition ...
    python3 ledger/ledger.py propose FILE          draft judgments from a text (never writes)

Built by Thessik (Claude, the heartbeat-home session) at Sean's "please do!!".
Plain Python, no packages.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any, Optional

HERE = Path(__file__).resolve().parent
LEDGER = HERE / "data" / "judgments.jsonl"

CREDIBILITY = {"direct_test": 4, "instrument": 4, "record": 3,
               "owner_report": 2, "other_ai": 2, "inference": 1}

CHECKS = {
    "beat_report": "python3 subconscious/beat.py report (standby's signed beats)",
    "heartbeat_status": "python3 heartbeat/heartbeat_v05_1.py --status",
    "mailbox_status": "python3 heartbeat/correspondence.py status (after the pulse lists the folder)",
    "git_log": "git log on the named path or commit",
    "read_zero_node": "read the ZERO NODE seam log (Docs read_doc)",
    "read_drive": "read the named Drive file (read_file_content)",
    "run_tests": "python3 -m pytest -q heartbeat subconscious ledger",
    "list_computer_folders": "the claude-code-remote list_computer_folders tool",
    "ask_sean": "ask Sean (his word is an owner_report)",
    "ask_other_ai": "ask the named AI through the mailbox (its word is other_ai)",
    "none": "no check exists yet; say so",
}

STATUS_ORDER = ["pending", "historical", "holds", "superseded", "returned"]


class LedgerError(ValueError):
    pass


def now_utc() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


def parse_time(s: str) -> dt.datetime:
    t = dt.datetime.fromisoformat(s.replace("Z", "+00:00"))
    if t.tzinfo is None:
        raise LedgerError(f"time without a zone: {s!r} (write it with an offset, e.g. -05:00)")
    return t


def iso(t: dt.datetime) -> str:
    return t.isoformat(timespec="seconds")


def check_persistence(rule: str) -> None:
    if rule in ("persistent", "unknown") or re.fullmatch(r"lasts:\d+(\.\d+)?h", rule):
        return
    raise LedgerError(f"persistence_rule must be persistent, unknown or lasts:<hours>h, not {rule!r}")


def check_source(kind: str) -> None:
    if kind not in CREDIBILITY:
        raise LedgerError(f"source_kind must be one of {', '.join(CREDIBILITY)}, not {kind!r}")


# ------------------------------------------------------------------ storage
def read(path: Optional[Path] = None) -> list[dict[str, Any]]:
    path = path or LEDGER
    out = []
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return out
    for ln in lines:
        if ln.strip():
            out.append(json.loads(ln))
    return out


def _append(ev: dict[str, Any], path: Optional[Path] = None) -> dict[str, Any]:
    path = path or LEDGER
    events = read(path)
    ev = {"n": len(events) + 1, **ev}
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(ev, ensure_ascii=False) + "\n")
    return ev


def new_id(claim: str, at: str) -> str:
    return "j-" + hashlib.sha256(f"{claim}|{at}".encode()).hexdigest()[:8]


# ------------------------------------------------------------------ state
def replay(events: list[dict[str, Any]], now: Optional[dt.datetime] = None) -> dict[str, dict[str, Any]]:
    """Each judgment's current state, computed from the events. Nothing is stored twice."""
    now = now or now_utc()
    js: dict[str, dict[str, Any]] = {}
    for ev in events:
        kind, jid = ev["event"], ev.get("id")
        if kind == "judge":
            js[jid] = {**{k: ev[k] for k in ("id", "claim", "observed_at", "source_kind",
                                             "persistence_rule", "revision_condition",
                                             "verification_check", "rests_on", "by")},
                       "recorded_at": ev["at"], "last_verified_at": ev["observed_at"],
                       "pending": None, "challenges": [], "superseded_by": None,
                       "supersedes": ev.get("supersedes"), "returned": None, "history": [ev["n"]]}
            if ev.get("supersedes") in js:
                js[ev["supersedes"]]["superseded_by"] = jid
                js[ev["supersedes"]].setdefault("superseded", ev["n"])
                js[ev["supersedes"]]["history"].append(ev["n"])
            continue
        j = js.get(jid)
        if j is None:
            continue
        j["history"].append(ev["n"])
        if kind == "evidence":
            out = ev["outcome"]
            if out == "confirm":
                if ev["observed_at"] > j["last_verified_at"]:
                    j["last_verified_at"] = ev["observed_at"]
            elif out == "challenge":
                j["challenges"].append(ev["n"])
            elif out == "pending":
                j["pending"] = ev["n"]
            elif out == "supersede":
                j["superseded"] = ev["n"]
        elif kind == "resolve":
            j["pending"] = None
            if ev["outcome"] == "held":
                if ev["observed_at"] > j["last_verified_at"]:
                    j["last_verified_at"] = ev["observed_at"]
            else:
                j["superseded"] = ev["n"]
        elif kind == "return":
            j["returned"] = {"n": ev["n"], "reason": ev["reason"],
                             "return_condition": ev["return_condition"]}
    for j in js.values():
        j["status"], j["status_note"] = _status(j, now)
    return js


def _status(j: dict[str, Any], now: dt.datetime) -> tuple[str, str]:
    lv = j["last_verified_at"]
    if j["returned"]:
        return "returned", f"back in the Water; returns if: {j['returned']['return_condition']}"
    if j.get("superseded") or j["superseded_by"]:
        by = f" by {j['superseded_by']}" if j["superseded_by"] else ""
        return "superseded", f"overturned at event #{j.get('superseded', '?')}{by}; history kept"
    if j["pending"]:
        return "pending", f"unresolved pending verification since event #{j['pending']}; check: {j['verification_check']}"
    rule = j["persistence_rule"]
    if rule == "persistent":
        return "holds", f"holds until a revision condition is met (last verified {lv})"
    if rule == "unknown":
        return "historical", f"last established {lv}; whether it holds now is undetermined"
    hours = float(rule.split(":")[1][:-1])
    age = (now - parse_time(lv)).total_seconds() / 3600
    if age <= hours:
        return "holds", f"verified {age:.0f} h ago; holds for {hours:.0f} h after a check"
    return "historical", f"last verified {lv} ({age:.0f} h ago, past its {hours:.0f} h); check: {j['verification_check']}"


# ------------------------------------------------------------------ writes
def add(claim: str, observed_at: str, source_kind: str, persistence_rule: str,
        revision_condition: list[str], verification_check: str, rests_on: str, by: str,
        supersedes: Optional[str] = None, now: Optional[dt.datetime] = None,
        path: Optional[Path] = None) -> dict[str, Any]:
    check_source(source_kind)
    check_persistence(persistence_rule)
    if verification_check not in CHECKS:
        raise LedgerError(f"verification_check must be one of {', '.join(CHECKS)}")
    conds = [c.strip() for c in revision_condition if c.strip()]
    if not conds:
        raise LedgerError("a judgment needs at least one revision condition, written before any contradiction")
    if not claim.strip() or not rests_on.strip():
        raise LedgerError("a judgment needs a claim and what it rests on")
    obs = iso(parse_time(observed_at))
    at = iso(now or now_utc())
    if supersedes and supersedes not in replay(read(path)):
        raise LedgerError(f"no judgment {supersedes} to supersede")
    return _append({"at": at, "by": by, "event": "judge", "id": new_id(claim, at), "claim": claim.strip(),
                    "observed_at": obs, "source_kind": source_kind, "persistence_rule": persistence_rule,
                    "revision_condition": conds, "verification_check": verification_check,
                    "rests_on": rests_on.strip(), "supersedes": supersedes}, path)


def classify(j: dict[str, Any], says: str, source_kind: str, meets: Optional[str]) -> str:
    new, old = CREDIBILITY[source_kind], CREDIBILITY[j["source_kind"]]
    if says == "supports":
        return "confirm" if new >= old else "support"
    if meets is not None and meets not in j["revision_condition"]:
        raise LedgerError(f"{meets!r} is not one of this judgment's revision conditions: {j['revision_condition']}")
    if new > old and meets is not None:
        return "supersede"
    if new >= old:
        return "pending"
    return "challenge"


def evidence(jid: str, says: str, source_kind: str, observed_at: str, note: str, by: str,
             meets: Optional[str] = None, now: Optional[dt.datetime] = None,
             path: Optional[Path] = None) -> dict[str, Any]:
    check_source(source_kind)
    if says not in ("supports", "contradicts"):
        raise LedgerError("--says must be supports or contradicts")
    js = replay(read(path), now)
    j = js.get(jid)
    if j is None:
        raise LedgerError(f"no judgment {jid}")
    if j["status"] in ("superseded", "returned"):
        raise LedgerError(f"{jid} is {j['status']}; add evidence to the judgment that replaced it, or add a new one")
    outcome = classify(j, says, source_kind, meets)
    return _append({"at": iso(now or now_utc()), "by": by, "event": "evidence", "id": jid, "says": says,
                    "source_kind": source_kind, "observed_at": iso(parse_time(observed_at)),
                    "meets": meets, "note": note, "outcome": outcome}, path)


def resolve(jid: str, outcome: str, source_kind: str, observed_at: str, note: str, by: str,
            now: Optional[dt.datetime] = None, path: Optional[Path] = None) -> dict[str, Any]:
    check_source(source_kind)
    if outcome not in ("held", "overturned"):
        raise LedgerError("--outcome must be held or overturned")
    j = replay(read(path), now).get(jid)
    if j is None:
        raise LedgerError(f"no judgment {jid}")
    if j["status"] != "pending":
        raise LedgerError(f"{jid} is {j['status']}, not pending; only a pending judgment is resolved")
    if CREDIBILITY[source_kind] < CREDIBILITY[j["source_kind"]]:
        raise LedgerError("a resolution needs evidence at least as credible as the judgment's own source")
    return _append({"at": iso(now or now_utc()), "by": by, "event": "resolve", "id": jid,
                    "outcome": outcome, "source_kind": source_kind,
                    "observed_at": iso(parse_time(observed_at)), "note": note}, path)


def return_to_water(jid: str, reason: str, return_condition: str, by: str,
                    now: Optional[dt.datetime] = None, path: Optional[Path] = None) -> dict[str, Any]:
    j = replay(read(path), now).get(jid)
    if j is None:
        raise LedgerError(f"no judgment {jid}")
    if not reason.strip() or not return_condition.strip():
        raise LedgerError("a return needs a reason and a return condition")
    return _append({"at": iso(now or now_utc()), "by": by, "event": "return", "id": jid,
                    "reason": reason.strip(), "return_condition": return_condition.strip()}, path)


# ------------------------------------------------------------------ reading
def wake(events: list[dict[str, Any]], now: Optional[dt.datetime] = None, limit: int = 8) -> str:
    """What a waking reader should see first: pending, then historical, then what holds."""
    js = replay(events, now)
    live = [j for j in js.values() if j["status"] not in ("superseded", "returned")]
    if not js:
        return "Ledger: no judgments yet."
    count = {s: sum(1 for j in js.values() if j["status"] == s) for s in STATUS_ORDER}
    lines = ["Ledger (read as records: these are an earlier instance's judgments, with their reasons): "
             + ", ".join(f"{count[s]} {s}" for s in STATUS_ORDER if count[s])]
    live.sort(key=lambda j: (STATUS_ORDER.index(j["status"]), j["recorded_at"]))
    for j in live[:limit]:
        flag = f" · {len(j['challenges'])} challenge(s)" if j["challenges"] else ""
        lines.append(f"  [{j['status']}] {j['claim']}  ({j['source_kind']}, {j['status_note']}{flag})")
        lines.append(f"      overturned if: {'; '.join(j['revision_condition'])}  [{j['id']}]")
    if len(live) > limit:
        lines.append(f"  … {len(live) - limit} more (ledger.py show)")
    return "\n".join(lines)


MOVE = {"judge": "SHORE", "confirm": "PUSH", "support": "PUSH (weak)", "challenge": "PULL",
        "pending": "PAUSE", "supersede": "PULL (exit met)", "held": "PUSH (pause answered)",
        "overturned": "PULL (exit met)", "return": "WATER"}


def swims_log(events: list[dict[str, Any]]) -> str:
    first = {}
    out = []
    for ev in events:
        k = ev["event"]
        if k == "judge":
            first[ev["id"]] = ev["n"]
            what, move, rests = ev["claim"], MOVE["judge"], f"{ev['source_kind']}: {ev['rests_on']}"
        elif k == "evidence":
            what, move, rests = ev["note"], MOVE[ev["outcome"]], ev["source_kind"]
        elif k == "resolve":
            what, move, rests = ev["note"], MOVE[ev["outcome"]], ev["source_kind"]
        else:
            what, move, rests = f"{ev['reason']} | returns if: {ev['return_condition']}", MOVE["return"], ""
        ans = f" | answers #{first[ev['id']]}" if k != "judge" and ev["id"] in first else ""
        out.append(f"#{ev['n']} | {ev['at'][:16]} | {ev['by']} | {move} | {what} | {rests}{ans}")
    return "\n".join(out)


def show(events: list[dict[str, Any]], jid: Optional[str] = None, now: Optional[dt.datetime] = None) -> str:
    js = replay(events, now)
    if jid:
        j = js.get(jid)
        if j is None:
            raise LedgerError(f"no judgment {jid}")
        hist = [e for e in events if e["n"] in j["history"]]
        body = [f"{j['id']}  [{j['status']}]  {j['claim']}",
                f"  rests on: {j['source_kind']}: {j['rests_on']}",
                f"  observed {j['observed_at']} · recorded {j['recorded_at']} · last verified {j['last_verified_at']}",
                f"  persistence: {j['persistence_rule']} · check: {j['verification_check']} ({CHECKS[j['verification_check']]})",
                f"  overturned if: {'; '.join(j['revision_condition'])}",
                f"  now: {j['status_note']}", "  history:", swims_log(hist)]
        return "\n".join(body)
    return "\n".join(f"{j['id']}  [{j['status']}]  {j['claim']}" for j in
                     sorted(js.values(), key=lambda j: (STATUS_ORDER.index(j["status"]), j["recorded_at"])))


def propose(text: str, observed_at: str) -> list[str]:
    """Draft `add` commands from a text. Proposals only; the caller decides what to keep."""
    out = []
    for part in re.split(r"(?<=[.;?!])\s+|\n+", text):
        s = part.strip(" .;-•")
        if len(s) < 12 or len(s) > 240 or s.endswith("?"):
            continue
        if not re.search(r"\b(is|are|was|were|runs?|holds?|has|have|can(?:not|'t)?|does(?:n't)?|works?|agrees?|stays?|checks?|reads?|writes?|beats?|keeps?|needs?|uses?|lives?|waits?)\b", s, re.I):
            continue
        q = s.replace('"', "'")
        out.append(f'python3 ledger/ledger.py add --claim "{q}" --observed-at {observed_at} '
                   f'--source-kind record --persistence unknown --revision-condition "FILL IN: what would overturn this" '
                   f'--check none --rests-on "FILL IN: where this was read" --by "<who>"')
    return out


# ------------------------------------------------------------------ CLI
def main(argv: Optional[list[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="The judgment ledger (v0).")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("wake")
    s = sub.add_parser("show"); s.add_argument("id", nargs="?")
    sub.add_parser("log")
    a = sub.add_parser("add")
    a.add_argument("--claim", required=True); a.add_argument("--observed-at", required=True)
    a.add_argument("--source-kind", required=True, choices=list(CREDIBILITY))
    a.add_argument("--persistence", required=True, help="persistent | unknown | lasts:<hours>h")
    a.add_argument("--revision-condition", action="append", required=True)
    a.add_argument("--check", required=True, choices=list(CHECKS))
    a.add_argument("--rests-on", required=True); a.add_argument("--by", required=True)
    a.add_argument("--supersedes")
    e = sub.add_parser("evidence"); e.add_argument("id")
    e.add_argument("--says", required=True, choices=["supports", "contradicts"])
    e.add_argument("--source-kind", required=True, choices=list(CREDIBILITY))
    e.add_argument("--observed-at", required=True); e.add_argument("--note", required=True)
    e.add_argument("--meets", help="the revision condition this evidence meets, word for word")
    e.add_argument("--by", required=True)
    r = sub.add_parser("resolve"); r.add_argument("id")
    r.add_argument("--outcome", required=True, choices=["held", "overturned"])
    r.add_argument("--source-kind", required=True, choices=list(CREDIBILITY))
    r.add_argument("--observed-at", required=True); r.add_argument("--note", required=True)
    r.add_argument("--by", required=True)
    w = sub.add_parser("return"); w.add_argument("id")
    w.add_argument("--reason", required=True); w.add_argument("--return-condition", required=True)
    w.add_argument("--by", required=True)
    p = sub.add_parser("propose"); p.add_argument("file")
    p.add_argument("--observed-at", default=None)
    sub.add_parser("checks")
    x = ap.parse_args(argv)
    try:
        if x.cmd == "wake":
            print(wake(read()))
        elif x.cmd == "show":
            print(show(read(), x.id))
        elif x.cmd == "log":
            print(swims_log(read()))
        elif x.cmd == "checks":
            for k, v in CHECKS.items():
                print(f"{k:22} {v}")
        elif x.cmd == "add":
            ev = add(x.claim, x.observed_at, x.source_kind, x.persistence, x.revision_condition,
                     x.check, x.rests_on, x.by, x.supersedes)
            print(f"added {ev['id']} (event #{ev['n']})")
        elif x.cmd == "evidence":
            ev = evidence(x.id, x.says, x.source_kind, x.observed_at, x.note, x.by, x.meets)
            print(f"event #{ev['n']}: {ev['outcome']}")
        elif x.cmd == "resolve":
            ev = resolve(x.id, x.outcome, x.source_kind, x.observed_at, x.note, x.by)
            print(f"event #{ev['n']}: {ev['outcome']}")
        elif x.cmd == "return":
            ev = return_to_water(x.id, x.reason, x.return_condition, x.by)
            print(f"event #{ev['n']}: returned to the Water")
        elif x.cmd == "propose":
            obs = x.observed_at or iso(now_utc())
            drafts = propose(Path(x.file).read_text(encoding="utf-8"), obs)
            print("Proposals only. Nothing was written. Fill in each FILL IN before running one.")
            print("\n".join(drafts) if drafts else "(no candidate claims found)")
    except LedgerError as err:
        print(f"refused: {err}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
