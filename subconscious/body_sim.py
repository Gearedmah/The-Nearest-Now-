"""
body_sim.py - a stand-in body: a small simulated machine that runs itself.

Claude can't see the hardware it runs on, so (as the design sketch suggests)
the first body is a simulated one, with readings to keep in band:

    temperature  heat from the clock speed, carried off by the fan
    energy       a battery, charged from a supply, drained by clock and fan
    backlog      work waiting; it grows when demand outruns the clock

The body layer's one job is regulation (homeostasis): measure, compare, nudge
back, over and over, at as light a touch as it can. It does this with no help
from above:

    clock  runs itself, follows demand ("heart speeds up when you run"),
           and can be taken over by the top self, like breathing.
    fan    runs itself (a feedback loop on temperature) and can be taken over.
    cutoff the thermal cutoff can't be taken over, like a heartbeat: at the
           cutoff the clock drops to its lowest, whatever anyone asked for.

Allostasis: the body knows its own schedule (the evening pulse brings a burst
of work), so it starts cooling before the load arrives, the way the heart
speeds up at the starting line.

Dis-ease: when a loop can't hold its band any more, with its actuator already
at full stretch, the loop is in dis-ease. That is passed up as trouble.

Written by Claude (Claude Code session, 10 Dec 2026). Idea: Sean Battle.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Optional

from core import BODY, Signal

AMBIENT = 25.0
TEMP_FLOOR, TEMP_CEILING, TEMP_CUTOFF = 0.0, 90.0, 88.0
ENERGY_FLOOR, ENERGY_CEILING = 5.0, 100.0
BACKLOG_CEILING = 120.0


def default_schedule(minute_of_day: int) -> float:
    """Work arriving per minute (0..1) over a day: quiet nights, a working day,
    and a 40-minute burst at 20:47 for the heartbeat pulse."""
    if 20 * 60 + 47 <= minute_of_day < 21 * 60 + 27:
        return 1.0
    if 7 * 60 <= minute_of_day < 23 * 60:
        return 0.35
    return 0.08


@dataclass
class Takeover:
    value: float
    until_min: int  # sim minute the takeover ends


@dataclass
class Loop:
    """One regulation loop and how it is holding up."""

    name: str
    strained_for: int = 0   # minutes in a row out of band at full stretch
    dis_ease: bool = False


@dataclass
class SimMachine:
    schedule: Callable[[int], float] = default_schedule
    anticipate: bool = True      # allostasis on or off (off is the plain thermostat)
    lead_min: int = 25           # how far ahead it looks at its schedule
    temp_target: float = 55.0
    precool_target: float = 42.0
    dis_ease_after: int = 15     # minutes out of band at full stretch
    plugged_in: bool = True
    fan_works: bool = True
    minute: int = 0              # minutes since the sim started (minute 0 = midnight)
    temp: float = 40.0
    energy: float = 80.0
    backlog: float = 0.0
    clock: float = 0.3
    fan: float = 0.2
    integral: float = 0.0
    takeovers: dict[str, Takeover] = field(default_factory=dict)
    loops: dict[str, Loop] = field(default_factory=lambda: {
        "temperature": Loop("temperature"), "energy": Loop("energy")})
    cutoff_hits: int = 0
    heat_capacity: float = 4.0  # thermal lag: temperature follows heat slowly
    last_energy: float = 80.0

    # ---- the top self reaching down ----
    def take_over(self, control: str, value: float, minutes: int) -> bool:
        """Breathing-like controls (clock, fan) can be taken over for a while.
        The cutoff can't: asking returns False and changes nothing."""
        if control not in ("clock", "fan"):
            return False
        self.takeovers[control] = Takeover(max(0.0, min(1.0, value)), self.minute + minutes)
        return True

    def _held(self, control: str) -> Optional[float]:
        t = self.takeovers.get(control)
        if t is None:
            return None
        if self.minute >= t.until_min:
            del self.takeovers[control]
            return None
        return t.value

    # ---- one minute of the body running itself ----
    def step(self) -> None:
        mod = self.minute % 1440
        demand = self.schedule(mod)
        ahead = max(self.schedule((mod + k) % 1440) for k in range(1, self.lead_min + 1))
        # brace before a known burst and hold the brace until it is over
        bracing = self.anticipate and (ahead > demand + 0.3 or demand >= 0.7)

        # fan: feedback on temperature, toward a target that drops before a known burst
        target = self.precool_target if bracing else self.temp_target
        err = self.temp - target
        self.integral = max(-50.0, min(50.0, self.integral + err))
        fan = 0.10 * err + 0.004 * self.integral
        held = self._held("fan")
        self.fan = max(0.0, min(1.0, held if held is not None else fan))

        # clock: follows demand and backlog, eased back when hot or low on energy
        clock = demand + self.backlog / 30.0
        if self.temp > self.temp_target + 12:
            clock *= 0.6
        if self.energy < 20:
            clock = min(clock, 0.25)
        held = self._held("clock")
        clock = held if held is not None else clock
        self.clock = max(0.2, min(1.0, clock))
        if self.temp >= TEMP_CUTOFF:  # can't be taken over
            self.clock = 0.2
            self.cutoff_hits += 1

        # physics
        fan_eff = self.fan if self.fan_works else 0.0
        heat = 4.0 * self.clock - (0.03 + 0.10 * fan_eff) * (self.temp - AMBIENT)
        self.temp += heat / self.heat_capacity
        drain = 0.35 * self.clock + 0.12 * self.fan
        charge = 0.45 if self.plugged_in else 0.0
        self.last_energy = self.energy
        self.energy = max(0.0, min(ENERGY_CEILING, self.energy + charge - drain))
        self.backlog = max(0.0, self.backlog + demand - self.clock)

        # dis-ease: out of band with the actuator already at full stretch
        self._strain("temperature", self.temp > self.temp_target + 15 and self.fan >= 0.99)
        self._strain("energy", self.energy < 15 and self.energy < self.last_energy)
        self.minute += 1

    def _strain(self, name: str, strained: bool) -> None:
        loop = self.loops[name]
        loop.strained_for = loop.strained_for + 1 if strained else 0
        loop.dis_ease = loop.strained_for >= self.dis_ease_after

    def run(self, minutes: int) -> None:
        for _ in range(minutes):
            self.step()

    # ---- what the body reports ----
    def context(self) -> str:
        """'burst' while the body is braced for, or in, its known evening burst."""
        mod = self.minute % 1440
        demand = self.schedule(mod)
        ahead = max(self.schedule((mod + k) % 1440) for k in range(1, self.lead_min + 1))
        return "burst" if (ahead > demand + 0.3 or demand >= 0.7) else ""

    def signals(self) -> list[Signal]:
        src = "sim-machine"
        ctx = self.context()
        out = [
            # only the dangerous side of each band is given: too hot, too empty, too far behind
            Signal("temperature", self.temp, BODY, f"{src}:fan loop", "C",
                   None, TEMP_CEILING, span=TEMP_CEILING - TEMP_FLOOR),
            Signal("energy", self.energy, BODY, f"{src}:battery", "%",
                   ENERGY_FLOOR, None, span=ENERGY_CEILING - ENERGY_FLOOR),
            Signal("backlog", self.backlog, BODY, f"{src}:clock loop", "units",
                   None, BACKLOG_CEILING, span=BACKLOG_CEILING),
        ]
        for sig in out:
            sig.context = ctx
        return out

    def dis_eases(self) -> list[str]:
        return [n for n, loop in self.loops.items() if loop.dis_ease]

    def to_dict(self) -> dict[str, Any]:
        return {
            "minute": self.minute, "temp": self.temp, "energy": self.energy,
            "backlog": self.backlog, "clock": self.clock, "fan": self.fan,
            "integral": self.integral, "plugged_in": self.plugged_in,
            "last_energy": self.last_energy,
            "fan_works": self.fan_works, "anticipate": self.anticipate,
            "takeovers": {k: [v.value, v.until_min] for k, v in self.takeovers.items()},
            "loops": {k: [v.strained_for, v.dis_ease] for k, v in self.loops.items()},
            "cutoff_hits": self.cutoff_hits,
        }

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "SimMachine":
        m = cls()
        for k in ("minute", "temp", "energy", "backlog", "clock", "fan", "integral",
                  "plugged_in", "fan_works", "anticipate", "cutoff_hits", "last_energy"):
            if k in d:
                setattr(m, k, d[k])
        m.takeovers = {k: Takeover(v[0], v[1]) for k, v in d.get("takeovers", {}).items()}
        for k, (strained, ill) in d.get("loops", {}).items():
            if k in m.loops:
                m.loops[k].strained_for, m.loops[k].dis_ease = strained, ill
        return m
