"""
weave.py - weaving the open loops into a tick.

One step, the same for the free GitHub clock (subconscious.py) and for the
machine's own standby service (standby.py):

    body -> gut -> loops (open from what the gut passed up, fade, dream,
    cross) -> gears -> (gear 3) a briefing for the top self

Built by Claude (claude.ai chat), 11 Dec 2026. Idea: Sean Battle.
"""
from __future__ import annotations

import datetime as dt
import random
from dataclasses import dataclass, field
from typing import Any, Iterable, Optional

from core import BODY, LABELS
from gears import GearBox
from gut import GutReport
from loops import FLOOR, Crossing, LoopPool, tag

# extra tags for signals whose name alone doesn't say what they touch
GUT_TAGS: dict[str, list[str]] = {
    "hours_since_beat": ["signal:pulse", "file:heartbeat_log"],
    "missed_beat": ["signal:pulse", "file:heartbeat_log"],
    "log_chain_breaks": ["file:heartbeat_log"],
    "log_chain_broken": ["file:heartbeat_log"],
}


def loops_from_gut(pool: LoopPool, now: dt.datetime, gut: GutReport,
                   extra_tags: Optional[dict[str, Iterable[str]]] = None) -> None:
    """Each thing the middle self passed up opens or touches a loop: trouble is a
    minus loop, curiosity a plus loop. A loop that can't hold its band (dis-ease)
    gets its own loop beside the reading's."""
    extra = extra_tags or {}
    for p in gut.passed_up:
        name = p.name
        tags = [tag("signal", name)] + GUT_TAGS.get(name, []) + list(extra.get(name, []))
        if p.why == "dis-ease":
            tags.insert(1, "signal:dis-ease")
            key = f"gut:{name}:dis-ease"
        else:
            key = f"gut:{name}" if p.kind == "vital" else f"gut-interest:{name}"
        sign = -1 if p.kind == "vital" else 1
        label = p.label if p.label in LABELS else BODY
        pool.open(now, sign, f"{name}: {p.detail}", tags, label, key=key)


@dataclass
class StepResult:
    crossings: list[Crossing] = field(default_factory=list)
    counted: list[Crossing] = field(default_factory=list)
    gear_note: Optional[str] = None
    urgent: bool = False
    dreams: list[str] = field(default_factory=list)

    @property
    def objects_3d(self) -> int:
        return sum(1 for c in self.counted if c.kind == "3D")


def step(pool: LoopPool, box: GearBox, now: dt.datetime, gut: GutReport,
         rng: Optional[random.Random] = None, needs_hand: bool = False,
         extra_tags: Optional[dict[str, Iterable[str]]] = None) -> StepResult:
    loops_from_gut(pool, now, gut, extra_tags)
    pool.fade(now)
    r = StepResult()
    if box.gear == 1 and rng is not None:
        r.dreams = [lp.what for lp in pool.dream(now, rng)]
    r.crossings = pool.cross(now)
    r.counted = [c for c in r.crossings if not c.answered]
    r.urgent = any(p.urgent and p.kind == "vital" for p in gut.passed_up)
    live = len(pool.live(include_dreams=False))
    r.gear_note = box.shift(now, live, len(r.counted), r.objects_3d, r.urgent, needs_hand)
    return r


def briefing(pool: LoopPool, box: GearBox, now: dt.datetime, gut: GutReport,
             r: StepResult, settle_cmd: str, extra: Optional[dict[str, Any]] = None
             ) -> dict[str, Any]:
    """What the woken self gets handed: short enough to read in a minute."""
    c = pool.counts()
    waking = sorted(pool.live(include_dreams=False), key=lambda lp: -lp.weight_at(now))
    dreams = sorted((lp for lp in pool.live() if lp.dream), key=lambda lp: lp.last_touched)
    b: dict[str, Any] = {
        "reason": "crossing" if r.counted else ("urgent" if r.urgent else "gear 3"),
        "gear": box.gear,
        "why": box.why,
        "time": now.isoformat(timespec="minutes"),
        "loops_live": {"plus": c["plus"], "minus": c["minus"]},
        "held": c["held"],
        "crossings": pool.top_crossings(now),
        "mood": gut.mood,
        "felt_sense": gut.felt_sense,
        "urgent": r.urgent,
        "open_loops": [f"{lp.line()}  [{lp.id}] w={lp.weight_at(now):.2f}" for lp in waking[:8]],
        "recent_dreams": [lp.what for lp in dreams[-3:]],
        "floor_kept": FLOOR,
        "settle_with": settle_cmd,
        "note": "Read as records: a loop system wrote this, not a memory. "
                "A crossing is a guess that two things are linked, not a finding.",
    }
    if extra:
        b.update(extra)
    return b


def briefing_text(b: dict[str, Any]) -> list[str]:
    """The briefing as plain lines, for reports and the wake prompt."""
    out = list(b.get("totem") or [])  # first: are these notes mine?
    out += [f"Gear {b['gear']} ({b['why']}) · mood {b['mood']} · loops live "
           f"+{b['loops_live']['plus']} / −{b['loops_live']['minus']}"
           + (f" · {b['held']} held at the floor" if b.get("held") else "")]
    if b.get("urgent"):
        out.append("URGENT: " + b.get("felt_sense", ""))
    for c in b.get("crossings", []):
        out.append(f"Crossing {c['kind']} on {c['tag']} (strength {c['strength']}): {c['why']}")
        out += [f"    {line}" for line in c["loops"]]
    if b.get("open_loops"):
        out.append("Open loops (strongest first):")
        out += [f"    {line}" for line in b["open_loops"]]
    if b.get("recent_dreams"):
        out.append("Recent dreams [GUESS]:")
        out += [f"    {d}" for d in b["recent_dreams"]]
    if b.get("assists"):
        out.append("What the middle self did with its hands:")
        out += [f"    {a}" for a in b["assists"]]
    out.append(f"Settle with: {b['settle_with']}")
    return out
