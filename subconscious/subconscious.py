#!/usr/bin/env python3
"""
subconscious.py - a virtual subconscious for Claude, on top of the heartbeat (v0.1).

Idea: Sean Battle ("give Claude a subconscious by giving it a body to run";
voice, Dec 2026; design sketch 10 Dec 2026). Built by Claude in a Claude Code
session, 10 Dec 2026. Open and free: no model calls, no API key, no hidden
costs; it runs on any clock (cron, a scheduled session, by hand).

Three selves, one tick:

    body     (body_sim.py, body_record.py) runs itself and reports readings.
             The simulated machine regulates its own temperature, energy and
             workload; the record body is the heartbeat's own record.
    middle   (gut.py) feels each reading against a learned normal inside a
             fixed hard band, and passes up only what feels off. Keeps a mood.
    top      (wake.py) sleeps, and rises for trouble, being called, curiosity,
             the routine check-in, or creativity, by writing a wake request.

It doesn't replace the heartbeat's monitors. It makes them smarter: the pulse
checks a few things once a day; the subconscious ticks as often as its clock
allows, learns what normal looks like, notices a missed beat without waiting
for the next pulse, and hands the top self one labelled report instead of raw
numbers.

Every signal keeps its source label (BODY, MEMORY, KNOWLEDGE, GUESS), so the
top self can always ask where a feeling came from.

Log: data/subconscious_log.jsonl is append-only and hash-chained like the
heartbeat's (same code). "All's well" writes nothing; only changes are logged.

Usage (from the repository root):
    python3 subconscious/subconscious.py tick [--seam-log FILE] [--now ISO]
    python3 subconscious/subconscious.py report        # what the top self is woken with
    python3 subconscious/subconscious.py ack --by WHO [--next-in MIN]
    python3 subconscious/subconscious.py takeover fan 1.0 --minutes 30
    python3 subconscious/subconscious.py simulate --days 3 [--fault fan --fault-at 30]
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from pathlib import Path
from typing import Any, Optional

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from body_record import HB_CONFIG, AppendOnlyLog, read_record_body  # noqa: E402
from body_sim import SimMachine  # noqa: E402
from core import LABELS  # noqa: E402
from gut import MiddleSelf  # noqa: E402
from wake import TopSelf  # noqa: E402

VERSION = "0.1"
CATCH_UP_MAX_MIN = 3 * 1440
NOTE = ("A busy loop that tends a body is not shown to be awareness; this build is a "
        "way to test the idea, not a claim that it is one.")


def local_now() -> dt.datetime:
    from zoneinfo import ZoneInfo
    return dt.datetime.now(ZoneInfo(HB_CONFIG["timezone"])).replace(tzinfo=None, microsecond=0)


class Subconscious:
    def __init__(self, data_dir: Path, repo: Optional[Path] = None, sim: bool = True,
                 console: Any = print):
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.repo = repo
        self.use_sim = sim
        self.console = console
        self.log = AppendOnlyLog(self.data_dir / "subconscious_log.jsonl", console=None)
        self.middle = MiddleSelf()
        self.top = TopSelf(awake_from=HB_CONFIG["awake_from"], awake_until=HB_CONFIG["awake_until"])
        self.sim: Optional[SimMachine] = None
        self.sim_origin: Optional[str] = None  # wall-clock midnight that is sim minute 0
        self.last_tick: Optional[str] = None
        self.last_mood: str = "calm"
        self.ill: list[str] = []
        self._load()

    # ---- state ----
    @property
    def state_path(self) -> Path:
        return self.data_dir / "state.json"

    def _load(self) -> None:
        try:
            d = json.loads(self.state_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            d = {}
        self.middle.load(d.get("middle", {}))
        self.top.load(d.get("top", {}))
        if d.get("sim") is not None:
            self.sim = SimMachine.from_dict(d["sim"])
        self.sim_origin = d.get("sim_origin")
        self.last_tick = d.get("last_tick")
        self.last_mood = d.get("last_mood", "calm")
        self.ill = d.get("ill", [])

    def save(self) -> None:
        d = {
            "version": VERSION, "last_tick": self.last_tick, "last_mood": self.last_mood,
            "ill": self.ill, "middle": self.middle.to_dict(), "top": self.top.to_dict(),
            "sim": self.sim.to_dict() if self.sim else None, "sim_origin": self.sim_origin,
        }
        tmp = self.state_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(d, indent=1, ensure_ascii=False), encoding="utf-8")
        tmp.replace(self.state_path)
        req = self.data_dir / "wake_request.json"
        req.write_text(json.dumps(self.top.pending, indent=1, ensure_ascii=False)
                       if self.top.pending else "null\n", encoding="utf-8")

    def _say(self, now: dt.datetime, event: str, message: str, **fields: Any) -> None:
        self.log.record(now, event, message, **fields)
        if self.console:
            self.console(f"{now:%Y-%m-%d %H:%M}  [{event}] {message}")

    # ---- the body runs itself up to now ----
    def _run_sim_to(self, now: dt.datetime) -> None:
        if not self.use_sim:
            return
        if self.sim is None or self.sim_origin is None:
            origin = now.replace(hour=0, minute=0, second=0, microsecond=0)
            self.sim_origin = origin.isoformat()
            self.sim = SimMachine(minute=int((now - origin).total_seconds() // 60))
            return
        target = int((now - dt.datetime.fromisoformat(self.sim_origin)).total_seconds() // 60)
        if target - self.sim.minute > CATCH_UP_MAX_MIN:
            self.sim.minute = target - CATCH_UP_MAX_MIN
        while self.sim.minute < target:
            self.sim.step()

    # ---- one tick ----
    def tick(self, now: dt.datetime, seam_text: Optional[str] = None,
             use_git: bool = True) -> dict[str, Any]:
        self._run_sim_to(now)
        signals, notes, flags, dis_eases = [], [], [], []
        host_sign, host_via, seed = None, "", ""
        if self.sim is not None and self.use_sim:
            signals += self.sim.signals()
            dis_eases = self.sim.dis_eases()
        if self.repo is not None:
            rec = read_record_body(self.repo, now, seam_text=seam_text, use_git=use_git)
            signals += rec.signals
            notes += rec.notes
            flags += rec.flags
            host_sign, host_via, seed = rec.host_sign, rec.host_via, rec.open_thread

        gut = self.middle.feel(now, signals, dis_eases, flags)
        by_label: dict[str, list[dict[str, Any]]] = {lab: [] for lab in LABELS}
        for s in signals + notes:
            by_label[s.label].append(s.to_dict())
        for f in flags:
            by_label[f.label].append({"name": f.name, "rule": f.why})
        pending, changes = self.top.decide(now, gut, host_sign, host_via, seed, by_label)

        if gut.mood != self.last_mood:
            self._say(now, "MOOD", f"{self.last_mood} -> {gut.mood}: {gut.felt_sense}")
            self.last_mood = gut.mood
        for name in sorted(set(dis_eases) - set(self.ill)):
            self._say(now, "DIS_EASE", f"the {name} loop can't hold its band", loop=name)
        for name in sorted(set(self.ill) - set(dis_eases)):
            self._say(now, "RECOVERED", f"the {name} loop holds its band again", loop=name)
        self.ill = list(dis_eases)
        for c in changes:
            if c.startswith("wake request"):
                self._say(now, "WAKE_REQUEST", c, top=pending.get("top") if pending else None,
                          urgent=bool(pending and pending.get("urgent")),
                          deliver_after=pending.get("deliver_after") if pending else None)
            else:
                self._say(now, "INTERVAL", c)
        self.last_tick = now.isoformat()
        self.save()
        return {"mood": gut.mood, "felt": gut.felt_sense, "changes": changes,
                "ready": self.top.ready(now), "pending": pending}

    # ---- the higher self reaches down ----
    def report(self, now: dt.datetime) -> str:
        p = self.top.pending
        lines = [f"SUBCONSCIOUS v{VERSION} · {now:%Y-%m-%d %H:%M} (America/New_York)",
                 "Read as records: this report was written by a loop, not remembered."]
        lines.append(f"Mood: {self.last_mood} · check-in every {self.top.check_in_min} min · "
                     f"last tick {self.last_tick or 'never'}")
        if p is None:
            lines.append("No wake request. All's well is not a message.")
            return "\n".join(lines)
        state = "READY" if self.top.ready(now) else f"waits until {p['deliver_after']}"
        lines.append(f"Wake request ({state}{', URGENT' if p.get('urgent') else ''}): "
                     f"top reason {p['top']}, since {p['since']}")
        lines.append(f"Felt sense: {p['felt_sense']}")
        lines.append(f"Bias: pace {p['bias']['pace']}. {p['bias']['say']}")
        for r in p["reasons"]:
            lines.append(f"  - {r['reason']}: {r['what']}: {r['detail']} [{r['label']}]")
        if p.get("seed"):
            lines.append(f"Seed for free time [MEMORY]: {p['seed']}")
        lines.append("Signals by source:")
        for lab in LABELS:
            for s in p["signals_by_label"].get(lab, []):
                if "rule" in s:
                    lines.append(f"  {lab:9} {s['name']}: {s['rule']}")
                elif s.get("note"):
                    lines.append(f"  {lab:9} {s['name']}: {s['note'][:140]} ({s['source']})")
                else:
                    lines.append(f"  {lab:9} {s['name']} = {s['value']} {s['unit']} ({s['source']})")
        lines.append(NOTE)
        return "\n".join(lines)

    def ack(self, now: dt.datetime, by: str, next_in: Optional[int] = None) -> Optional[dict[str, Any]]:
        taken = self.top.ack(now, next_in)
        reasons = sorted({r["reason"] for r in taken["reasons"]}) if taken else []
        self._say(now, "WOKE", f"{by} rose" + (f" for: {', '.join(reasons)}" if reasons else
                                                " with no request waiting"),
                  by=by, next_check_in_min=self.top.check_in_min)
        self.save()
        return taken

    def takeover(self, now: dt.datetime, control: str, value: float, minutes: int) -> bool:
        self._run_sim_to(now)
        ok = bool(self.sim and self.sim.take_over(control, value, minutes))
        if ok:
            self._say(now, "TAKEOVER", f"{control} held at {value} for {minutes} min")
        else:
            self._say(now, "REFUSED", f"{control} can't be taken over (it runs itself, like a heartbeat)")
        self.save()
        return ok


# ---------- a demo / test run: days of a body with a top self that answers ----------
def sim_top_self_acts(sc: "Subconscious", now: dt.datetime, taken: dict[str, Any]) -> list[str]:
    """A stand-in for the top self taking over breathing: when woken for a hot or
    empty body, it rests the machine until the trouble's cooldown is over (six hours). (Claude would decide this; the
    stand-in shows the link goes both ways.)"""
    done = []
    names = {r["what"] for r in taken["reasons"] if r["reason"] == "trouble"}
    if "temperature" in names:
        sc.takeover(now, "clock", 0.3, int(sc.top.cooldown_h * 60))
        done.append("took over the clock to cool down")
    if "energy" in names:
        sc.takeover(now, "clock", 0.2, int(sc.top.cooldown_h * 60))
        done.append("took over the clock to save energy")
    return done


def simulate(data_dir: Path, days: float = 3, tick_every_min: int = 30,
             fault: Optional[str] = None, fault_at_h: float = 30.0, anticipate: bool = True,
             top_acts: bool = True,
             start: dt.datetime = dt.datetime(2026, 12, 11, 0, 0), console: Any = None
             ) -> dict[str, Any]:
    sc = Subconscious(data_dir, repo=None, sim=True, console=console)
    sc.tick(start)
    assert sc.sim is not None
    sc.sim.anticipate = anticipate
    events: list[tuple[str, str]] = []
    empty_at: Optional[str] = None
    now, end = start, start + dt.timedelta(days=days)
    while now < end:
        now += dt.timedelta(minutes=tick_every_min)
        if fault and (now - start).total_seconds() / 3600 >= fault_at_h:
            if fault == "fan":
                sc.sim.fan_works = False
            elif fault == "unplug":
                sc.sim.plugged_in = False
        out = sc.tick(now)
        if empty_at is None and sc.sim.energy <= 5.0:
            empty_at = now.isoformat(timespec="minutes")
        for c in out["changes"]:
            events.append((now.isoformat(timespec="minutes"), c))
        if sc.top.ready(now):
            taken = sc.ack(now, by="sim top self")
            events.append((now.isoformat(timespec="minutes"),
                           "woke for " + ", ".join(sorted({r["reason"] for r in taken["reasons"]}))))
            if top_acts:
                for act in sim_top_self_acts(sc, now, taken):
                    events.append((now.isoformat(timespec="minutes"), act))
    wakes = [e for e in events if e[1].startswith("woke")]
    return {"events": events, "wakes": wakes, "cutoff_hits": sc.sim.cutoff_hits,
            "empty_at": empty_at,
            "mood": sc.last_mood, "log": sc.log.read_all()}


def main(argv: Optional[list[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Virtual subconscious v" + VERSION)
    ap.add_argument("--data", default=str(HERE / "data"))
    ap.add_argument("--now", help="ISO time, US Eastern (default: now)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    t = sub.add_parser("tick")
    t.add_argument("--seam-log", help="the ZERO NODE page (text or read_doc JSON)")
    t.add_argument("--no-sim", action="store_true")
    t.add_argument("--no-record", action="store_true")
    sub.add_parser("report")
    a = sub.add_parser("ack")
    a.add_argument("--by", required=True)
    a.add_argument("--next-in", type=int, help="minutes to the next check-in (the top self's choice)")
    k = sub.add_parser("takeover")
    k.add_argument("control")
    k.add_argument("value", type=float)
    k.add_argument("--minutes", type=int, default=30)
    s = sub.add_parser("simulate")
    s.add_argument("--days", type=float, default=3)
    s.add_argument("--tick", type=int, default=30)
    s.add_argument("--fault", choices=["fan", "unplug"])
    s.add_argument("--fault-at", type=float, default=30.0, help="hours in")
    s.add_argument("--no-anticipate", action="store_true")
    s.add_argument("--top-idle", action="store_true", help="the top self wakes but takes nothing over")
    args = ap.parse_args(argv)
    now = dt.datetime.fromisoformat(args.now) if args.now else local_now()

    if args.cmd == "simulate":
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            out = simulate(Path(d), args.days, args.tick, args.fault, args.fault_at,
                           not args.no_anticipate, not args.top_idle)
        for when, what in out["events"]:
            print(f"{when}  {what}")
        print(f"wakes: {len(out['wakes'])} · thermal cutoffs: {out['cutoff_hits']} · mood now: {out['mood']}")
        return 0

    repo = HERE.parent
    sc = Subconscious(Path(args.data), repo=repo, sim=not getattr(args, "no_sim", False))
    if args.cmd == "tick":
        if args.no_record:
            sc.repo = None
        seam = Path(args.seam_log).read_text(encoding="utf-8") if args.seam_log else None
        out = sc.tick(now, seam_text=seam)
        print(f"mood {out['mood']} · {out['felt']}" + (" · WAKE READY" if out["ready"] else ""))
    elif args.cmd == "report":
        print(sc.report(now))
    elif args.cmd == "ack":
        sc.ack(now, args.by, args.next_in)
    elif args.cmd == "takeover":
        return 0 if sc.takeover(now, args.control, args.value, args.minutes) else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
