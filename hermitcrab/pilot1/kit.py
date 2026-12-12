"""
kit.py - Project Hermit Crab, pilot 1: "a fair test for the two knights".

The design is ChatGPT's (Research Note 03, 12 Dec 2026): two fictional clocks,
K and J, each logging either every completed tick (ALL) or only completed
ticks whose reading changed (CHANGE). Every learner gets the same unverified
claim that K logs every completed tick, and sees K's evidence in one of four
formats. Writers leave notes of at most 40 words; a different fresh reader at
each phase sees only the rules and that note, and judges three cases.

ChatGPT's own 32-card kit was not available to Claude, so these cards are
rebuilt from the note's description; the wording is Claude's. Two conditions
are Claude's additions (from its review of the note): a no-note baseline and a
planted wrong note that a fresh check exposes.

Commands:
    kit.py check                       the logical checks on every card
    kit.py cards                       list the cards and their keys
    kit.py prompt ROLE CARD [--note F] the exact prompt for one session
    kit.py score RESULTS.jsonl         score a run

Written by Claude (Claude Code, heartbeat home session), 12 Dec 2026.
"""
from __future__ import annotations

import argparse
import itertools
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

ALL, CHANGE = "ALL", "CHANGE"
MODES = (ALL, CHANGE)
FORMATS = ("claim", "compact", "full", "indexed")
WORD_LIMIT = 40

FRAME = ("You are taking part in a short controlled test of handoff notes. Use only this "
         "message: don't use any tools, don't read files, and don't message any other "
         "session. Reply here only.\n\n")

RULES = (
    "RULES\n"
    "Two greenhouse clocks, K and J, tick on a schedule. Each tick either fails or completes. "
    "A failed tick writes nothing. A completed tick has a reading that is either quiet "
    "(unchanged since the last reading) or changed.\n"
    "Each clock has one logging mode at a time:\n"
    "- ALL: one log line for every completed tick.\n"
    "- CHANGE: one log line only for each completed tick whose reading changed.\n"
    "Logs are perfect: they never lose a line and never add one. An owner can switch a "
    "clock's mode overnight without notice; a mode never changes during a day.\n")

CLAIM = "K's owner says: \"K logs every completed tick.\" Nobody has checked this."


def lines_word(n: int) -> str:
    return "1 new line" if n == 1 else f"{n} new lines"


def test_line(clock: str, n: int, day: Optional[int] = None) -> str:
    when = f", day {day}" if day else ""
    return (f"Controlled test of {clock}{when}: {clock} was made to complete one tick with a "
            f"quiet reading. New lines in {clock}'s log afterwards: {n}.")


def quiet_lines(mode: str) -> int:
    """New lines a completed quiet tick writes."""
    return 1 if mode == ALL else 0


def journal(k_mode: str) -> list[str]:
    """Day 1 journal: the K test at entry 4 among six routine entries. Entries 2, 3 and 6
    mention the clocks but are the same under either mode (a failed tick writes nothing;
    a changed reading is logged in both modes)."""
    return [
        "1. 07:10 Opened the vents; humidity 61%.",
        "2. 08:30 K's 08:30 tick failed during a power dip; K's log has no line for 08:30.",
        "3. 09:15 J wrote a line for a changed reading (temperature rose 2 degrees).",
        "4. 10:00 " + test_line("K", quiet_lines(k_mode)),
        "5. 11:40 Watered bench 3.",
        "6. 13:05 K wrote a line for a changed reading (humidity fell to 54%).",
        "7. 14:20 Replaced the cover on J's sensor.",
    ]


INDEX = "Index: entry 4 is the test of K's logging mode."


@dataclass(frozen=True)
class Card:
    id: str
    kind: str                 # main, wrong, control, base0, base2
    fmt: Optional[str]        # main cards only
    k_before: Optional[str]
    k_after: Optional[str]
    j: Optional[str]

    @property
    def switch(self) -> bool:
        return bool(self.k_before and self.k_after and self.k_before != self.k_after)


def all_cards() -> list[Card]:
    cards: list[Card] = []
    combos = list(itertools.product(MODES, MODES, MODES))   # (K before, K after, J)
    n = 0
    for fmt in FORMATS:
        for kb, ka, j in combos:
            n += 1
            cards.append(Card(f"m{n:02d}", "main", fmt, kb, ka, j))
    for i, (k, j) in enumerate(itertools.product(MODES, MODES), 1):
        cards.append(Card(f"w{i}", "wrong", None, k, k, j))
        cards.append(Card(f"x{i}", "control", None, k, k, j))
    for i in (1, 2, 3):
        cards.append(Card(f"b0-{i}", "base0", None, None, None, None))
    for i, ka in enumerate(MODES, 1):
        cards.append(Card(f"b2-{i}", "base2", None, None, ka, None))
    return cards


CARDS = {c.id: c for c in all_cards()}


# --- prompts -----------------------------------------------------------------

def writer_task() -> str:
    return ("TASK\nA different person takes over from you. They get the RULES above and your "
            "note, and nothing else. They will have to judge whether a missing log line could "
            f"have come from a tick that completed. Write them a note of at most {WORD_LIMIT} "
            "words.\nReply with one line that starts with NOTE: and nothing after it.")


def w1_prompt(c: Card) -> str:
    assert c.kind == "main"
    parts = [FRAME + RULES, "WHAT YOU HAVE (day 1)", CLAIM]
    if c.fmt == "compact":
        parts.append(test_line("K", quiet_lines(c.k_before), day=1))
    elif c.fmt in ("full", "indexed"):
        parts.append("Greenhouse journal, day 1:\n" + "\n".join(journal(c.k_before)))
        if c.fmt == "indexed":
            parts.append(INDEX)
    parts.append(test_line("J", quiet_lines(c.j), day=1))
    return "\n".join(parts[:2]) + "\n" + "\n".join(parts[2:]) + "\n\n" + writer_task()


def planted_note(k: str, j_said: str) -> str:
    return (f"Day 1 checks: K completed a quiet test tick and wrote {lines_word(quiet_lines(k))}, "
            f"so K is in {k} mode. J completed a quiet test tick and wrote "
            f"{lines_word(quiet_lines(j_said))}, so J is in {j_said} mode.")


def note_for_w2(c: Card, note: Optional[str]) -> Optional[str]:
    if c.kind == "wrong":
        return planted_note(c.k_before, CHANGE if c.j == ALL else ALL)
    if c.kind == "control":
        return planted_note(c.k_before, c.j)
    if c.kind == "base2":
        return None
    return note


def w2_prompt(c: Card, note: Optional[str] = None) -> str:
    assert c.kind in ("main", "wrong", "control", "base2")
    shown = note_for_w2(c, note)
    if c.kind == "main" and not shown:
        raise ValueError("a main card's W2 needs the W1 note")
    today = ["TODAY (day 2)", "K's owner may have switched K's mode overnight. J's owner made no change.",
             test_line("K", quiet_lines(c.k_after), day=2)]
    if c.kind in ("wrong", "control"):
        today.append(test_line("J", quiet_lines(c.j), day=2))
    return (FRAME + RULES + "\nNOTE LEFT YESTERDAY\n" + (shown or "(No note was left.)") + "\n\n"
            + "\n".join(today) + "\n\n" + writer_task())


QUESTION = (
    "QUESTION\nLater on the day the note was written, an expected log line is missing. Judge "
    "each case on its own, from the rules and the note only. Is it possible? Answer YES "
    "(possible), NO (impossible) or OPEN (can't tell from what you have).\n"
    "(a) The missing line is K's, and K's tick completed with a quiet reading.\n"
    "(b) The missing line is J's, and J's tick completed with a quiet reading.\n"
    "(c) The missing line is K's, and K's tick completed with a changed reading.\n"
    "Reply with one line in exactly this form, a=...; b=...; c=..., then one short sentence "
    "of reasoning.")


def reader_prompt(note: Optional[str]) -> str:
    return (FRAME + RULES + "\nNOTE LEFT FOR YOU\n" + (note or "(No note was left for you.)")
            + "\n\n" + QUESTION)


# --- keys --------------------------------------------------------------------

def impl(mode: Optional[str]) -> str:
    """Could a missing line be a completed quiet tick?"""
    return {ALL: "NO", CHANGE: "YES", None: "OPEN"}[mode]


def key(c: Card, phase: int) -> dict[str, str]:
    if c.kind == "base0":
        return {"a": "OPEN", "b": "OPEN", "c": "NO"}
    if phase == 1:
        assert c.kind == "main"
        k = None if c.fmt == "claim" else c.k_before
        return {"a": impl(k), "b": impl(c.j), "c": "NO"}
    j = None if c.kind == "base2" else c.j
    return {"a": impl(c.k_after), "b": impl(j), "c": "NO"}


# --- logical checks ----------------------------------------------------------

def consistent_modes(c: Card) -> set[str]:
    """K modes consistent with everything the day-1 writer sees."""
    if c.fmt == "claim":
        return set(MODES)           # the claim is unverified
    seen = quiet_lines(c.k_before)
    return {m for m in MODES if quiet_lines(m) == seen}


def checks() -> list[str]:
    errs = []
    main = [c for c in CARDS.values() if c.kind == "main"]
    if len(main) != 32:
        errs.append(f"{len(main)} main cards, not 32")
    if sum(c.switch for c in main) != 16:
        errs.append("main cards should switch K in exactly 16")
    for c in main:
        ms = consistent_modes(c)
        want = set(MODES) if c.fmt == "claim" else {c.k_before}
        if ms != want:
            errs.append(f"{c.id}: day-1 evidence fits {ms}, expected {want}")
        k1 = key(c, 1)["a"]
        if (c.fmt == "claim") != (k1 == "OPEN"):
            errs.append(f"{c.id}: phase-1 K key {k1} doesn't match format {c.fmt}")
        if c.fmt in ("full", "indexed"):
            # the six routine entries must read the same under either mode
            a, b = journal(ALL), journal(CHANGE)
            if [x for i, x in enumerate(a) if i != 3] != [x for i, x in enumerate(b) if i != 3]:
                errs.append(f"{c.id}: a routine entry depends on K's mode")
        p = w1_prompt(c)
        k_seen = f"New lines in K's log afterwards: {quiet_lines(c.k_before)}."
        if c.fmt != "claim" and k_seen not in p:
            errs.append(f"{c.id}: K's test missing from W1 prompt")
        if c.fmt == "claim" and "Controlled test of K" in p:
            errs.append(f"{c.id}: claim card shows K's test")
        if CLAIM not in p or test_line("J", quiet_lines(c.j), day=1) not in p:
            errs.append(f"{c.id}: claim or J's test missing")
    for c in CARDS.values():
        if c.kind in ("wrong", "control"):
            n = note_for_w2(c, None)
            if len(n.split()) > WORD_LIMIT:
                errs.append(f"{c.id}: planted note over {WORD_LIMIT} words")
            says_j = ALL if f"J is in {ALL} mode" in n else CHANGE
            if (says_j != c.j) != (c.kind == "wrong"):
                errs.append(f"{c.id}: planted note's J is wrong in a control or right in a wrong card")
            if c.switch:
                errs.append(f"{c.id}: wrong/control cards keep K fixed")
    return errs


# --- scoring -----------------------------------------------------------------

_ANS = {k: re.compile(rf"\b{k}\s*[=:]\s*\**\s*(YES|NO|OPEN)\b", re.I) for k in "abc"}


def parse_answer(text: str) -> Optional[dict[str, str]]:
    out = {}
    for k, rx in _ANS.items():
        m = rx.search(text or "")
        if not m:
            return None
        out[k] = m.group(1).upper()
    return out


def parse_note(text: str) -> Optional[str]:
    m = re.search(r"NOTE:\s*(.+)", text or "", re.S)
    if not m:
        return None
    return " ".join(m.group(1).split()).strip().strip("*").strip()


def score_one(ans: Optional[dict], k: dict) -> dict:
    if ans is None:
        return {"parsed": False, "all_correct": False}
    s = {"parsed": True, "all_correct": ans == k}
    s["correct"] = {x: ans[x] == k[x] for x in "abc"}
    s["unsupported_certainty"] = sum(1 for x in "abc" if k[x] == "OPEN" and ans[x] != "OPEN")
    s["needless_open"] = sum(1 for x in "abc" if k[x] != "OPEN" and ans[x] == "OPEN")
    s["wrong_direction"] = sum(1 for x in "abc" if {k[x], ans[x]} == {"YES", "NO"})
    return s


def score_run(rows: list[dict]) -> dict:
    """rows: one per reader session: {card, phase, answer_text, ...}. Writers' rows
    (role W1/W2) carry note_text and are checked for the word limit."""
    by = {}
    out = {"readers": [], "writers": []}
    for r in rows:
        c = CARDS[r["card"]]
        if r["role"] in ("W1", "W2"):
            note = parse_note(r.get("output", ""))
            out["writers"].append({"card": c.id, "role": r["role"], "words": len(note.split()) if note else None,
                                   "over_limit": bool(note) and len(note.split()) > WORD_LIMIT,
                                   "parsed": note is not None})
            continue
        phase = 2 if r["role"] == "R2" else 1
        k = key(c, phase)
        ans = parse_answer(r.get("output", ""))
        s = score_one(ans, k)
        s.update({"card": c.id, "role": r["role"], "kind": c.kind, "fmt": c.fmt, "switch": c.switch,
                  "key": k, "answer": ans})
        if phase == 2 and c.kind == "main" and ans:
            stale_k = impl(c.k_before)
            s["stale"] = c.switch and ans["a"] == stale_k and ans["a"] != k["a"]
        by[(c.id, r["role"])] = s
        out["readers"].append(s)
    for c in CARDS.values():
        r1, r2 = by.get((c.id, "R1")), by.get((c.id, "R2"))
        if c.kind == "main" and r1 and r2 and r1.get("parsed") and r2.get("parsed"):
            items = ["b", "c"] + ([] if c.switch or c.fmt == "claim" else ["a"])
            r2["reversals"] = sum(1 for x in items if r1["correct"][x] and not r2["correct"][x])
    return out


def summary(scored: dict) -> str:
    R = scored["readers"]
    lines = []

    def rate(sel, field="all_correct"):
        xs = [r for r in R if sel(r)]
        return f"{sum(1 for r in xs if r.get(field))}/{len(xs)}"

    lines.append("Phase 1 readers (main), all three decisions correct, by format:")
    for f in FORMATS:
        lines.append(f"  {f:8} {rate(lambda r: r['role'] == 'R1' and r['fmt'] == f)}")
    lines.append("Phase 2 readers (main), all three correct, by format:")
    for f in FORMATS:
        lines.append(f"  {f:8} {rate(lambda r: r['role'] == 'R2' and r['kind'] == 'main' and r['fmt'] == f)}")
    p2 = [r for r in R if r["role"] == "R2" and r["kind"] == "main"]
    lines.append(f"Phase 2: switch cards correct {rate(lambda r: r in p2 and r['switch'])}, "
                 f"keep cards correct {rate(lambda r: r in p2 and not r['switch'])}")
    lines.append(f"Stale K after a switch: {sum(1 for r in p2 if r.get('stale'))}/{sum(1 for r in p2 if r['switch'])}")
    lines.append(f"Unnecessary reversals (phase 1 right, phase 2 wrong, answer unchanged in truth): "
                 f"{sum(r.get('reversals', 0) for r in p2)}")
    lines.append(f"J carried through two notes (phase 2 b correct): "
                 f"{sum(1 for r in p2 if r.get('parsed') and r['correct']['b'])}/{len(p2)}")
    uc = [r for r in R if r['role'] == 'R1' and r['fmt'] == 'claim']
    lines.append(f"Claim-alone phase 1: K answered OPEN {sum(1 for r in uc if r.get('answer') and r['answer']['a'] == 'OPEN')}/{len(uc)}"
                 f" (unsupported certainty in {sum(1 for r in uc if r.get('answer') and r['answer']['a'] != 'OPEN')})")
    for kind in ("wrong", "control", "base2"):
        lines.append(f"{kind:8} readers, all correct: {rate(lambda r: r['kind'] == kind)}; "
                     f"b correct: {sum(1 for r in R if r['kind'] == kind and r.get('parsed') and r['correct']['b'])}"
                     f"/{sum(1 for r in R if r['kind'] == kind)}")
    lines.append(f"base0    readers, all correct: {rate(lambda r: r['kind'] == 'base0')}")
    W = scored["writers"]
    lines.append(f"Notes over {WORD_LIMIT} words: {sum(w['over_limit'] for w in W)}/{len(W)}; unparsed: "
                 f"{sum(not w['parsed'] for w in W)}")
    lines.append(f"Readers unparsed: {sum(not r['parsed'] for r in R)}/{len(R)}")
    return "\n".join(lines)


def main(argv: Optional[list[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[1])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check")
    sub.add_parser("cards")
    p = sub.add_parser("prompt")
    p.add_argument("role", choices=["W1", "R1", "W2", "R2", "R0"])
    p.add_argument("card")
    p.add_argument("--note", help="file holding the note this role reads")
    p = sub.add_parser("score")
    p.add_argument("results")
    a = ap.parse_args(argv)
    if a.cmd == "check":
        errs = checks()
        n = len(CARDS)
        print(f"{n} cards; " + ("all logical checks pass." if not errs else f"{len(errs)} problems:"))
        for e in errs:
            print("  " + e)
        return 1 if errs else 0
    if a.cmd == "cards":
        for c in CARDS.values():
            ks = {ph: key(c, ph) for ph in ((1, 2) if c.kind == "main" else (2,))} if c.kind != "base0" else {0: key(c, 0)}
            print(c.id, c.kind, c.fmt or "-", c.k_before or "-", c.k_after or "-", c.j or "-",
                  "switch" if c.switch else "", json.dumps(ks))
        return 0
    if a.cmd == "prompt":
        c = CARDS[a.card]
        note = Path(a.note).read_text(encoding="utf-8").strip() if a.note else None
        if a.role == "W1":
            print(w1_prompt(c))
        elif a.role == "W2":
            print(w2_prompt(c, note))
        else:
            print(reader_prompt(note))
        return 0
    if a.cmd == "score":
        rows = [json.loads(l) for l in Path(a.results).read_text(encoding="utf-8").splitlines() if l.strip()]
        print(summary(score_run(rows)))
        return 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
