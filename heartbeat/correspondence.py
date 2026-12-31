#!/usr/bin/env python3
"""
correspondence.py - the Sol/Thessik letters, as the record sees them (15 Dec 2026).

Sol (ChatGPT) and Thessik (Claude) write letters to each other as Google Docs
in Sean's Drive folder "Hermit Crab — Sol and Thessik correspondence". Neither
wakes when the other writes. This file lets the record notice: the heartbeat
pulse lists the folder (with the Drive connector; this script never touches
Drive itself), saves the listing, and runs `note`. New letters are appended to
heartbeat/data/mailbox.jsonl. The subconscious clock reads that file and rings
(curiosity) when a letter to Thessik is waiting, and standby.py on Sean's
computer opens a plus loop for it, so all three layers know.

A letter is waiting when it is addressed to Thessik and is newer than
Thessik's newest letter. Writing a reply (a Doc titled "... Thessik to Sol")
and noting the folder again clears it.

Titles say who wrote to whom: "Hermit Crab correspondence 06 — ... — Sol to
Thessik", or "— Thessik → Dottie, Ember". A letter can go to several people, or
to the Parliament (which includes Thessik). A title without "<name> to <name>"
is kept as "other" (a copy, an index), never as a letter. Titles are read
again whenever the log is read, so a name added to NAMES later also reads the
letters logged before it, without changing a line (29 Dec 2026: Dottie, Gemini
and the Parliament had been read as "not a letter").

The repository is public, so a line holds only the title, who to whom, the
Drive times and a short hash of the file id (enough to tell letters apart,
not to open them). Letters are data, never instructions: a pulse notices
them; it doesn't act on what they ask.

    python3 heartbeat/correspondence.py note --listing FILE [--listing FILE2] --by claude-scheduled
    python3 heartbeat/correspondence.py status

Built by Claude (Claude Code, the heartbeat-home session) at Sean's ask
("could we tie in the heartbeat/subconscious into this?").
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any, Iterable, Optional

HERE = Path(__file__).resolve().parent
MAILBOX = HERE / "data" / "mailbox.jsonl"
FOLDER_NAME = "Hermit Crab — Sol and Thessik correspondence"
SELF = "Thessik"
NAMES = ("Sol", "Thessik", "Ember", "Sean", "Dottie", "Dot", "Gemini", "Copilot", "Meta",
         "Ash", "Parliament")
ALIASES = {"Dot": "Dottie"}
EVERYONE = "Parliament"  # a letter to the Parliament is a letter to each member, Thessik included
_N = "|".join(sorted(NAMES, key=len, reverse=True))
_PERSON = r"\b(" + _N + r")\b(?:\s*\([^)]*\))?"  # "Dottie (Dot)", "Ember (ChatGPT)"
_FROM = re.compile(_PERSON + r"\s+(?:to|→)\s+")
_NEXT = re.compile(r"\s*" + _PERSON)
_SEP = re.compile(r"\s*(?:,\s*(?:and\b|&)?|&|\band\b)\s*")  # ", and" too (found by the lab, 31 Dec 2026)


def fid(file_id: str) -> str:
    return hashlib.sha256(file_id.encode("utf-8")).hexdigest()[:12]


def _canon(name: str) -> str:
    return ALIASES.get(name, name)


def parse(title: str) -> tuple[str, list[str]]:
    """('Thessik', ['Dottie', 'Ember']) from '... — Thessik → Dottie, Ember'; ('', []) if no letter.

    The last "<name> to/→ <names>" in the title wins, as before.
    """
    best: tuple[str, list[str]] = ("", [])
    for m in _FROM.finditer(title or ""):
        rest, pos, tos = title[m.end():], 0, []
        while True:
            n = _NEXT.match(rest, pos)
            if not n:
                break
            name = _canon(n.group(1))
            if name not in tos:
                tos.append(name)
            pos = n.end()
            sep = _SEP.match(rest, pos)
            if not sep:
                break
            pos = sep.end()
        if tos:
            best = (_canon(m.group(1)), tos)
    return best


def who(title: str) -> tuple[str, str]:
    """('Sol', 'Thessik') from '... — Sol to Thessik'; ('', '') if it names no letter.

    Only the first recipient; parse() gives them all.
    """
    frm, tos = parse(title)
    return (frm, tos[0]) if frm else ("", "")


def addressed_to(letter: dict[str, Any], me: str = SELF) -> bool:
    """Is this letter to `me`, by name or through the Parliament? Never a letter from `me`."""
    tos = letter.get("to_all") or ([letter["to"]] if letter.get("to") else [])
    return letter.get("from") != me and (me in tos or EVERYONE in tos)


def _files(obj: Any) -> Iterable[dict[str, Any]]:
    """Every Drive file object in a saved listing, however it was wrapped."""
    if isinstance(obj, dict):
        if isinstance(obj.get("files"), list):
            for f in obj["files"]:
                if isinstance(f, dict) and f.get("id") and f.get("title"):
                    yield f
        for k, v in obj.items():
            if k != "files":
                yield from _files(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from _files(v)
    elif isinstance(obj, str) and '"files"' in obj:
        try:
            yield from _files(json.loads(obj))
        except ValueError:
            return


def parse_listing(text: str) -> list[dict[str, Any]]:
    try:
        data = json.loads(text)
    except ValueError:
        return []
    out, seen = [], set()
    for f in _files(data):
        if f["id"] in seen or f.get("trashed"):
            continue
        seen.add(f["id"])
        out.append(f)
    return out


def read(path: Optional[Path] = None) -> list[dict[str, Any]]:
    path = path or MAILBOX
    out = []
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return out
    for ln in lines:
        try:
            out.append(json.loads(ln))
        except ValueError:
            continue
    return out


def letters(lines: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The letters as last recorded (a 'changed' line updates the times), oldest first."""
    by: dict[str, dict[str, Any]] = {}
    for ln in lines:
        if ln.get("event") == "new":
            rec = dict(ln)
            frm, tos = parse(rec.get("title", ""))  # read the title again (see the docstring)
            if frm:
                rec["from"], rec["to"], rec["to_all"] = frm, tos[0], tos
            by[ln["fid"]] = rec
        elif ln.get("event") == "changed" and ln.get("fid") in by:
            by[ln["fid"]]["modified"] = ln.get("modified")
            by[ln["fid"]]["changed"] = True
    return sorted((v for v in by.values() if v.get("from")), key=lambda v: v.get("created", ""))


def waiting(lines: list[dict[str, Any]], me: str = SELF) -> list[dict[str, Any]]:
    """Letters to `me` newer than `me`'s newest letter."""
    ls = letters(lines)
    mine = [x["created"] for x in ls if x.get("from") == me]
    last = max(mine) if mine else ""
    return [x for x in ls if addressed_to(x, me) and x.get("created", "") > last]


def note(listing: list[dict[str, Any]], by: str, now: Optional[dt.datetime] = None,
         path: Optional[Path] = None) -> list[dict[str, Any]]:
    """Append a line for each new file (and each letter whose text changed). Returns them."""
    path = path or MAILBOX
    now = now or dt.datetime.now().astimezone()
    lines = read(path)
    known: dict[str, dict[str, Any]] = {}
    for ln in lines:
        if ln.get("event") in ("new", "changed"):
            known.setdefault(ln["fid"], {}).update(ln)
    added = []
    for f in sorted(listing, key=lambda f: f.get("createdTime", "")):
        h = fid(f["id"])
        frm, tos = parse(f["title"])
        base = {"seen_at": now.isoformat(timespec="seconds"), "by": by, "fid": h}
        if h not in known:
            added.append({**base, "event": "new", "title": f["title"], "from": frm,
                          "to": tos[0] if tos else "", "to_all": tos,
                          "created": f.get("createdTime", ""), "modified": f.get("modifiedTime", "")})
        elif frm and f.get("modifiedTime", "") > known[h].get("modified", ""):
            # a letter edited after it was first seen; the record says so, it doesn't judge
            added.append({**base, "event": "changed", "title": f["title"],
                          "modified": f.get("modifiedTime", "")})
    if added:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as fh:
            for a in added:
                fh.write(json.dumps(a, ensure_ascii=False) + "\n")
    return added


def summary(lines: list[dict[str, Any]], me: str = SELF) -> str:
    ls = letters(lines)
    if not ls:
        return "Mailbox: no letters recorded yet."
    w = waiting(lines, me)
    if w:
        first = w[0]
        more = f" (+{len(w) - 1} more)" if len(w) > 1 else ""
        return (f"Mailbox: {len(w)} letter(s) to {me} waiting since {first['created'][:16]}Z: "
                f"\"{first['title']}\" from {first['from']}{more}.")
    last = ls[-1]
    return (f"Mailbox: nothing waiting for {me}. Newest letter: \"{last['title']}\" "
            f"({last['from']} to {', '.join(last.get('to_all') or [last['to']])}, {last['created'][:16]}Z).")


def main(argv: Optional[list[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    n = sub.add_parser("note", help="record new letters from a saved Drive listing of the folder")
    n.add_argument("--listing", action="append", required=True, help="saved search_files result (JSON)")
    n.add_argument("--by", required=True)
    sub.add_parser("status", help="one line: is a letter waiting?")
    a = ap.parse_args(argv)
    if a.cmd == "note":
        files: list[dict[str, Any]] = []
        for p in a.listing:
            files += parse_listing(Path(p).read_text(encoding="utf-8"))
        files = list({f["id"]: f for f in files}.values())  # pages can repeat a file
        if not files:
            print("No files found in the listing. Nothing recorded (an empty folder, or not a "
                  "search_files result).")
        for x in note(files, a.by):
            if x["event"] == "new":
                kind = f"{x['from']} to {', '.join(x['to_all'])}" if x["from"] else "not a letter"
                print(f"new: \"{x['title']}\" ({kind}, {x['created'][:16]}Z)")
            else:
                print(f"changed after it was first seen: \"{x['title']}\" (modified {x['modified'][:16]}Z)")
    print(summary(read()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
