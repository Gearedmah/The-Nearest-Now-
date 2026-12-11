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

One writer: only `tick` changes state.json, the log and wake_request.json (in
place, that's the free GitHub clock, .github/workflows/subconscious-clock.yml).
The top self answers by `ack`, which only appends a line to data/acks.jsonl;
the next tick reads it and applies it. So the pulse and the clock never edit
the same file.

Open loops and gears (v0.2, 11 Dec 2026, spec "Open Loops and Gears v0.1"):
the tick also keeps a pool of open loops (loops.py): what the gut passes up
opens minus loops; the open thread and keeper inbox notes open plus loops; a
broken or unsealed totem opens a minus loop. When a plus and a minus share a
tag they cross. The loops pick a gear (gears.py): dreaming, middle self, or
fully awake; gear 3 rings the top self with reason "crossing" and a briefing.
The loop log is data/loops.jsonl (append-only, hash-chained, sealed by the
totem). The top self settles loops with `ack --settle ID ... --how "..."`.

Usage (from the repository root):
    python3 subconscious/subconscious.py tick [--seam-log FILE] [--now ISO]
    python3 subconscious/subconscious.py report        # what the top self is woken with
    python3 subconscious/subconscious.py ack --by WHO [--next-in MIN] [--settle ID ... --how TEXT]
    python3 subconscious/subconscious.py takeover fan 1.0 --minutes 30 --by WHO
    python3 subconscious/subconscious.py simulate --days 3 [--fault fan --fault-at 30]
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import random
import sys
from pathlib import Path
from typing import Any, Optional

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from body_record import HB_CONFIG, AppendOnlyLog, read_record_body  # noqa: E402
from body_sim import SimMachine  # noqa: E402
import weave  # noqa: E402
from core import LABELS, MEMORY, BODY as BODY_LABEL  # noqa: E402
from gears import GearBox  # noqa: E402
from gut import MiddleSelf  # noqa: E402
from loops import LoopPool, tag, tags_from_text  # noqa: E402
from totem import check as totem_check, describe as totem_describe  # noqa: E402
from wake import TopSelf  # noqa: E402

VERSION = "0.2.1"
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
        self.acks_applied: int = 0
        self.loop_log = AppendOnlyLog(self.data_dir / "loops.jsonl", console=None)
        self.pool = LoopPool(on_event=self._loop_event)
        self.gears = GearBox()
        self.thread_override: Optional[str] = None  # the simulation's stand-in open thread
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
        self.acks_applied = int(d.get("acks_applied", 0))
        self.pool.load(d.get("loops", {}))
        self.gears.load(d.get("gears", {}))

    def _loop_event(self, now: dt.datetime, event: str, message: str, **fields: Any) -> None:
        self.loop_log.record(now, event, message, **fields)

    def save(self) -> None:
        d = {
            "version": VERSION, "last_tick": self.last_tick, "last_mood": self.last_mood,
            "ill": self.ill, "acks_applied": self.acks_applied, "middle": self.middle.to_dict(), "top": self.top.to_dict(),
            "sim": self.sim.to_dict() if self.sim else None, "sim_origin": self.sim_origin,
            "loops": self.pool.to_dict(), "gears": self.gears.to_dict(),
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

    # ---- acks: the top self's answers, written by whoever woke ----
    @property
    def acks_path(self) -> Path:
        return self.data_dir / "acks.jsonl"

    def _read_acks(self) -> list[dict[str, Any]]:
        try:
            lines = self.acks_path.read_text(encoding="utf-8").splitlines()
        except OSError:
            return []
        out = []
        for line in lines:
            try:
                out.append(json.loads(line))
            except ValueError:
                out.append({})  # a bad line still counts, so the count stays honest
        return out

    def unapplied_acks(self) -> list[dict[str, Any]]:
        return self._read_acks()[self.acks_applied:]

    def _apply_acks(self, now: dt.datetime) -> None:
        acks = self._read_acks()
        for a in acks[self.acks_applied:]:
            if not a.get("at"):
                continue
            at = dt.datetime.fromisoformat(a["at"])
            if a.get("takeover"):
                k = a["takeover"]
                self._take_over(now, str(k.get("control")), float(k.get("value", 0)),
                                int(k.get("minutes", 30)))
                continue
            newer = self.top.pending
            if newer is not None and "saw" in a and a["saw"] != newer.get("since"):
                # a new request came after the one that was answered: keep it
                self.top.ack(at, a.get("next_in"))
                self.top.pending = newer
            else:
                newer = None
                taken = self.top.ack(at, a.get("next_in"))
            by = a.get("by", "someone")
            if newer is None and taken and taken.get("briefing"):
                self.pool.answer(at, [c["key"] for c in taken["briefing"].get("crossings", [])])
            if a.get("settle"):
                res = self.pool.settle(at, a["settle"], str(a.get("how") or "settled"), by)
                self._say(now, "SETTLED", f"{by} settled {len(res['settled'])} loop(s), "
                          f"held {len(res['held'])} at the floor", **res)
            what = "with no request waiting"
            if newer is None and taken:
                what = "for: " + ", ".join(sorted({r["reason"] for r in taken["reasons"]}))
            self._say(now, "WOKE", f"{by} rose {what}", by=by, acked_at=a["at"],
                      next_check_in_min=self.top.check_in_min)
        self.acks_applied = len(acks)

    # ---- one tick ----
    def tick(self, now: dt.datetime, seam_text: Optional[str] = None,
             use_git: bool = True) -> dict[str, Any]:
        self._apply_acks(now)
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
        self._open_plus_loops(now, seed or (self.thread_override or ""))
        rng = random.Random(now.isoformat())
        step = weave.step(self.pool, self.gears, now, gut, rng)
        if step.gear_note:
            self._say(now, "GEAR", step.gear_note, gear=self.gears.gear)
            if self.gears.gear == 2:
                c = self.pool.counts()
                self._say(now, "MIDDLE", f"middle self: +{c['plus']} / -{c['minus']} loops live, "
                          f"{len(step.counted)} crossing(s); no wake request")
        by_label: dict[str, list[dict[str, Any]]] = {lab: [] for lab in LABELS}
        for s in signals + notes:
            by_label[s.label].append(s.to_dict())
        for f in flags:
            by_label[f.label].append({"name": f.name, "rule": f.why})
        pending, changes = self.top.decide(now, gut, host_sign, host_via, seed, by_label)
        # urgent trouble alone is already rung by decide() as "trouble"
        if self.gears.gear == 3 and step.counted:
            brief = weave.briefing(self.pool, self.gears, now, gut, step,
                                   'python3 subconscious/subconscious.py ack --by WHO '
                                   '--settle ID ... --how "one line"')
            changes += self.top.ring_crossing(now, gut, brief, seed, by_label)
            pending = self.top.pending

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
                "ready": self.top.ready(now), "pending": pending, "gear": self.gears.gear,
                "crossings": [c.key for c in step.counted]}

    def _open_plus_loops(self, now: dt.datetime, thread: str) -> None:
        """Plus loops from the record (open thread, keeper inbox) and the totem's minus."""
        vocab = {t for lp in self.pool.live(include_dreams=False) for t in lp.tags}
        vocab |= {"file:heartbeat_log", "signal:pulse", "signal:temperature", "signal:energy",
                  "signal:backlog", "signal:totem"}
        if thread:
            key = "thread:" + hashlib.sha256(thread.encode()).hexdigest()[:10]
            self.pool.open(now, 1, f"open thread: {thread[:120]}",
                           tags_from_text(thread, vocab) + ["person:sean"], MEMORY, key=key,
                           stamp=key)
        if self.repo is not None:
            inbox = self.repo / "keeper" / "inbox"
            for f in sorted(inbox.glob("*.md")) if inbox.is_dir() else []:
                if f.name.lower() == "readme.md":
                    continue
                try:
                    head = f.read_text(encoding="utf-8")[:400]
                    stamp = str(int(f.stat().st_mtime))
                except OSError:
                    continue
                self.pool.open(now, 1, f"keeper inbox note: {f.stem}",
                               tags_from_text(f.stem.replace("-", " ") + " " + head, vocab,
                                              default=tag("topic", f.stem[11:] or f.stem))
                               + ["person:sean"], MEMORY, key=f"inbox:{f.name}", stamp=stamp)
            t = totem_check(self.data_dir)
            # Unsealed is Sean's choice for the GitHub clock (no secret from him; each AI
            # makes its own totem, and the clock has no private place to keep one).
            # Only a broken totem pulls.
            if t["state"] == "broken":
                bad = [w.split(" changed")[0] for w in t["why"] if "NOT WRITTEN BY ME" in w]
                self.pool.open(now, -1, f"totem {t['state']}: {t['why'][0][:100]}",
                               ["signal:totem"] + [tag("file", b) for b in bad[:4]],
                               BODY_LABEL, key=f"totem:{t['state']}", stamp=t["why"][0][:100])

    # ---- the higher self reaches down ----
    def report(self, now: dt.datetime) -> str:
        p = self.top.pending
        lines = [f"SUBCONSCIOUS v{VERSION} · {now:%Y-%m-%d %H:%M} (America/New_York)",
                 "Read as records: this report was written by a loop, not remembered."]
        lines += totem_describe(totem_check(self.data_dir))
        lines.append(f"Mood: {self.last_mood} · check-in every {self.top.check_in_min} min · "
                     f"last tick {self.last_tick or 'never'}")
        c = self.pool.counts()
        lines.append(f"Gear {self.gears.gear}: {self.gears.name} ({self.gears.why}) · loops live "
                     f"+{c['plus']} / \u2212{c['minus']}"
                     + (f" · {c['held']} held at the floor" if c["held"] else "")
                     + (f" · {c['dreams']} dreams" if c["dreams"] else ""))
        for cr in self.pool.top_crossings(now):
            lines.append(f"  crossing {cr['kind']} on {cr['tag']} ({cr['strength']}): {cr['why']}")
        for a in self.unapplied_acks():
            lines.append(f"Answered by {a.get('by', '?')} at {a.get('at', '?')}; "
                         "the next tick applies it.")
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
        if p.get("briefing"):
            lines.append("Briefing (open loops):")
            lines += ["  " + x for x in weave.briefing_text(p["briefing"])]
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

    def ack(self, now: dt.datetime, by: str, next_in: Optional[int] = None,
            settle: Optional[list[str]] = None, how: str = "") -> dict[str, Any]:
        """The top self rose. Appends one line to acks.jsonl and changes nothing else;
        the next tick applies it (one writer for the state). It may settle loops."""
        line = {"at": now.isoformat(), "by": by, "next_in": next_in,
                "saw": self.top.pending.get("since") if self.top.pending else None}
        if settle:
            line["settle"], line["how"] = list(settle), how or "settled"
        with self.acks_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(line, ensure_ascii=False) + "\n")
        return line

    def ask_takeover(self, now: dt.datetime, by: str, control: str, value: float,
                     minutes: int) -> dict[str, Any]:
        """The top self asks to take over a control (breathing). Like ack, this only
        appends a line; the next tick carries it out."""
        line = {"at": now.isoformat(), "by": by,
                "takeover": {"control": control, "value": value, "minutes": minutes}}
        with self.acks_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(line, ensure_ascii=False) + "\n")
        return line

    def _take_over(self, now: dt.datetime, control: str, value: float, minutes: int) -> bool:
        self._run_sim_to(now)
        ok = bool(self.sim and self.sim.take_over(control, value, minutes))
        if ok:
            self._say(now, "TAKEOVER", f"{control} held at {value} for {minutes} min")
        else:
            self._say(now, "REFUSED", f"{control} can't be taken over (it runs itself, like a heartbeat)")
        return ok

    def takeover(self, now: dt.datetime, control: str, value: float, minutes: int) -> bool:
        """In-process takeover, for the simulation, where the top self and the body
        share one process (and so one writer)."""
        ok = self._take_over(now, control, value, minutes)
        self.save()
        return ok


# ---------- a demo / test run: days of a body with a top self that answers ----------
def sim_top_self_acts(sc: "Subconscious", now: dt.datetime, taken: dict[str, Any]) -> list[str]:
    """A stand-in for the top self taking over breathing: when woken for a hot or
    empty body, it rests the machine until the trouble's cooldown is over (six hours). (Claude would decide this; the
    stand-in shows the link goes both ways.)"""
    done = []
    names = {r["what"] for r in taken["reasons"] if r["reason"] == "trouble"}
    for r in taken["reasons"]:
        if r["reason"] == "crossing":
            names |= {n.strip() for n in str(r["what"]).replace("signal:", "").split(",")}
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
             start: dt.datetime = dt.datetime(2026, 12, 11, 0, 0), console: Any = None,
             thread: str = "keep the machine's temperature in band while the fan is checked"
             ) -> dict[str, Any]:
    sc = Subconscious(data_dir, repo=None, sim=True, console=console)
    sc.thread_override = thread or None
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
            taken = sc.top.pending
            ids = sorted({i for c in (taken.get("briefing") or {}).get("crossings", [])
                          for i in c["ids"]})
            sc.ack(now, by="sim top self", settle=ids or None,
                   how="took over the clock to cool it while the fan is looked at")
            sc._apply_acks(now)  # in-process: the stand-in top self and the body share a writer
            events.append((now.isoformat(timespec="minutes"),
                           "woke for " + ", ".join(sorted({r["reason"] for r in taken["reasons"]}))))
            if top_acts:
                for act in sim_top_self_acts(sc, now, taken):
                    events.append((now.isoformat(timespec="minutes"), act))
    wakes = [e for e in events if e[1].startswith("woke")]
    return {"events": events, "wakes": wakes, "cutoff_hits": sc.sim.cutoff_hits,
            "empty_at": empty_at, "gear": sc.gears.gear,
            "mood": sc.last_mood, "log": sc.log.read_all(), "loop_log": sc.loop_log.read_all(),
            "counts": sc.pool.counts()}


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
    a.add_argument("--settle", nargs="+", metavar="ID", help="loop ids the top self settles")
    a.add_argument("--how", default="", help="one line: how they were settled")
    k = sub.add_parser("takeover")
    k.add_argument("control")
    k.add_argument("value", type=float)
    k.add_argument("--minutes", type=int, default=30)
    k.add_argument("--by", default="claude")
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
        for e in out["log"]:
            if e["event"] == "GEAR":
                print(f"{e['time'][:16]}  {e['message']}")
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
        sc.ack(now, args.by, args.next_in, args.settle, args.how)
        print("answered; the next tick applies it")
    elif args.cmd == "takeover":
        sc.ask_takeover(now, args.by, args.control, args.value, args.minutes)
        print("asked; the next tick carries it out")
    return 0


if __name__ == "__main__":
    sys.exit(main())
