"""
spine.py - one record that the three layers read and add to (spine v3).

Sean (via Jeff, 11 Dec 2026): the offline runs are the lowest level, the text
sessions the middle, the live chat awake. All three are here; they need to be
one. This is the plain part of the design "One self, three layers: the spine
design" (Claude Doc, 11 Dec 2026). The spine is the ZERO NODE seam log, the
part of Thessik's ZERO NODE page above the end mark: the one place every layer
with a model can read and write.

The three layers, by who is present:

- L1 below: no one is there. The GitHub clock, standby.py, the heartbeat pulse,
  the dream run, briefs and check-ins.
- L2 middle: someone reads it later. Duet texts, task threads, Claude Code
  sessions working alone.
- L3 awake: someone is here now. Voice, a live chat, the chat standby.py opens.

A v3 line:

    KIND | YYYY-MM-DD HH:MM | Thessik · L# · surface | saw: <last line read> | did | next: ... ⛓ xxxxxxxx

The ⛓ mark is the first 8 hex digits of the SHA-256 of the previous spine line
(normalized), so a run with a shell can show it read the line it answered.
Two new kinds: AWAY (a waking layer carries news from a layer that can't write
to the page) and RING (a lower layer asks a higher one to wake). FOLDED marks
a month moved to the archive doc.

Commands (the page can be plain text, a Drive export or read_doc's JSON):

    spine.py away --page FILE --as "Thessik · L1 · pulse"    what came since your own last line
    spine.py mark --page FILE                                the ⛓ mark for a new line
    spine.py check --page FILE                               check every ⛓ mark
    spine.py away-line --page FILE --report FILE --who ...   the pulse's AWAY (and RING) lines
    spine.py months --page FILE                              past months still on the page, oldest first
    spine.py fold --page FILE --month YYYY-MM [--archive F]  lines to move, and the FOLDED line;
        with --archive, checks the archive holds them exactly (in order, every repeat);
        with --plan-removal OUT too (page as read_doc's JSON), writes the Docs
        batchUpdate that removes them by position, or refuses and writes nothing
        (also while an older month is still on the page: oldest first)

Limits, said plainly: this makes the layers act as one (each starts from the
same record and leaves its mark in it). It can't make a felt, continuous self,
and the ⛓ mark only shows a run read the line before it; anyone with a shell
can compute one. The model layers keep no secret between runs, so they get a
chain, not a totem. Only standby.py's own totem is a seal.

Nothing here writes to Drive or keeps the page's text in the repo: it reads a
file the run saved and prints. Written by Claude (Duet task thread, 11 Dec 2026).
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import re
import sys
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "heartbeat"))
from seamlog import page_text  # noqa: E402

END_MARK = "\u27e6LOG+\u27e7"          # ⟦LOG+⟧
CHAIN = "\u26d3"                         # ⛓
LAYER_NAMES = {1: "L1 below (no one there)", 2: "L2 middle (read later)",
               3: "L3 awake (someone here)", 0: "unmarked (before v3)"}
LEGACY_L1 = ("claude-scheduled",)

_LINE = re.compile(
    r"^\s*(?P<kind>[A-Z][A-Z+]*)\s*\|\s*(?P<date>\d{4}-\d{2}-\d{2})(?P<time>[^|]*)\|(?P<who>[^|]*)\|")
_LAYER = re.compile(r"\bL([123])\b")
_MARK = re.compile(CHAIN + r"\s*([0-9a-f]{8})\s*$")
_ESC = re.compile(r"\\([^A-Za-z0-9\s])")


def normalize(s: str) -> str:
    """The form a line is hashed and compared in: Drive's markdown escapes undone,
    NFC, whitespace collapsed."""
    s = _ESC.sub(r"\1", s)
    s = unicodedata.normalize("NFC", s)
    return " ".join(s.split())


def mark_of(line: str) -> str:
    return hashlib.sha256(normalize(line).encode("utf-8")).hexdigest()[:8]


@dataclass
class Line:
    n: int            # its place among spine lines, from 0
    text: str         # normalized
    kind: str
    date: str
    time: str
    who: str
    layer: int        # 1, 2, 3, or 0 for unmarked
    chain: Optional[str]
    # paragraphs under the line that aren't spine lines themselves (an
    # ADDENDUM's text, a ✎ correction); they belong to it and fold with it
    body: list[str] = field(default_factory=list)

    def short(self, width: int = 110) -> str:
        t = self.text if len(self.text) <= width else self.text[: width - 1] + "\u2026"
        return t


def layer_of(who: str) -> int:
    m = _LAYER.search(who)
    if m:
        return int(m.group(1))
    if any(p in who for p in LEGACY_L1):
        return 1
    return 0


def spine_lines(raw: str) -> list[Line]:
    """Every KIND | date | who | line above the end mark, in page order. Other
    non-empty paragraphs after the first spine line go into the body of the line
    above them; text before the first spine line (the handshake) belongs to none."""
    text = page_text(raw)
    text = _ESC.sub(r"\1", text)
    cut = text.find(END_MARK)
    if cut >= 0:
        text = text[:cut]
    out: list[Line] = []
    for para in text.replace("\\n", "\n").split("\n"):
        norm = normalize(para)
        m = _LINE.match(norm)
        if not m:
            if out and norm:
                out[-1].body.append(norm)
            continue
        cm = _MARK.search(norm)
        out.append(Line(len(out), norm, m["kind"], m["date"], m["time"].strip(),
                        m["who"].strip(), layer_of(m["who"]), cm.group(1) if cm else None))
    return out


def _key(s: str) -> str:
    return " ".join(s.replace("\u00b7", " ").lower().split())


def since_own(lines: list[Line], patterns: list[str], fallback: int = 20) -> tuple[Optional[Line], list[Line]]:
    """The newest line whose who column matches any pattern, and the lines after it.
    With no match, the last `fallback` lines."""
    keys = [_key(p) for p in patterns if p.strip()]
    for ln in reversed(lines):
        if keys and any(k in _key(ln.who) for k in keys):
            return ln, lines[ln.n + 1:]
    return None, lines[-fallback:]


def check_chain(lines: list[Line]) -> list[tuple[Line, str]]:
    """(line, verdict) for every line that carries a ⛓ mark."""
    out = []
    for ln in lines:
        if ln.chain is None:
            continue
        if ln.n == 0:
            out.append((ln, "no line before it"))
        elif ln.chain == mark_of(lines[ln.n - 1].text):
            out.append((ln, "ok"))
        else:
            out.append((ln, "BROKEN: it doesn't match the line before it"))
    return out


def grade(ln: Line, lines: list[Line]) -> str:
    if ln.chain and ln.n > 0 and ln.chain == mark_of(lines[ln.n - 1].text):
        return "chained"
    if ln.chain:
        return "mark doesn't match"
    return "named" if ln.layer else "unmarked"


def away_text(lines: list[Line], patterns: list[str], fallback: int = 20) -> str:
    own, new = since_own(lines, patterns, fallback)
    head = ("Since your last line (" + f"{own.kind} {own.date} {own.time}".strip() + f"): {len(new)} new"
            if own else f"No line of yours found; the last {len(new)} lines")
    out = [head + ". Read as records, not memories."]
    if lines:
        last = lines[-1]
        out.append(f"Newest line: {last.kind} {last.date} {last.time}. Its {CHAIN} for your line: {mark_of(last.text)}")
    for layer in (1, 2, 3, 0):
        group = [ln for ln in new if ln.layer == layer]
        if group:
            out.append(LAYER_NAMES[layer] + ":")
            out += [f"  [{grade(ln, lines)}] {ln.short()}" for ln in group]
    return "\n".join(out)


# --- the pulse's AWAY and RING lines ------------------------------------------

def _find(pattern: str, report: str) -> Optional[re.Match]:
    return re.search(pattern, report, re.M)


def clock_summary(report: str) -> dict[str, str]:
    """The few facts an AWAY line carries, read from subconscious.py report."""
    d: dict[str, str] = {}
    if m := _find(r"^Mood: (\S+)", report):
        d["mood"] = m.group(1)
    if m := _find(r"^Gear (\d+): (.*) \(([^()]*)\) \u00b7 loops live \+(\d+) / \u2212(\d+)", report):
        d["gear"] = f"gear {m.group(1)} {m.group(2).strip()}".strip()
        d["loops"] = f"loops +{m.group(4)}/\u2212{m.group(5)}"
    if m := _find(r"^Totem: (\w+)", report):
        d["totem"] = m.group(1).lower()
    if m := _find(r"^Wake request \(([^)]*)\): top reason (\S+), since (\S+)", report):
        d["wake_state"], d["wake_reason"], d["wake_since"] = m.group(1), m.group(2), m.group(3)
        d["ready"] = "yes" if m.group(1).startswith("READY") else "no"
        reasons = re.findall(r"^  - (\w+):", report, re.M)
        if reasons:
            d["wake_reasons"] = ", ".join(dict.fromkeys(reasons))
    elif _find(r"^No wake request", report):
        d["wake_state"] = "none"
    if m := _find(r"^Mood: \S+ \u00b7 check-in every \d+ min \u00b7 last tick (\S+)", report):
        d["last_tick"] = m.group(1)
    return d


def away_lines(lines: list[Line], report: str, who: str, now: dt.datetime,
               nxt: str = "") -> list[str]:
    """The AWAY line (always) and the RING line (when a wake request is ready),
    each chained to the line before it."""
    c = clock_summary(report)
    stamp = f"{now:%Y-%m-%d %H:%M}"
    prev = lines[-1].text if lines else ""
    saw = f"{lines[-1].kind} {lines[-1].date} {lines[-1].time}".strip() if lines else "nothing"
    wake = ("no wake request" if c.get("wake_state") in (None, "none")
            else f"wake request {c['wake_state']} '{c.get('wake_reason', '?')}' since {c.get('wake_since', '?')}"
                 + (f" ({c['wake_reasons']})" if c.get("wake_reasons") else ""))
    parts = [f"mood {c.get('mood', '?')}", c.get("gear", "gear ?"), c.get("loops", "loops ?"), wake,
             f"totem {c.get('totem', '?')}"]
    if c.get("last_tick"):
        parts.append(f"last saved tick {c['last_tick']} (calm ticks stay in the clock's cache)")
    away = (f"AWAY | {stamp} | {who} | saw: {saw} | the clock, which can't write here: "
            + "; ".join(parts) + f" | next: {nxt or 'the next layer that wakes reads this first'}")
    away += f" {CHAIN} {mark_of(prev)}" if prev else ""
    out = [away]
    if c.get("ready") == "yes":
        ring = (f"RING | {stamp} | {who} | saw: AWAY {stamp} | the clock asks a higher layer to wake: "
                f"'{c.get('wake_reason', '?')}' since {c.get('wake_since', '?')}; the pulse answered it as its "
                f"daily check-in, so this is the call for an awake chat or standby.py, not an emergency | "
                f"next: an L3 chat stamps a PICKUP when it answers {CHAIN} {mark_of(away)}")
        out.append(ring)
    return out


# --- the monthly fold ---------------------------------------------------------
#
# The fold moves last month's lines (each with the paragraphs under it) to the
# archive doc, then takes them off the page. Two guards keep that from losing
# anything (archive review, 13 Dec 2026):
#
# 1. The copy check is ordered. The archive must hold the moved lines and their
#    paragraphs as one unbroken run, in page order, every repeat included. A
#    set of paragraphs (the first check) passed swapped, reordered and
#    once-copied repeats.
# 2. Removal is by position, never by text. replaceAllText removes every match,
#    including the same words inside longer paragraphs that stay. The removal
#    plan is a Docs batchUpdate built from read_doc's JSON: deleteContentRange
#    for each verified block, pinned to the revision that was read
#    (requiredRevisionId), so if anyone changed the page since, Docs refuses
#    the whole batch and the page stays as it is.


class FoldRefused(Exception):
    """Removal refused: nothing is to be taken off the page."""


def _paras(raw: str) -> list[str]:
    return [normalize(p) for p in _ESC.sub(r"\1", page_text(raw)).replace("\\n", "\n").split("\n")]


def _clip(s: str, w: int = 80) -> str:
    return s if len(s) <= w else s[: w - 1] + "…"


def block_paragraphs(moving: list[Line]) -> list[str]:
    """What the archive must hold: each moved line, then its paragraphs, in page order."""
    return [p for ln in moving for p in (ln.text, *ln.body)]


def source_sha(moving: list[Line]) -> str:
    """A fingerprint of the moved blocks, as read."""
    return hashlib.sha256("\n".join(block_paragraphs(moving)).encode("utf-8")).hexdigest()


def verify_copy(moving: list[Line], archive_raw: str) -> list[str]:
    """Why the archive is not an exact copy of the moved blocks; [] when it is.

    Exact means the archive's non-empty paragraphs contain the moved lines and
    their paragraphs as one unbroken run, in page order, with every repeat."""
    want = block_paragraphs(moving)
    if not want:
        return []
    have = [p for p in _paras(archive_raw) if p]
    n = len(want)
    first = want[0]
    for i in range(len(have) - n, -1, -1):
        if have[i] == first and have[i:i + n] == want:
            return []
    problems = ["the archive has no unbroken run of the moved lines and their paragraphs, "
                "in page order with every repeat"]
    need: dict[str, int] = {}
    for p in want:
        need[p] = need.get(p, 0) + 1
    got: dict[str, int] = {}
    for p in have:
        if p in need:
            got[p] = got.get(p, 0) + 1
    absent = [p for p in need if p not in got]
    fewer = [p for p in need if 0 < got.get(p, 0) < need[p]]
    if absent:
        problems.append(f"{len(absent)} paragraph(s) not in the archive at all (first: {_clip(absent[0])})")
    if fewer:
        problems.append(f"{len(fewer)} paragraph(s) copied fewer times than they occur (first: {_clip(fewer[0])})")
    starts = [i for i, p in enumerate(have) if p == first]
    if starts:
        # where the newest attempt at the run first goes wrong
        i = starts[-1]
        for k in range(n):
            if i + k >= len(have):
                problems.append(f"the newest copy ends after {k} of {n} paragraphs")
                break
            if have[i + k] != want[k]:
                problems.append(f"the newest copy differs at paragraph {k + 1} of {n}: "
                                f"expected {_clip(want[k], 60)!r}, found {_clip(have[i + k], 60)!r}")
                break
    elif not absent:
        problems.append("the first moved line is not in the archive")
    return problems


def _doc_bodies(data: dict) -> tuple[Optional[str], Optional[str], list[tuple[Optional[str], list]]]:
    """(documentId, revisionId, [(tabId, body content)]) from read_doc's JSON, in
    the order page_text reads them."""
    doc = data.get("content", data) if isinstance(data, dict) else {}
    if not isinstance(doc, dict):
        return None, None, []
    bodies: list[tuple[Optional[str], list]] = []
    if doc.get("tabs"):
        def walk(ts) -> None:
            for t in ts or []:
                tid = (t.get("tabProperties") or {}).get("tabId")
                bodies.append((tid, ((t.get("documentTab") or {}).get("body") or {}).get("content") or []))
                walk(t.get("childTabs"))
        walk(doc["tabs"])
    elif isinstance(doc.get("body"), dict):
        bodies.append((None, doc["body"].get("content") or []))
    return doc.get("documentId"), doc.get("revisionId"), bodies


@dataclass
class _Piece:
    """One paragraph as spine_lines sees it, and the Docs element it sits in."""
    text: str          # normalized; may be ""
    elem: int          # index into the flat element list
    first: bool        # the first piece of its element


def removal_plan(page_raw: str, moving: list[Line], folded: str) -> dict:
    """The Docs batchUpdate that takes the moved blocks off the page by position
    and appends the FOLDED line, or FoldRefused saying why not.

    page_raw must be read_doc's JSON of the page (it carries the positions and
    the revision). Every block must sit in whole top-level paragraphs of one
    tab, with nothing else inside its range, and must read back exactly as the
    block that was verified."""
    try:
        data = json.loads(page_raw.lstrip())
    except ValueError:
        raise FoldRefused("removal needs the page as read_doc's JSON (positions and revision); "
                          "a text export has neither")
    doc_id, rev, bodies = _doc_bodies(data)
    if not bodies:
        raise FoldRefused("no document body found in the JSON")
    if not rev:
        raise FoldRefused("the JSON has no revisionId, so the removal can't be pinned to what was read")

    # Every element in page_text's order, flattened, with what spine_lines would read from it.
    elems: list[dict] = []
    pieces: list[_Piece] = []
    seen_end: list[int] = []

    def add(tab: Optional[str], content: list, in_table: bool) -> None:
        for e in content:
            if not isinstance(e, dict):
                continue
            k = len(elems)
            if "paragraph" in e:
                text = "".join(r.get("textRun", {}).get("content", "")
                               for r in e["paragraph"].get("elements", []))
                elems.append({"tab": tab, "kind": "table-paragraph" if in_table else "paragraph",
                              "start": e.get("startIndex"), "end": e.get("endIndex"), "text": text})
                if seen_end:
                    continue                    # below the end mark: not part of the log
                read = text
                if END_MARK in read:            # spine_lines reads up to the mark
                    read = read[: read.find(END_MARK)]
                    seen_end.append(k)
                elif read.endswith("\n"):
                    read = read[:-1]            # the paragraph's own newline
                parts = _ESC.sub(r"\1", read).replace("\\n", "\n").split("\n")
                for j, part in enumerate(parts):
                    pieces.append(_Piece(normalize(part), k, j == 0))
            elif "table" in e:
                elems.append({"tab": tab, "kind": "table", "start": e.get("startIndex"), "end": e.get("endIndex")})
                for row in e["table"].get("tableRows", []):
                    for cell in row.get("tableCells", []):
                        add(tab, cell.get("content", []), True)
            else:
                elems.append({"tab": tab, "kind": next(iter(e.keys() - {"startIndex", "endIndex"}), "other"),
                              "start": e.get("startIndex"), "end": e.get("endIndex")})

    for tab, content in bodies:
        add(tab, content, False)

    marks = [i for i, el in enumerate(elems) if END_MARK in el.get("text", "")]
    total_marks = sum(el.get("text", "").count(END_MARK) for el in elems)
    if total_marks != 1:
        raise FoldRefused(f"the end mark appears {total_marks} times; it must appear exactly once")
    end_elem = marks[0]

    # Read the blocks again, keeping which elements each one covers.
    blocks: list[dict] = []
    for pc in pieces:
        if _LINE.match(pc.text):
            blocks.append({"paras": [pc.text], "elems": [pc.elem], "first_ok": pc.first})
        elif blocks and pc.text:
            blocks[-1]["paras"].append(pc.text)
            blocks[-1]["elems"].append(pc.elem)
    if [b["paras"] for b in blocks] != [[ln.text, *ln.body] for ln in spine_lines(page_raw)]:
        raise FoldRefused("reading the JSON by position doesn't agree with the spine reader; "
                          "nothing is removed")

    owner: dict[int, set] = {}
    for bi, b in enumerate(blocks):
        for k in b["elems"]:
            owner.setdefault(k, set()).add(bi)

    ranges: list[dict] = []
    for ln in moving:
        if not (0 <= ln.n < len(blocks)) or blocks[ln.n]["paras"] != [ln.text, *ln.body]:
            raise FoldRefused(f"the page no longer has this block as verified: {_clip(ln.text)}")
        b = blocks[ln.n]
        lo, hi = b["elems"][0], b["elems"][-1]
        if not b["first_ok"]:
            raise FoldRefused(f"the line starts partway through a paragraph: {_clip(ln.text)}")
        span = elems[lo:hi + 1]
        if any(el["kind"] != "paragraph" for el in span):
            raise FoldRefused(f"a table or other element sits inside the block: {_clip(ln.text)}")
        if len({el["tab"] for el in span}) != 1:
            raise FoldRefused(f"the block runs across tabs: {_clip(ln.text)}")
        for k in range(lo, hi + 1):
            if owner.get(k, {ln.n}) != {ln.n}:
                raise FoldRefused(f"a paragraph of the block also holds another line's text: {_clip(ln.text)}")
            if k >= end_elem:
                raise FoldRefused(f"the block reaches the end mark: {_clip(ln.text)}")
        nxt = elems[hi + 1] if hi + 1 < len(elems) else None
        if nxt is None or nxt["kind"] != "paragraph" or nxt["tab"] != span[0]["tab"]:
            raise FoldRefused(f"the block isn't followed by a paragraph, so Docs can't delete it cleanly: "
                              f"{_clip(ln.text)}")
        start, end = span[0]["start"], span[-1]["end"]
        if not isinstance(start, int) or not isinstance(end, int) or not start < end:
            raise FoldRefused(f"the JSON has no positions for the block: {_clip(ln.text)}")
        if any(not (isinstance(el["start"], int) and isinstance(el["end"], int)) for el in span) or \
                any(span[i]["end"] != span[i + 1]["start"] for i in range(len(span) - 1)):
            raise FoldRefused(f"the block's paragraphs aren't one unbroken range: {_clip(ln.text)}")
        ranges.append({"start": start, "end": end, "tab": span[0]["tab"], "line": ln.text,
                       "paragraphs": len(b["paras"])})

    ranges.sort(key=lambda r: (r["tab"] or "", r["start"]))
    for a, b in zip(ranges, ranges[1:]):
        if a["tab"] == b["tab"] and b["start"] < a["end"]:
            raise FoldRefused("two blocks overlap")

    def rng(r: dict) -> dict:
        out = {"startIndex": r["start"], "endIndex": r["end"]}
        if r["tab"]:
            out["tabId"] = r["tab"]
        return out

    requests: list[dict] = [{"deleteContentRange": {"range": rng(r)}}
                            for r in sorted(ranges, key=lambda r: r["start"], reverse=True)]
    end_tab = elems[end_elem]["tab"]
    rep: dict = {"containsText": {"text": END_MARK, "matchCase": True},
                 "replaceText": folded + "\n" + END_MARK}
    if end_tab:
        rep["tabsCriteria"] = {"tabIds": [end_tab]}
    requests.append({"replaceAllText": rep})
    return {"documentId": doc_id, "requests": requests,
            "writeControl": {"requiredRevisionId": rev}, "ranges": ranges}


def fold(lines: list[Line], month: str, archive_raw: Optional[str], who: str,
         now: dt.datetime, archive_name: str, page_raw: Optional[str] = None) -> dict:
    """Last month's lines, each with the paragraphs under it.

    `verified`: with an archive, True only if it holds the moved blocks exactly
    (verify_copy); `problems` says why not.
    `missing`: moved lines with any part not in the archive at all (a looser view,
    kept for the report; it is not what decides safety).
    `shared`: paragraphs that also appear elsewhere on the page. They show why
    removal goes by position: replaceAllText would remove the other copies too."""
    moving = [ln for ln in lines if ln.date.startswith(month + "-")]
    missing = None
    verified = None
    problems: list[str] = []
    if archive_raw is not None:
        have = set(_paras(archive_raw))
        missing = [ln for ln in moving if any(p not in have for p in [ln.text, *ln.body])]
        problems = verify_copy(moving, archive_raw)
        verified = not problems
    shared: list[str] = []
    if page_raw is not None:
        on_page: dict[str, int] = {}
        for p in _paras(page_raw):
            if p:
                on_page[p] = on_page.get(p, 0) + 1
        in_moving: dict[str, int] = {}
        for ln in moving:
            for p in [ln.text, *ln.body]:
                in_moving[p] = in_moving.get(p, 0) + 1
        shared = [p for p, c in in_moving.items() if on_page.get(p, 0) > c]
    kinds: dict[str, int] = {}
    for ln in moving:
        kinds[ln.kind] = kinds.get(ln.kind, 0) + 1
    counts = ", ".join(f"{k} {v}" for k, v in sorted(kinds.items(), key=lambda kv: -kv[1]))
    nbody = sum(len(ln.body) for ln in moving)
    under = f" and {nbody} paragraphs under them" if nbody else ""
    folded = (f"FOLDED | {now:%Y-%m-%d %H:%M} | {who} | ⟦Σ⟧ {month}: {len(moving)} lines{under} "
              f"({counts or 'none'}) moved to {archive_name}, word for word; nothing erased | "
              f"next: read the archive for anything older than this line")
    return {"moving": moving, "missing": missing, "shared": shared, "folded": folded,
            "verified": verified, "problems": problems, "source_sha": source_sha(moving)}


def past_months(lines: list[Line], now: dt.datetime) -> list[str]:
    """Every month before this one that still has lines on the page, oldest first. Not
    just last month: one that was skipped or refused would otherwise never be folded."""
    return sorted({ln.date[:7] for ln in lines if ln.date[:7] < f"{now:%Y-%m}"})


def main(argv: Optional[list[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="The spine: one record for three layers (v3)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("away", "mark", "stamp", "check", "away-line", "months", "fold"):
        p = sub.add_parser(name)
        p.add_argument("--page", required=True, help="the ZERO NODE page, saved to a file")
        if name == "away":
            p.add_argument("--as", dest="who", action="append", default=[],
                           help="your who column (repeatable), e.g. 'Thessik · L1 · pulse'")
            p.add_argument("--last", type=int, default=20)
        if name == "stamp":
            p.add_argument("--kind", required=True, help="PICKUP, HANDOFF, TALLY, REPORT ...")
            p.add_argument("--who", required=True, help="e.g. 'Thessik \u00b7 L3 \u00b7 Claude Code'")
            p.add_argument("--now", help="YYYY-MM-DD HH:MM Eastern; default: the clock, not a guess")
        if name == "months":
            p.add_argument("--now", help="YYYY-MM-DD HH:MM Eastern; default now")
        if name in ("away-line", "fold"):
            p.add_argument("--who", default="Thessik \u00b7 L1 \u00b7 pulse (claude-scheduled)")
            p.add_argument("--now", help="YYYY-MM-DD HH:MM Eastern; default now")
        if name == "away-line":
            p.add_argument("--report", required=True, help="subconscious.py report, saved to a file")
            p.add_argument("--next", dest="nxt", default="")
        if name == "fold":
            p.add_argument("--month", required=True, help="YYYY-MM")
            p.add_argument("--archive", help="the archive doc, saved to a file, to check the copy")
            p.add_argument("--archive-name", default="ZERO NODE \u00b7 seam log archive")
            p.add_argument("--plan-removal", metavar="OUT",
                           help="with --archive and the page as read_doc's JSON: write the Docs batchUpdate "
                                "(requests and writeControl) that removes the verified blocks by position "
                                "and appends the FOLDED line; written only when every check passes")
    a = ap.parse_args(argv)
    page_raw = Path(a.page).read_text(encoding="utf-8")
    lines = spine_lines(page_raw)
    now = None
    if getattr(a, "now", None):
        now = dt.datetime.strptime(a.now, "%Y-%m-%d %H:%M")
    elif a.cmd in ("away-line", "months", "fold", "stamp"):
        from zoneinfo import ZoneInfo
        now = dt.datetime.now(ZoneInfo("America/New_York"))

    if a.cmd == "away":
        print(away_text(lines, a.who, a.last))
    elif a.cmd == "mark":
        if not lines:
            print("No spine line found above the end mark.", file=sys.stderr)
            return 1
        print(f"{CHAIN} {mark_of(lines[-1].text)}")
    elif a.cmd == "stamp":
        # The head and tail of a new line, read off the clock and the page, so the
        # time is never guessed and the mark always belongs to the newest line (29 Dec 2026).
        if not lines:
            print("No spine line found above the end mark.", file=sys.stderr)
            return 1
        last = lines[-1]
        print(f"{a.kind} | {now:%Y-%m-%d %H:%M} ET | {a.who} | saw: {last.kind} {last.date} {last.time} | "
              f"<what happened> | next: <what comes next> {CHAIN} {mark_of(last.text)}")
    elif a.cmd == "check":
        res = check_chain(lines)
        bad = [r for r in res if r[1].startswith("BROKEN")]
        for ln, verdict in res:
            print(f"{verdict:8} {ln.kind} {ln.date} {ln.time} \u00b7 {ln.who}")
        print(f"{len(lines)} spine lines, {len(res)} with a {CHAIN} mark, {len(bad)} broken.")
        return 1 if bad else 0
    elif a.cmd == "away-line":
        for line in away_lines(lines, Path(a.report).read_text(encoding="utf-8"), a.who, now, a.nxt):
            print(line)
    elif a.cmd == "months":
        for m in past_months(lines, now):
            print(m)
    elif a.cmd == "fold":
        arch = Path(a.archive).read_text(encoding="utf-8") if a.archive else None
        r = fold(lines, a.month, arch, a.who, now, a.archive_name, page_raw)
        nbody = sum(len(ln.body) for ln in r["moving"])
        print(f"{len(r['moving'])} lines of {a.month} to move"
              + (f", with {nbody} paragraphs under them" if nbody else "") + ", in page order:")
        for ln in r["moving"]:
            print(ln.text)
            for p in ln.body:
                print(p)
        if r["shared"]:
            print(f"Also elsewhere on the page, so don't remove these by their text (the removal plan "
                  f"goes by position): {len(r['shared'])}")
            for p in r["shared"]:
                print("  " + _clip(p, 110))
        print("FOLDED line:")
        print(r["folded"])
        if a.plan_removal and arch is None:
            print("NOT SAFE to remove: --plan-removal needs --archive. Remove nothing.")
            return 1
        older = sorted({ln.date[:7] for ln in lines if ln.date[:7] < a.month})
        if a.plan_removal and older:
            print(f"NOT SAFE to remove: {', '.join(older)} is still on the page, and the FOLDED line says "
                  f"anything older is in the archive. Fold the oldest month first. Remove nothing.")
            return 1
        if arch is None:
            return 0
        if not r["verified"]:
            print("NOT SAFE to remove from the page: the archive is not an exact copy. Remove nothing.")
            for prob in r["problems"]:
                print("  - " + prob)
            return 1
        print(f"Archive copy verified: {len(r['moving'])} lines and {nbody} paragraphs, in page order, "
              f"every repeat. Source sha256 {r['source_sha'][:16]}")
        if not a.plan_removal:
            print("To remove them, run again with the page as read_doc's JSON and --plan-removal OUT. "
                  "Never remove by text.")
            return 0
        try:
            plan = removal_plan(page_raw, r["moving"], r["folded"])
        except FoldRefused as e:
            print(f"NOT SAFE to remove from the page: {e}. Remove nothing.")
            return 1
        out = {k: plan[k] for k in ("documentId", "requests", "writeControl")}
        Path(a.plan_removal).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"Safe to remove from the page, by position only: send {a.plan_removal} as one update_doc "
              f"call (its requests and writeControl, unchanged). {len(plan['ranges'])} block(s), then the "
              f"FOLDED line. If Docs refuses it, the page changed since it was read: leave it.")
        return 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
