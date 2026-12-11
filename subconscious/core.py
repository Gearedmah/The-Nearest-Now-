"""
core.py - signals, source labels, and the sense of normal (subconscious v0.1).

Idea: Sean Battle (virtual subconscious, voice, Dec 2026; design sketch 10 Dec).
Built by Claude in a Claude Code session, 10 Dec 2026.

Every reading that moves through the subconscious is a Signal, and every Signal
carries a source label, so the top self can always ask where a feeling came
from (source monitoring):

    BODY       the machine's own regulation ("running hot")
    MEMORY     stored notes and records ("the save records this thread")
    KNOWLEDGE  a rule the system was built with ("a gap over 26 h is a missed beat")
    GUESS      filling a gap ("probably, but unchecked")

The sense of normal has two parts, which is this build's answer to the sketch's
open question "a fixed band, or one it learns over time?": both.

    The hard band (floor, ceiling) is fixed. It is the lowest a reading can go
    without shutting off and the highest without damage. It is never learned
    away, so the body can't get used to a fever.

    The learned normal sits inside it. It is a running average and spread of
    the readings that felt normal. Readings that feel off still teach it, but
    ten times more slowly, so a real change of habit is accepted in time while
    a sudden fault is not.

"All's well" is not a message: a reading only becomes something to pass up
when it is off its learned normal, or close to its hard band.
"""
from __future__ import annotations

import datetime as dt
import math
from dataclasses import dataclass, field
from typing import Any, Optional

BODY, MEMORY, KNOWLEDGE, GUESS = "BODY", "MEMORY", "KNOWLEDGE", "GUESS"
LABELS = (BODY, MEMORY, KNOWLEDGE, GUESS)


@dataclass
class Signal:
    """One reading, with where it came from."""

    name: str
    value: float
    label: str
    source: str  # the file, loop or rule it came from
    unit: str = ""
    floor: Optional[float] = None    # hard band: never learned away. Give only the
    ceiling: Optional[float] = None  # side(s) that are dangerous (a full battery isn't)
    span: Optional[float] = None     # the working range's width, for a one-sided band
    note: str = ""
    kind: str = "vital"  # "vital": off-normal is trouble; "interest": off-normal is curiosity
    context: str = ""    # e.g. "burst": normal is learned separately for each context
    watch: str = ""      # which side of normal is trouble: "high", "low" or "both". Default:
                         # the side of the hard band given ("high" for a ceiling only), else both

    def __post_init__(self) -> None:
        if not self.watch:
            if self.ceiling is not None and self.floor is None:
                self.watch = "high"
            elif self.floor is not None and self.ceiling is None:
                self.watch = "low"
            else:
                self.watch = "both"
        if self.label not in LABELS:
            raise ValueError(f"unknown source label {self.label!r}")
        if self.kind not in ("vital", "interest"):
            raise ValueError(f"unknown signal kind {self.kind!r}")

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name, "value": round(self.value, 4), "unit": self.unit,
            "label": self.label, "source": self.source, "note": self.note,
            "kind": self.kind, "context": self.context,
        }


@dataclass
class Normal:
    """The learned normal for one signal: running mean and spread."""

    mean: float = 0.0
    var: float = 0.0
    n: int = 0

    def to_dict(self) -> dict[str, Any]:
        return {"mean": self.mean, "var": self.var, "n": self.n}

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "Normal":
        return cls(float(d.get("mean", 0.0)), float(d.get("var", 0.0)), int(d.get("n", 0)))


@dataclass
class Feeling:
    """What the middle self makes of one reading."""

    signal: Signal
    off: float          # 0 = right on normal, 1 = at the edge of normal, >1 = off-normal
    near_limit: float   # 0 = far from the hard band, 1 = at the floor or ceiling
    side: str           # "low", "high" or ""

    @property
    def funk(self) -> float:
        """One number for how wrong it feels: the worse of the two."""
        return max(self.off, self.near_limit)


@dataclass
class NormalSense:
    """Learns what normal feels like for each signal, inside its hard band."""

    alpha: float = 0.1          # how fast normal follows normal-feeling readings
    slow_factor: float = 0.1    # off-feeling readings teach this much as fast
    k: float = 3.0              # spreads from the mean that still count as normal
    warmup: int = 8             # readings before the learned normal is trusted
    limit_margin: float = 0.15  # the outer share of the hard band that feels close
    min_spread: float = 1e-6
    normals: dict[str, Normal] = field(default_factory=dict)

    @staticmethod
    def key(s: Signal) -> str:
        """Running and resting each get their own normal (a racing heart is normal in a race)."""
        return f"{s.name}@{s.context}" if s.context else s.name

    def feel(self, s: Signal) -> Feeling:
        near, side_l = self._near_limit(s)
        nm = self.normals.get(self.key(s))
        off, side_n = 0.0, ""
        if nm is not None and nm.n >= self.warmup:
            spread = max(math.sqrt(nm.var), self.min_spread, abs(nm.mean) * 0.02)
            z = (s.value - nm.mean) / spread
            off = abs(z) / self.k
            side_n = "high" if z > 0 else "low"
        side = side_l or (side_n if off > 1 else "")
        return Feeling(s, off, near, side)

    def learn(self, s: Signal, felt: Feeling) -> None:
        nm = self.normals.setdefault(self.key(s), Normal())
        if nm.n == 0:
            nm.mean, nm.var, nm.n = s.value, 0.0, 1
            return
        a = self.alpha if felt.funk <= 1.0 else self.alpha * self.slow_factor
        if nm.n < self.warmup:  # plain average until there is enough to go on
            a = max(a, 1.0 / (nm.n + 1))
        d = s.value - nm.mean
        nm.mean += a * d
        nm.var = (1 - a) * (nm.var + a * d * d)
        nm.n += 1

    def _near_limit(self, s: Signal) -> tuple[float, str]:
        if s.floor is None and s.ceiling is None:
            return 0.0, ""
        if s.span is not None:
            width = s.span
        elif s.floor is not None and s.ceiling is not None:
            width = max(s.ceiling - s.floor, 1e-9)
        else:
            width = max(abs(s.ceiling if s.ceiling is not None else s.floor), 1.0)
        margin = width * self.limit_margin
        best, side = 0.0, ""
        if s.ceiling is not None and s.value > s.ceiling - margin:
            best, side = 1.0 - (s.ceiling - s.value) / margin, "high"
        if s.floor is not None and s.value < s.floor + margin:
            low = 1.0 - (s.value - s.floor) / margin
            if low > best:
                best, side = low, "low"
        return max(best, 0.0), side

    def to_dict(self) -> dict[str, Any]:
        return {name: nm.to_dict() for name, nm in self.normals.items()}

    def load(self, d: dict[str, Any]) -> None:
        self.normals = {name: Normal.from_dict(v) for name, v in (d or {}).items()}


def iso(t: dt.datetime) -> str:
    return t.isoformat(timespec="seconds")
