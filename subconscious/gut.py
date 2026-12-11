"""
gut.py - the middle self: where the body's reports arrive half-aware.

The middle self doesn't think and doesn't watch anything closely. It feels
each reading against what normal feels like (core.NormalSense) and passes up
only what feels off:

    off normal     a reading outside its learned normal for `persist` ticks
                   in a row (one odd reading is a twitch, not a feeling)
    near a limit   a reading in the outer edge of its hard band; passed up
                   at once, no waiting
    drifting       a reading heading for its floor or ceiling fast enough to
                   reach it within `horizon_h`
    dis-ease       a loop that can't hold its band; passed up at once
    a rule fired   a KNOWLEDGE flag from the record (a missed beat, a broken
                   log chain)

Everything else is "all's well", which is not a message.

It also keeps a mood, so the body colours the thinking instead of only
raising alarms (the sketch's "hunger makes you short"):

    calm     nothing off. The top self may wander and create.
    uneasy   something off-normal. Be careful and look at it first.
    unwell   near a limit, dis-ease, or an urgent rule. Keep it short,
             deal with the body first.

Written by Claude (Claude Code session, 10 Dec 2026). Idea: Sean Battle.
"""
from __future__ import annotations

import datetime as dt
from dataclasses import dataclass, field
from typing import Any, Optional

from core import BODY, KNOWLEDGE, Feeling, NormalSense, Signal


@dataclass
class PassedUp:
    name: str
    why: str            # "off normal", "near limit", "drifting", "dis-ease", "rule"
    kind: str           # "vital" -> trouble; "interest" -> curiosity
    label: str
    source: str
    funk: float
    urgent: bool
    detail: str

    def to_dict(self) -> dict[str, Any]:
        return {k: (round(v, 3) if isinstance(v, float) else v) for k, v in self.__dict__.items()}


@dataclass
class GutReport:
    time: dt.datetime
    passed_up: list[PassedUp]
    mood: str
    funk: float          # the strongest funk among vital signs
    felt_sense: str
    bias: dict[str, Any]

    @property
    def all_well(self) -> bool:
        return not self.passed_up

    def to_dict(self) -> dict[str, Any]:
        return {
            "time": self.time.isoformat(timespec="seconds"),
            "mood": self.mood, "funk": round(self.funk, 3),
            "felt_sense": self.felt_sense, "bias": self.bias,
            "passed_up": [p.to_dict() for p in self.passed_up],
        }


BIAS = {
    "calm": {"pace": "free", "say": "All's well. Free to wander, create, or rest."},
    "uneasy": {"pace": "careful", "say": "Something feels off. Look at it before anything else."},
    "unwell": {"pace": "short", "say": "The body is struggling. Keep it short and tend it first."},
}


@dataclass
class MiddleSelf:
    sense: NormalSense = field(default_factory=NormalSense)
    persist: int = 2
    horizon_h: float = 2.0
    off_streak: dict[str, int] = field(default_factory=dict)
    last: dict[str, tuple[str, float]] = field(default_factory=dict)  # name -> (iso time, value)

    def feel(
        self,
        now: dt.datetime,
        signals: list[Signal],
        dis_eases: Optional[list[str]] = None,
        flags: Optional[list[Any]] = None,
    ) -> GutReport:
        up: list[PassedUp] = []
        vital_funk = 0.0
        for s in signals:
            f = self.sense.feel(s)
            if s.kind == "vital":
                vital_funk = max(vital_funk, f.funk)
            item = self._judge(now, s, f)
            if item is not None:
                up.append(item)
            self.sense.learn(s, f)
            self.last[s.name] = (now.isoformat(), s.value)
        for name in dis_eases or []:
            up.append(PassedUp(name, "dis-ease", "vital", BODY, f"{name} loop", 2.0, True,
                               f"the {name} loop can't hold its band at full stretch"))
            vital_funk = max(vital_funk, 2.0)
        for fl in flags or []:
            up.append(PassedUp(fl.name, "rule", "vital", getattr(fl, "label", KNOWLEDGE),
                               "rule", 1.5 if fl.urgent else 1.1, bool(fl.urgent), fl.why))
            vital_funk = max(vital_funk, 1.5 if fl.urgent else 1.1)

        trouble = [p for p in up if p.kind == "vital"]
        if any(p.urgent for p in trouble):
            mood = "unwell"
        elif trouble:
            mood = "uneasy"
        else:
            mood = "calm"
        return GutReport(now, up, mood, vital_funk, self._felt(up, mood), dict(BIAS[mood],
                         attention=[p.name for p in trouble] or [p.name for p in up]))

    def _judge(self, now: dt.datetime, s: Signal, f: Feeling) -> Optional[PassedUp]:
        # off normal on the harmless side (cooler, emptier backlog) isn't a feeling
        side_ok = s.watch == "both" or f.side == s.watch
        streak = self.off_streak.get(s.name, 0) + 1 if (f.off > 1.0 and side_ok) else 0
        self.off_streak[s.name] = streak
        val = f"{s.value:.1f}{(' ' + s.unit) if s.unit else ''}"
        if f.near_limit >= 0.5:
            edge = "ceiling" if f.side == "high" else "floor"
            return PassedUp(s.name, "near limit", s.kind, s.label, s.source, f.funk,
                            s.kind == "vital" and f.near_limit >= 1.0,
                            f"{val}, close to its {edge}")
        drift = self._time_to_limit(now, s)
        if drift is not None and drift <= self.horizon_h:
            return PassedUp(s.name, "drifting", s.kind, s.label, s.source, max(f.funk, 0.9),
                            False, f"{val}, heading for its limit in about {drift:.1f} h")
        if streak >= self.persist:
            return PassedUp(s.name, "off normal", s.kind, s.label, s.source, f.funk, False,
                            f"{val}, {f.side} of its usual for {streak} checks")
        return None

    def _time_to_limit(self, now: dt.datetime, s: Signal) -> Optional[float]:
        prev = self.last.get(s.name)
        if prev is None:
            return None
        hours = (now - dt.datetime.fromisoformat(prev[0])).total_seconds() / 3600
        if hours <= 0:
            return None
        rate = (s.value - prev[1]) / hours
        if rate > 0 and s.ceiling is not None and s.value < s.ceiling:
            return (s.ceiling - s.value) / rate
        if rate < 0 and s.floor is not None and s.value > s.floor:
            return (s.value - s.floor) / -rate
        return None

    @staticmethod
    def _felt(up: list[PassedUp], mood: str) -> str:
        if not up:
            return "nothing feels funky"
        parts = [f"{p.name}: {p.detail} [{p.label}]" for p in up[:4]]
        more = f" (+{len(up) - 4} more)" if len(up) > 4 else ""
        return f"{mood}: " + "; ".join(parts) + more

    def to_dict(self) -> dict[str, Any]:
        return {"normals": self.sense.to_dict(), "off_streak": self.off_streak,
                "last": {k: list(v) for k, v in self.last.items()}}

    def load(self, d: dict[str, Any]) -> None:
        self.sense.load(d.get("normals", {}))
        self.off_streak = {k: int(v) for k, v in d.get("off_streak", {}).items()}
        self.last = {k: (v[0], float(v[1])) for k, v in d.get("last", {}).items()}
