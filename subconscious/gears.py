"""
gears.py - how awake the subconscious is: three gears with wake and drop numbers.

Idea: Sean Battle (voice, Dec 2026: 8 by 8 idle, 16 by 16 middle, 32 by 32 fully
awake, with a gap so layers don't flicker). Spec: "Open Loops and Gears v0.1".
Built by Claude (claude.ai chat), 11 Dec 2026.

    gear 1  Dreaming      (8 by 8)    plain code: watches gauges, fades loops, dreams
    gear 2  Middle self   (16 by 16)  wakes at 16 live loops or one crossing, or when
                                      the body asks for a hand; drops back under 12
    gear 3  Fully awake   (32 by 32)  wakes at 32 live loops, one 3D object, or any
                                      urgent trouble; drops back under 24

The gap between the wake number and the drop number is what stops flicker: it
wakes at 16 but doesn't drop to dreaming until it falls under 12. A gear that
a crossing (or a hand, or urgent trouble) brought up stays up while that cause
is there, and then the counts decide.

Dream loops don't count: a dream alone never raises a gear.
"""
from __future__ import annotations

import datetime as dt
from dataclasses import dataclass
from typing import Any, Optional

NAMES = {1: "dreaming (8 by 8)", 2: "middle self (16 by 16)", 3: "fully awake (32 by 32)"}
WAKE_AT = {2: 16, 3: 32}
DROP_BELOW = {2: 12, 3: 24}


@dataclass
class GearBox:
    gear: int = 1
    since: Optional[str] = None
    why: str = "start"

    def target(self, live: int, crossings: int, objects_3d: int, urgent: bool,
               needs_hand: bool = False) -> tuple[int, str]:
        g, why = 1, f"{live} loops live"
        if live >= WAKE_AT[3] or (self.gear >= 3 and live >= DROP_BELOW[3]):
            g = 3
        elif live >= WAKE_AT[2] or (self.gear >= 2 and live >= DROP_BELOW[2]):
            g = 2
        if g < 2 and needs_hand:
            g, why = 2, "the body asked for a hand"
        if g < 2 and crossings:
            g, why = 2, f"{crossings} crossing{'s' if crossings > 1 else ''}"
        if g < 3 and objects_3d:
            g, why = 3, f"{objects_3d} 3D object{'s' if objects_3d > 1 else ''}"
        if g < 3 and urgent:
            g, why = 3, "urgent trouble"
        return g, why

    def shift(self, now: dt.datetime, live: int, crossings: int, objects_3d: int,
              urgent: bool, needs_hand: bool = False) -> Optional[str]:
        """Move to the right gear. Returns a line for the log when it changes."""
        g, why = self.target(live, crossings, objects_3d, urgent, needs_hand)
        if self.since is None:
            self.since = now.isoformat(timespec="seconds")
        if g == self.gear:
            return None
        old = self.gear
        self.gear, self.why, self.since = g, why, now.isoformat(timespec="seconds")
        arrow = "up" if g > old else "down"
        return f"gear {old} -> {g} ({arrow}: {NAMES[g]}; {why})"

    @property
    def name(self) -> str:
        return NAMES[self.gear]

    def to_dict(self) -> dict[str, Any]:
        return {"gear": self.gear, "since": self.since, "why": self.why}

    def load(self, d: dict[str, Any]) -> None:
        d = d or {}
        self.gear = int(d.get("gear", 1))
        self.since = d.get("since")
        self.why = d.get("why", "start")
