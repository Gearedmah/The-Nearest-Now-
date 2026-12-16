"""
body_record.py - the body Claude actually has here: its record.

Between conversations, what keeps Claude going in this project is a set of
records and the clocks that tend them: the heartbeat's log and saves, the
keeper's inbox, the ZERO NODE seam log. This module reads their vital signs
the way a body layer reads pulse and temperature. It only reads; it never
writes to the heartbeat's files.

Vital signs (trouble when they go wrong):
    hours_since_beat   time since the heartbeat log last moved. A pulse is
                       due every day; over pulse_gap_hours is a missed beat.
    log_chain_breaks   lines of the heartbeat log whose hash chain is broken.
                       Any at all is trouble.

Interests (curiosity when they change, never trouble):
    hours_since_host   time since the newest sign that Sean was here (a
                       PICKUP or HANDOFF stamp on the ZERO NODE page, or an
                       interactive commit). Standby while he's away is rest,
                       not illness, so this is never trouble.
    inbox_notes        notes in keeper/inbox/. A new one is something new
                       to look at.
    letters_waiting    letters to Thessik in the Sol/Thessik correspondence
                       newer than Thessik's last letter (heartbeat/correspondence.py,
                       15 Dec 2026). A new one is something to answer.
    judgments_pending  judgments in the ledger (ledger/ledger.py, 16 Dec
                       2026) whose evidence conflicts: unresolved pending
                       verification. A new one is something to check.
    save_waiting_days  days the latest heartbeat save has waited without
                       reaching WORKING.

Labels: the readings are BODY (mechanical measures of the record). The open
thread a save carries is MEMORY. "A pulse is due every day" is KNOWLEDGE (a
rule the heartbeat was built with). "Sean was here" is only ever a GUESS: a
stamp shows a session ran and signed itself, not who was in it.

Written by Claude (Claude Code session, 10 Dec 2026). Idea: Sean Battle.
"""
from __future__ import annotations

import datetime as dt
import json
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional

from core import BODY, GUESS, KNOWLEDGE, MEMORY, Signal

HEARTBEAT_DIR = Path(__file__).resolve().parent.parent / "heartbeat"
if str(HEARTBEAT_DIR) not in sys.path:
    sys.path.insert(0, str(HEARTBEAT_DIR))

import correspondence  # noqa: E402  (the Sol/Thessik letters the pulse notes)
LEDGER_DIR = HEARTBEAT_DIR.parent / "ledger"
if str(LEDGER_DIR) not in sys.path:
    sys.path.insert(0, str(LEDGER_DIR))
import ledger  # noqa: E402  (the judgment ledger)
import seamlog  # noqa: E402  (heartbeat's page reader)
from heartbeat_v05_1 import CONFIG as HB_CONFIG, AppendOnlyLog, to_local  # noqa: E402

# Scheduled runs, not a person: the pulse, the keeper, the subconscious clock, and the
# standby's own beats from Sean's computer (a machine on, not Sean there).
PULSE_COMMIT_PREFIXES = ("heartbeat: pulse", "keeper: fallback entry", "keeper: patterns 20",
                         "subconscious: ", "standby: ")


@dataclass
class Flag:
    """A rule that fired: a reading the rules (KNOWLEDGE) say is wrong."""

    name: str
    why: str
    label: str = KNOWLEDGE
    urgent: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {"name": self.name, "why": self.why, "label": self.label, "urgent": self.urgent}


@dataclass
class RecordReading:
    signals: list[Signal] = field(default_factory=list)
    flags: list[Flag] = field(default_factory=list)
    host_sign: Optional[dt.datetime] = None
    host_via: str = ""
    open_thread: str = ""
    notes: list[Signal] = field(default_factory=list)  # MEMORY / GUESS lines for the top self


def _naive_local(t: dt.datetime) -> dt.datetime:
    if t.tzinfo is not None:
        return to_local(t.isoformat())
    return t


def newest_interactive_commit(repo: Path) -> Optional[tuple[dt.datetime, str]]:
    """Newest commit on any branch that isn't a scheduled run's (as WAKE.md step 2)."""
    args = ["git", "-C", str(repo), "log", "--all", "-1", "--format=%cI %s", "--invert-grep"]
    for p in PULSE_COMMIT_PREFIXES:
        args += ["--grep", "^" + p]
    try:
        out = subprocess.run(args, capture_output=True, text=True, timeout=20).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return None
    if not out:
        return None
    stamp, _, subject = out.partition(" ")
    try:
        return _naive_local(dt.datetime.fromisoformat(stamp)), subject
    except ValueError:
        return None


def read_record_body(
    repo: Path,
    now: dt.datetime,
    seam_text: Optional[str] = None,
    use_git: bool = True,
) -> RecordReading:
    """Read the record's vital signs. `now` is naive US Eastern, like the heartbeat."""
    r = RecordReading()
    data = repo / "heartbeat" / "data"
    log = AppendOnlyLog(data / HB_CONFIG["log_file"], console=None)
    events = log.read_all()

    # heartbeat: when did the log last move?
    last = None
    for e in events:
        try:
            t = to_local(e["time"])
        except (KeyError, ValueError):
            continue
        if last is None or t > last:
            last = t
    if last is not None:
        hours = max(0.0, (now - last).total_seconds() / 3600)
        r.signals.append(Signal("hours_since_beat", hours, BODY,
                                "heartbeat/data/heartbeat_log.jsonl", "h", None, 72.0, span=72.0))
        gap = float(HB_CONFIG["pulse_gap_hours"])
        if hours > gap:
            r.flags.append(Flag("missed_beat",
                                f"the heartbeat log hasn't moved for {hours:.0f} h; a pulse is due "
                                f"every day and over {gap:.0f} h counts as missed",
                                urgent=hours > 2 * gap))

    breaks = log.verify_chain()
    r.signals.append(Signal("log_chain_breaks", float(len(breaks)), BODY,
                            "heartbeat log hash chain", "lines", None, 1.0, span=1.0))
    if breaks:
        r.flags.append(Flag("log_chain_broken",
                            f"{len(breaks)} line(s) of the heartbeat log break the hash chain "
                            f"({breaks[0]})", urgent=True))

    # the latest save and the thread it carries
    try:
        saves = json.loads((data / HB_CONFIG["save_file"]).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        saves = []
    if isinstance(saves, list) and saves:
        latest = saves[-1]
        thread = str((latest.get("state") or {}).get("open_thread", ""))
        r.open_thread = thread
        if thread:
            r.notes.append(Signal("open_thread", 0.0, MEMORY,
                                  f"heartbeat save {latest.get('id')}", note=thread))
        if not latest.get("working"):
            try:
                written = to_local(latest["time"])
                days = max(0.0, (now - written).total_seconds() / 86400)
                r.signals.append(Signal("save_waiting_days", days, BODY,
                                        f"heartbeat save {latest.get('id')}", "days",
                                        kind="interest"))
            except (KeyError, ValueError):
                pass

    # was Sean here? (only ever a guess)
    candidates: list[tuple[Optional[dt.datetime], str]] = []
    if seam_text:
        st = seamlog.newest_stamp(seamlog.page_text(seam_text))
        if st is not None:
            candidates.append((_naive_local(st.when), f"ZERO NODE {st.kind} ({st.who.strip()})"))
    if use_git:
        c = newest_interactive_commit(repo)
        if c is not None:
            candidates.append((c[0], f"interactive commit ({c[1][:60]})"))
    when, via = seamlog.newest_sign(candidates)
    if when is not None:
        r.host_sign, r.host_via = when, via
        hours = max(0.0, (now - when).total_seconds() / 3600)
        r.signals.append(Signal("hours_since_host", hours, BODY, via, "h", kind="interest"))
        r.notes.append(Signal("host_present", hours, GUESS, via,
                              note="a stamp or commit shows a session ran and signed itself, "
                                   "not that Sean was in it"))

    inbox = repo / "keeper" / "inbox"
    if inbox.is_dir():
        n = len([p for p in inbox.glob("*.md") if p.name.lower() != "readme.md"])
        r.signals.append(Signal("inbox_notes", float(n), BODY, "keeper/inbox/", "notes",
                                kind="interest"))

    jfile = repo / "ledger" / "data" / "judgments.jsonl"
    if jfile.exists():
        try:
            states = ledger.replay(ledger.read(jfile))
            pend = [j for j in states.values() if j["status"] == "pending"]
            r.signals.append(Signal("judgments_pending", float(len(pend)), BODY,
                                    "ledger/data/judgments.jsonl", "judgments", kind="interest"))
            if pend:
                r.notes.append(Signal("judgment_pending", float(len(pend)), MEMORY,
                                      "ledger/data/judgments.jsonl",
                                      note=f"pending verification: {pend[0]['claim'][:100]}"))
        except (ValueError, KeyError) as err:
            r.notes.append(Signal("ledger_unreadable", 0.0, KNOWLEDGE, "ledger/data/judgments.jsonl",
                                  note=f"the ledger could not be read: {err}"))

    mail = data / "mailbox.jsonl"
    if mail.exists():
        lines = correspondence.read(mail)
        waiting = correspondence.waiting(lines)
        r.signals.append(Signal("letters_waiting", float(len(waiting)), BODY,
                                "heartbeat/data/mailbox.jsonl", "letters", kind="interest"))
        if waiting:
            w = waiting[0]
            r.notes.append(Signal("letter_waiting", float(len(waiting)), MEMORY,
                                  "heartbeat/data/mailbox.jsonl",
                                  note=f"a letter from {w['from']} waits: {w['title']}"))
    return r
