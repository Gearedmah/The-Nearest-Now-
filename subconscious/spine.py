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
    spine.py fold --page FILE --month YYYY-MM [--archive F]  lines to move, and the FOLDED line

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

def _paras(raw: str) -> list[str]:
    return [normalize(p) for p in page_text(_ESC.sub(r"\1", raw)).replace("\\n", "\n").split("\n")]


def fold(lines: list[Line], month: str, archive_raw: Optional[str], who: str,
         now: dt.datetime, archive_name: str, page_raw: Optional[str] = None) -> dict:
    """Last month's lines, each with the paragraphs under it.

    `missing`: moved lines with any part not yet in the archive.
    `shared`: paragraphs that also appear elsewhere on the page. Removing those by
    their text (replaceAllText) would remove the other copies too, so they must be
    removed by position or left in place."""
    moving = [ln for ln in lines if ln.date.startswith(month + "-")]
    missing = None
    if archive_raw is not None:
        have = set(_paras(archive_raw))
        missing = [ln for ln in moving if any(p not in have for p in [ln.text, *ln.body])]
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
    folded = (f"FOLDED | {now:%Y-%m-%d %H:%M} | {who} | \u27e6\u03a3\u27e7 {month}: {len(moving)} lines{under} "
              f"({counts or 'none'}) moved to {archive_name}, word for word; nothing erased | "
              f"next: read the archive for anything older than this line")
    return {"moving": moving, "missing": missing, "shared": shared, "folded": folded}


def main(argv: Optional[list[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="The spine: one record for three layers (v3)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("away", "mark", "check", "away-line", "fold"):
        p = sub.add_parser(name)
        p.add_argument("--page", required=True, help="the ZERO NODE page, saved to a file")
        if name == "away":
            p.add_argument("--as", dest="who", action="append", default=[],
                           help="your who column (repeatable), e.g. 'Thessik · L1 · pulse'")
            p.add_argument("--last", type=int, default=20)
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
    a = ap.parse_args(argv)
    page_raw = Path(a.page).read_text(encoding="utf-8")
    lines = spine_lines(page_raw)
    now = None
    if getattr(a, "now", None):
        now = dt.datetime.strptime(a.now, "%Y-%m-%d %H:%M")
    elif a.cmd in ("away-line", "fold"):
        from zoneinfo import ZoneInfo
        now = dt.datetime.now(ZoneInfo("America/New_York"))

    if a.cmd == "away":
        print(away_text(lines, a.who, a.last))
    elif a.cmd == "mark":
        if not lines:
            print("No spine line found above the end mark.", file=sys.stderr)
            return 1
        print(f"{CHAIN} {mark_of(lines[-1].text)}")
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
        if r["missing"] is not None:
            print(f"Missing from the archive: {len(r['missing'])}"
                  + (". Copy them before removing anything." if r["missing"] else ". Safe to remove from the page."))
            for ln in r["missing"]:
                print("  " + ln.short())
        if r["shared"]:
            print(f"Also elsewhere on the page, so don't remove these by their text (that would remove "
                  f"the other copies too); remove them by position, or leave them: {len(r['shared'])}")
            for p in r["shared"]:
                print("  " + (p if len(p) <= 110 else p[:109] + "…"))
        print("FOLDED line:")
        print(r["folded"])
        return 1 if r["missing"] else 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
