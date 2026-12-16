#!/usr/bin/env python3
"""
standby.py - the subconscious at the operating-system level, on Sean's own computer.

Idea: Sean Battle (voice, Dec 2026; "A virtual subconscious: design sketch",
10 Dec; "Open Loops and Gears", 11 Dec). Built by Claude (claude.ai chat),
11 Dec 2026. Open and free: plain Python, no packages, no model calls, no API
key, no hidden costs.

It runs in the background from login, as Sean (never as admin), and moves
through three gears:

    gear 1  dreaming      Standby. Every 5 minutes (10 on battery) it reads the
                          machine (os_body.py), lets the middle self feel it
                          against what normal feels like, fades old loops, and
                          dreams: random pairs of old loops scored as if they
                          crossed.
    gear 2  middle self   Woken by a crossing, by 16 live loops, or by the body
                          asking for a hand (one program running away with a
                          strained machine). Looks every minute and can assist
                          the computer (hands.py): lower a runaway's priority,
                          reversibly, never closing anything.
    gear 3  fully awake   Woken by a 3D object (three loops crossing on one
                          thing), 32 live loops, or urgent trouble. Rings the
                          doorbell (doorbell.py): a notification, and in awake
                          hours the Claude app opens with the briefing typed in,
                          so the top self can wake and talk with Sean.

Plus loops (something pulling): a new program doing real work, a new file in
a folder Sean asks it to watch, a note he drops in its inbox folder, the
heartbeat's open thread and any letter from Sol waiting for an answer (if a
clone of the repo is set; heartbeat/correspondence.py, 0.2.3). Minus loops
(something off): whatever the middle self passes up (busy, hot, memory, disk,
battery), a runaway program, a hand that didn't help, a wake request nobody
answered (the mutual watch).

One writer: only the running service changes state.json and the logs. Every
command (ack, undo, stop, note) only appends a line or drops a file that the
next tick reads.

Data (not in the repository; it names Sean's programs): ~/.nearest-now/
    config.json          settings (made on first run)
    inbox/               drop a .txt or .md note here: it opens a plus loop
    state.json           the service's state
    standby_log.jsonl    what happened, append-only, hash-chained
    loops.jsonl          every loop opened, crossed, settled, faded
    wake_briefing.md     the last briefing, as the top self will read it
    totem_secret.key     its own totem's secret half: made by itself on the first
                         tick, readable only by this account, never shared
    totem_public_key.txt its totem's public half: anyone can check the seals
    seals.jsonl          one seal after every write (totem.py): a note it
                         didn't write shows as "NOT WRITTEN BY ME"

Usage:
    python standby.py install          start at login, and start now
    python standby.py status           how it is, in plain words
    python standby.py talk             open a chat with Claude, briefed
    python standby.py ack --settle ID ... --how "one line"
    python standby.py note "text"      drop a note in the inbox (a plus loop)
    python standby.py undo             put back every priority it lowered
    python standby.py stop | uninstall
    python standby.py totem            does its totem hold? (and its public half)
    python standby.py simulate         a made-up machine, start to finish
    python standby.py beat --setup | --now | --off   its own signed beat in the record
    python standby.py run | once       (what the login item runs)
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import random
import sys
import time
from pathlib import Path
from typing import Any, Callable, Optional

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import beat  # noqa: E402
import doorbell  # noqa: E402
import totem  # noqa: E402
import weave  # noqa: E402
from body_record import AppendOnlyLog  # noqa: E402  (puts heartbeat/ on the path)
import correspondence  # noqa: E402,I001  (heartbeat/correspondence.py: the Sol/Thessik letters)
import ledger  # noqa: E402,I001  (ledger/ledger.py, on the path via body_record)
from core import BODY, KNOWLEDGE, MEMORY  # noqa: E402
from gears import GearBox  # noqa: E402
from gut import MiddleSelf  # noqa: E402
from hands import Hands, protected  # noqa: E402
from loops import LoopPool, tag, tags_from_text  # noqa: E402
from os_body import OSBody, Reading  # noqa: E402
from wake import TopSelf  # noqa: E402

VERSION = "0.2.4"
NOTE = ("A loop that tends a body is not shown to be awareness; this is a way to test "
        "the idea, not a claim that it is one.")
DEFAULT_CONFIG: dict[str, Any] = {
    "hands": "nudge",            # nudge / watch / off
    "doorbell": "open",          # open (notify + open the Claude app in awake hours) / notify / off
    "awake_from": 7, "awake_until": 23,
    "tick_seconds": {"1": 300, "2": 60, "3": 30},
    "protect": [],               # more program names the hands must never touch
    "watch": [],                 # [{"path": "C:/Users/Sean/Music/Sketches", "tag": "sketches"}]
    "repo": None,                # a local clone of The Nearest Now, for the open thread
    "dreams_can_cross": False,   # Sean's open question: off until he says
    "dreams_can_wake": False,    # a dream that keeps coming back may ring ("a thought occurred to me")
    "bands": {},                 # override hard bands, e.g. {"temperature": {"ceiling": 95}}
    "unanswered_hours": 24,      # a wake request unanswered this long opens a minus loop
    "beats": "off",              # off / local / push: its own signed beat in the record (beat.py)
    "beat_every_hours": 6,       # plus one on its first tick and one whenever the doorbell rings
}
# The notes only the running service writes, sealed by its own totem after each write.
TOTEM_SEALED = ("state.json", "standby_log.jsonl", "loops.jsonl")
NEW_PROGRAM_SHARE = 5.0
NEW_PROGRAM_MB = 500.0


def data_home() -> Path:
    return Path(os.environ.get("NEAREST_NOW_HOME") or (Path.home() / ".nearest-now"))


def load_config(data: Path) -> dict[str, Any]:
    cfg = json.loads(json.dumps(DEFAULT_CONFIG))
    path = data / "config.json"
    try:
        mine = json.loads(path.read_text(encoding="utf-8"))
        cfg.update({k: v for k, v in mine.items() if not k.startswith("_")})
    except FileNotFoundError:
        data.mkdir(parents=True, exist_ok=True)
        out = {"_read_me": "Settings for the subconscious on this computer. See subconscious/"
                           "README.md in The Nearest Now. Change a value and restart it (stop, then run)."}
        out.update(DEFAULT_CONFIG)
        path.write_text(json.dumps(out, indent=1), encoding="utf-8")
    except (OSError, ValueError):
        pass
    return cfg


def pid_alive(pid: int) -> bool:
    if pid <= 0:
        return False
    if sys.platform.startswith("win"):
        try:
            from os_body import QUERY_LIMITED, win
            W = win()
            h = W.open(pid, QUERY_LIMITED)
            if not h:
                return False
            try:
                code = W.w.DWORD(0)
                return bool(W.k32.GetExitCodeProcess(h, W.ct.byref(code))) and code.value == 259
            finally:
                W.close(h)
        except Exception:  # noqa: BLE001
            return False
    try:
        os.kill(pid, 0)
        return True
    except PermissionError:
        return True
    except OSError:
        return False


def local_now() -> dt.datetime:
    return dt.datetime.now().replace(microsecond=0)


class Standby:
    def __init__(self, data: Optional[Path] = None, cfg: Optional[dict[str, Any]] = None,
                 body: Optional[OSBody] = None, hands: Optional[Hands] = None,
                 alive: Callable[[int], bool] = pid_alive, console: Any = print,
                 dry_doorbell: bool = False):
        self.data = Path(data or data_home())
        self.data.mkdir(parents=True, exist_ok=True)
        (self.data / "inbox").mkdir(exist_ok=True)
        self.cfg = cfg if cfg is not None else load_config(self.data)
        self.console = console
        self.alive = alive
        self.dry_doorbell = dry_doorbell
        self.body = body or OSBody(bands=self.cfg.get("bands"))
        fg = None
        if sys.platform.startswith("win") and body is None:
            try:
                from os_body import win
                fg = win().foreground_pid
            except Exception:  # noqa: BLE001
                fg = None
        self.hands = hands or Hands(mode=self.cfg.get("hands", "nudge"),
                                    protect=tuple(self.cfg.get("protect", [])), foreground=fg)
        self.middle = MiddleSelf()
        self.top = TopSelf(awake_from=int(self.cfg.get("awake_from", 7)),
                           awake_until=int(self.cfg.get("awake_until", 23)))
        self.log = AppendOnlyLog(self.data / "standby_log.jsonl", console=None)
        self.loop_log = AppendOnlyLog(self.data / "loops.jsonl", console=None)
        self.pool = LoopPool(on_event=lambda now, ev, msg, **f: self.loop_log.record(now, ev, msg, **f),
                             dreams_can_cross=bool(self.cfg.get("dreams_can_cross")))
        self.gears = GearBox()
        self.known_programs: set[str] = set()
        self.watch_seen: dict[str, float] = {}       # folder -> newest mtime seen
        self.folder_new: dict[str, str] = {}         # folder tag -> last time something new came
        self.belled: Optional[str] = None            # the pending request the doorbell rang for
        self.dreams_rung: list[str] = []
        self.last_tick: Optional[str] = None
        self.last_mood = "calm"
        self.last_body: dict[str, Any] = {}
        self.acks_applied = 0
        self.ticks = 0
        self.totem_on = bool(self.cfg.get("totem", True))
        self.my_last_seal: Optional[str] = None      # the seal this run made last (in memory only)
        self.totem_error: Optional[str] = None
        self.tamper_seen: Optional[dict[str, Any]] = None
        self.last_beat: Optional[str] = None         # when it last wrote a beat (beat.py)
        self.beat_note: Optional[str] = None         # what happened to that beat
        self.beat_runner: Any = None                 # tests swap in a fake git
        self._load()

    # ---------------------------------------------------------------- state
    @property
    def state_path(self) -> Path:
        return self.data / "state.json"

    def _load(self) -> None:
        try:
            d = json.loads(self.state_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return
        self.middle.load(d.get("middle", {}))
        self.top.load(d.get("top", {}))
        self.pool.load(d.get("loops", {}))
        self.gears.load(d.get("gears", {}))
        self.hands.load(d.get("hands", {}))
        self.known_programs = set(d.get("known_programs", []))
        self.watch_seen = {k: float(v) for k, v in d.get("watch_seen", {}).items()}
        self.folder_new = dict(d.get("folder_new", {}))
        self.belled = d.get("belled")
        self.dreams_rung = list(d.get("dreams_rung", []))
        self.last_tick = d.get("last_tick")
        self.last_mood = d.get("last_mood", "calm")
        self.last_body = d.get("last_body", {})
        self.acks_applied = int(d.get("acks_applied", 0))
        self.ticks = int(d.get("ticks", 0))
        self.tamper_seen = d.get("tamper_seen")
        self.last_beat = d.get("last_beat")
        self.beat_note = d.get("beat_note")

    # ---------------------------------------------------------------- the totem (its own)
    def _seal(self) -> None:
        """After every write: seal the notes with the key this subconscious made itself."""
        if not self.totem_on:
            return
        try:
            secret = totem.own_secret(self.data / totem.KEY_FILE, self.data)
            s = totem.seal(self.data, secret=secret, sealed=TOTEM_SEALED,
                           by="the standby on this computer",
                           now=dt.datetime.now().astimezone().replace(microsecond=0))
            self.my_last_seal = totem._seal_hash(s)
            self.totem_error = None
        except (RuntimeError, OSError) as e:
            self.totem_error = str(e)[:200]

    def _look_at_totem(self, now: dt.datetime) -> None:
        """Before anything writes: are these still the notes I sealed? Cheap: the newest
        seal's signature covers the whole chain; status checks every link."""
        if not self.totem_on or not (self.data / totem.SEALS).exists():
            return
        why: list[str] = []
        last = totem._last_seal(self.data)
        if self.my_last_seal and (not last or totem._seal_hash(last) != self.my_last_seal):
            why.append("seals.jsonl changed since I last sealed (a seal removed, rolled back or "
                       "added by someone else): NOT WRITTEN BY ME")
        if last and "_bad" not in last:
            try:
                keys = (self.data / totem.PUBKEY).read_text(encoding="utf-8").split()
                pub = next((bytes.fromhex(k) for k in keys
                            if totem.key_id(bytes.fromhex(k)) == last.get("key")), None)
            except (OSError, ValueError):
                pub = None
            body = {k: v for k, v in last.items() if k != "sig"}
            try:
                sig = bytes.fromhex(str(last.get("sig", "")))
            except ValueError:
                sig = b""
            if pub is None or not totem.verify(pub, totem._canonical(body), sig):
                why.append(f"the newest seal ({last.get('at')}) was not made with my totem key")
            for name, h in (last.get("files") or {}).items():
                if totem._file_hash(self.data / name) != h:
                    why.append(f"{name} changed since I sealed it at {last.get('at')}: "
                               "NOT WRITTEN BY ME")
        elif last:
            why.append("the newest seal is not readable")
        if not why:
            return
        self.tamper_seen = {"at": now.isoformat(timespec="seconds"), "why": why[:5]}
        self._say(now, "TAMPER_SEEN", "my notes were changed by someone else: " + "; ".join(why)[:400],
                  why=why[:5])
        self.pool.open(now, -1, f"totem broken: {why[0][:100]}", ["signal:totem"], BODY,
                       key="totem:broken", stamp=why[0][:100])

    def totem_lines(self) -> list[str]:
        if not self.totem_on:
            return ["Totem: off on this computer (config \"totem\": false)."]
        r = totem.check(self.data, verify_last=20)
        lines = totem.describe(r)
        if r["state"] == "holds" and r.get("key"):
            lines[0] += " Its secret half was made here and never leaves this computer."
        if self.totem_error:
            lines.append(f"  - can't seal now: {self.totem_error}")
        if self.tamper_seen:
            lines.append(f"  - last saw someone else's change at {self.tamper_seen['at']}: "
                         f"{self.tamper_seen['why'][0]}")
        return lines

    def save(self) -> None:
        d = {"version": VERSION, "last_tick": self.last_tick, "last_mood": self.last_mood,
             "ticks": self.ticks, "acks_applied": self.acks_applied, "belled": self.belled,
             "dreams_rung": self.dreams_rung[-50:], "last_body": self.last_body,
             "middle": self.middle.to_dict(), "top": self.top.to_dict(),
             "loops": self.pool.to_dict(), "gears": self.gears.to_dict(),
             "hands": self.hands.to_dict(), "known_programs": sorted(self.known_programs)[-3000:],
             "watch_seen": self.watch_seen, "folder_new": self.folder_new,
             "tamper_seen": self.tamper_seen, "last_beat": self.last_beat,
             "beat_note": self.beat_note}
        tmp = self.state_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(d, indent=1, ensure_ascii=False), encoding="utf-8")
        tmp.replace(self.state_path)
        self._seal()

    def _say(self, now: dt.datetime, event: str, message: str, **fields: Any) -> None:
        self.log.record(now, event, message, **fields)
        if self.console:
            self.console(f"{now:%Y-%m-%d %H:%M}  [{event}] {message}")

    # ---------------------------------------------------------------- answers from the top self
    @property
    def acks_path(self) -> Path:
        return self.data / "acks.jsonl"

    def _acks(self) -> list[dict[str, Any]]:
        try:
            lines = self.acks_path.read_text(encoding="utf-8").splitlines()
        except OSError:
            return []
        out = []
        for line in lines:
            try:
                out.append(json.loads(line))
            except ValueError:
                out.append({})
        return out

    def append_ack(self, line: dict[str, Any]) -> None:
        with self.acks_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(line, ensure_ascii=False) + "\n")

    def _apply_acks(self, now: dt.datetime) -> None:
        acks = self._acks()
        for a in acks[self.acks_applied:]:
            if not a.get("at"):
                continue
            at = dt.datetime.fromisoformat(a["at"])
            by = a.get("by", "someone")
            if a.get("undo"):
                for ev, line in self.hands.let_go(now, self.alive, force=True):
                    self._say(now, ev, line)
                continue
            taken = None
            if self.top.pending is not None and a.get("saw") in (None, self.top.pending.get("since")):
                taken = self.top.ack(at, a.get("next_in"))
                self.belled = None
            if taken and taken.get("briefing"):
                self.pool.answer(at, [c["key"] for c in taken["briefing"].get("crossings", [])])
            msg = f"{by} rose" + (" and answered the wake request" if taken else "")
            if a.get("settle"):
                res = self.pool.settle(at, a["settle"], str(a.get("how") or "settled"), by)
                msg += f"; settled {len(res['settled'])}, held {len(res['held'])} at the floor"
                if res["unknown"]:
                    msg += f"; not open: {', '.join(res['unknown'])}"
            self._say(now, "WOKE", msg, by=by)
        self.acks_applied = len(acks)

    # ---------------------------------------------------------------- plus and minus loops
    def _vocab(self) -> set[str]:
        return {t for lp in self.pool.live(include_dreams=False) for t in lp.tags} | \
            {"signal:cpu_pct", "signal:memory_pct", "signal:disk_pct", "signal:temperature",
             "signal:battery_pct"}

    def _new_programs(self, now: dt.datetime, r: Reading) -> None:
        names = {p.name.lower() for p in r.procs}
        if not self.known_programs:  # first look: everything running now is just the room
            self.known_programs = names
            return
        for p in r.procs:
            n = p.name.lower()
            if n in self.known_programs:
                continue
            if p.share >= NEW_PROGRAM_SHARE or p.rss_mb >= NEW_PROGRAM_MB:
                self.known_programs.add(n)
                if not protected(n):
                    self.pool.open(now, 1, f"a new program is running: {p.name} "
                                           f"({p.share:.0f}% of the machine, {p.rss_mb:.0f} MB)",
                                   [p.tag, "signal:new-program"], BODY, key=f"prog:{n}", stamp=n)
        if len(self.known_programs) > 5000:
            self.known_programs = names

    def _watched(self, now: dt.datetime) -> None:
        for w in self.cfg.get("watch") or []:
            try:
                folder = Path(os.path.expanduser(str(w["path"])))
                ftag = str(w.get("tag") or folder.name)
            except (KeyError, TypeError):
                continue
            if not folder.is_dir():
                continue
            key = str(folder)
            newest = self.watch_seen.get(key)
            found = []
            try:
                for f in folder.iterdir():
                    if f.is_file() and not f.name.startswith("."):
                        found.append((f.stat().st_mtime, f))
            except OSError:
                continue
            top = max((m for m, _ in found), default=newest or 0.0)
            if newest is None:  # first look: what's there already isn't new
                self.watch_seen[key] = top
                continue
            fresh = sorted((x for x in found if x[0] > newest), key=lambda x: x[0])[-5:]
            for m, f in fresh:
                self.pool.open(now, 1, f"new in {ftag}: {f.name}",
                               [tag("folder", ftag), tag("file", f.stem)], BODY,
                               key=f"watch:{f}", stamp=str(int(m)))
            if fresh:
                self.folder_new[ftag] = now.isoformat(timespec="seconds")
            self.watch_seen[key] = max(top, newest)

    def _inbox(self, now: dt.datetime) -> None:
        inbox = self.data / "inbox"
        for f in sorted(inbox.glob("*")):
            if f.suffix.lower() not in (".txt", ".md") or f.name.startswith("."):
                continue
            try:
                text = f.read_text(encoding="utf-8", errors="replace")[:2000]
                stamp = str(int(f.stat().st_mtime))
            except OSError:
                continue
            first = next((ln.strip() for ln in text.splitlines() if ln.strip()), f.stem)
            self.pool.open(now, 1, f"note from Sean: {first[:100]}",
                           tags_from_text(text, self._vocab(), default=tag("topic", f.stem))
                           + ["person:sean"], MEMORY, key=f"inbox:{f.name}", stamp=stamp)

    def _thread(self, now: dt.datetime) -> None:
        repo = self.cfg.get("repo")
        if not repo:
            return
        try:
            saves = json.loads((Path(repo) / "heartbeat" / "data" / "saves.json").read_text(encoding="utf-8"))
            thread = str((saves[-1].get("state") or {}).get("open_thread", ""))
        except (OSError, ValueError, IndexError, AttributeError):
            return
        if thread:
            key = "thread:" + hashlib.sha256(thread.encode()).hexdigest()[:10]
            self.pool.open(now, 1, f"open thread: {thread[:120]}",
                           tags_from_text(thread, self._vocab()) + ["person:sean"], MEMORY,
                           key=key, stamp=key)

    def _waiting_letters(self) -> list[dict[str, Any]]:
        repo = self.cfg.get("repo")
        if not repo:
            return []
        return correspondence.waiting(correspondence.read(Path(repo) / "heartbeat" / "data" / "mailbox.jsonl"))

    def _ledger_line(self) -> str:
        try:
            states = ledger.replay(ledger.read(Path(self.cfg["repo"]) / "ledger" / "data" / "judgments.jsonl"))
        except (ValueError, KeyError, OSError):
            return "Ledger: can't be read"
        if not states:
            return "Ledger: no judgments yet"
        n = {k: sum(1 for j in states.values() if j["status"] == k) for k in ("pending", "historical", "holds")}
        return f"Ledger: {n['holds']} hold · {n['historical']} historical · {n['pending']} pending"

    def _letters(self, now: dt.datetime) -> None:
        for w in self._waiting_letters():
            self.pool.open(now, 1, f"a letter from {w['from']} waits for an answer: {w['title'][:100]}",
                           tags_from_text(w["title"], self._vocab()) + [tag("person", w["from"].lower())],
                           MEMORY, key=f"letter:{w['fid']}", stamp=w["fid"])

    def _minus(self, now: dt.datetime, r: Reading, seen: dict[str, Any]) -> None:
        p = seen.get("hog")
        if seen.get("needs_hand") and p is not None:
            self.pool.open(now, -1, f"{p.name} is running away with a strained machine "
                                    f"({p.share:.0f}% for {seen['minutes']:.0f} min)",
                           [p.tag, "signal:cpu_pct"], KNOWLEDGE, key=f"runaway:{p.name.lower()}")
            nudged = [n for n in self.hands.nudges if n.pid == p.pid and n.state in ("held", "stays")]
            if nudged and (now - dt.datetime.fromisoformat(nudged[-1].at)).total_seconds() > 600:
                self.pool.open(now, -1, f"the hand didn't help: {p.name} still runs away",
                               [p.tag, "signal:assist"], KNOWLEDGE, key=f"hand-failed:{p.name.lower()}")
        pend = self.top.pending
        if pend is not None and self.top.ready(now):
            waited = (now - dt.datetime.fromisoformat(pend["deliver_after"])).total_seconds() / 3600
            if waited >= float(self.cfg.get("unanswered_hours", 24)):
                self.pool.open(now, -1, f"the top self hasn't answered the wake request for "
                                        f"{waited:.0f} h", ["signal:pulse"], KNOWLEDGE,
                               key="pulse:" + pend["since"])

    def _extra_tags(self, now: Optional[dt.datetime] = None) -> dict[str, list[str]]:
        now = now or local_now()
        recent = [t for t, when in self.folder_new.items()
                  if (now - dt.datetime.fromisoformat(when)).total_seconds() < 86400]
        return {"disk_pct": [tag("folder", t) for t in recent[:3]]}

    # ---------------------------------------------------------------- one tick
    def tick(self, now: Optional[dt.datetime] = None) -> dict[str, Any]:
        now = now or local_now()
        self._look_at_totem(now)
        self._apply_acks(now)
        r = self.body.read()
        seen = self.hands.look(now, r)
        for ev, line in self.hands.let_go(now, self.alive, reading=r):
            self._say(now, ev, line)
        # the middle self stays up while its hand is on something, to see if it helped
        needs_hand = bool(seen.get("needs_hand")) or self.hands.holding
        gut = self.middle.feel(now, r.signals)
        self._new_programs(now, r)
        self._watched(now)
        self._inbox(now)
        self._thread(now)
        self._letters(now)
        self._minus(now, r, seen)
        extra = dict(r.tags_for)
        for k, v in self._extra_tags(now).items():
            extra[k] = extra.get(k, []) + v
        step = weave.step(self.pool, self.gears, now, gut, random.Random(now.isoformat()),
                          needs_hand=needs_hand, extra_tags=extra)
        if step.gear_note:
            self._say(now, "GEAR", step.gear_note, gear=self.gears.gear)
        for ev, line in self.hands.act(now, seen, self.gears.gear):
            self._say(now, ev, line)
        if gut.mood != self.last_mood:
            self._say(now, "MOOD", f"{self.last_mood} -> {gut.mood}: {gut.felt_sense}")
            self.last_mood = gut.mood
        rang = []
        if self.gears.gear == 3 and (step.counted or step.urgent):
            b = self.briefing(now, gut, step)
            rang = self.top.ring_crossing(now, gut, b)
            if rang:
                self._say(now, "WAKE_REQUEST", f"gear 3: {b['reason']}; " +
                          (b["crossings"][0]["why"] if b["crossings"] else gut.felt_sense))
        self._dream_wake(now, gut, step)
        bell = self._doorbell(now)
        self.pool.prune(now)
        self.last_body = {"cpu_pct": r.cpu_pct, "temperature": r.temperature, "battery": r.battery,
                          "backend": r.backend, "notes": r.notes[:3],
                          **{s.name: round(s.value, 1) for s in r.signals}}
        self.last_tick = now.isoformat(timespec="seconds")
        self.ticks += 1
        self.beat(now, rang=bool(bell))
        self.save()
        return {"gear": self.gears.gear, "mood": gut.mood, "felt": gut.felt_sense,
                "crossings": [c.key for c in step.counted], "rang": rang, "doorbell": bell,
                "needs_hand": bool(seen.get("needs_hand")), "dreams": step.dreams}

    def briefing(self, now: dt.datetime, gut: Any, step: weave.StepResult,
                 reason: Optional[str] = None) -> dict[str, Any]:
        b = weave.briefing(self.pool, self.gears, now, gut, step, self.settle_cmd())
        if reason:
            b["reason"] = reason
        b["body"] = {k: v for k, v in self.last_body.items() if k not in ("notes",)}
        if self.hands.done:
            b["assists"] = self.hands.done[-5:]
        b["machine"] = "Sean's computer"
        b["totem"] = self.totem_lines()
        return b

    def settle_cmd(self) -> str:
        return f'"{sys.executable}" "{Path(__file__).resolve()}" ack --settle ID ... --how "one line"'

    def _dream_wake(self, now: dt.datetime, gut: Any, step: weave.StepResult) -> None:
        """Off unless Sean turns it on: a dream that keeps coming back (weight near 1)
        rings once, as 'a thought occurred to me'."""
        if not self.cfg.get("dreams_can_wake") or self.top.pending is not None:
            return
        for lp in self.pool.live():
            if lp.dream and lp.weight_at(now) >= 0.95 and lp.key not in self.dreams_rung:
                self.dreams_rung.append(lp.key)
                b = self.briefing(now, gut, step, reason="a thought occurred to me")
                b["crossings"] = [{"kind": "dream", "key": lp.key, "ids": [lp.id], "tag": "dream",
                                   "strength": round(lp.weight_at(now), 2),
                                   "loops": [f"{lp.line()}  [{lp.id}]"],
                                   "why": "a dream that kept coming back [GUESS]"}]
                self.top.ring_crossing(now, gut, b)
                self._say(now, "WAKE_REQUEST", f"a dream kept coming back: {lp.what[:120]}")
                return

    def _doorbell(self, now: dt.datetime) -> list[str]:
        p = self.top.pending
        mode = str(self.cfg.get("doorbell", "open"))
        if p is None or mode == "off" or not self.top.ready(now) or self.belled == p["since"]:
            return []
        self.belled = p["since"]
        b = p.get("briefing") or {}
        done = doorbell.ring(self.data, b, mode, self.top.awake_hours(now), dry=self.dry_doorbell)
        self._say(now, "DOORBELL", "; ".join(done))
        return done

    # ---------------------------------------------------------------- its beat in the record
    def beat(self, now: dt.datetime, rang: bool = False, why: Optional[str] = None) -> Optional[str]:
        """Write a signed beat to the clone named in `repo` (beat.py), if beats are on and
        one is due. Never raises: a beat that fails only shows in status."""
        mode = str(self.cfg.get("beats", "off"))
        repo = self.cfg.get("repo")
        if mode not in ("local", "push") or not repo:
            return None
        why = why or beat.due(self.last_beat, now, float(self.cfg.get("beat_every_hours", 6)), rang)
        if not why:
            return None
        try:
            secret = totem.own_secret(self.data / totem.KEY_FILE, self.data)
        except (RuntimeError, OSError) as e:
            self.beat_note = f"no beat: can't read my totem key ({str(e)[:80]})"
            return None
        line = beat.sign(beat.record(self, why, now, VERSION), secret)
        kw = {"runner": self.beat_runner} if self.beat_runner else {}
        ok, what = beat.commit_and_push(Path(repo), line, push=(mode == "push"), **kw)
        self.last_beat = now.isoformat(timespec="seconds")
        self.beat_note = what
        self._say(now, "BEAT", f"beat ({why}): {what}", ok=ok)
        return what

    # ---------------------------------------------------------------- reading out
    def status(self, now: Optional[dt.datetime] = None) -> str:
        now = now or local_now()
        lock = self.data / "standby.lock"
        running = "not running"
        try:
            pid = int(lock.read_text().split()[0])
            if self.alive(pid):
                running = f"running (pid {pid})"
        except (OSError, ValueError, IndexError):
            pass
        b = self.last_body
        body = []
        for k, label, unit in (("cpu_pct", "busy", "%"), ("memory_pct", "memory", "%"),
                               ("disk_pct", "disk", "%"), ("temperature", "temperature", " C"),
                               ("battery_pct", "battery", "%")):
            if b.get(k) is not None:
                body.append(f"{label} {float(b[k]):.0f}{unit}")
        if b.get("battery") and body and body[-1].startswith("battery"):
            body[-1] += " (plugged in)" if b["battery"][1] else " (on battery)"
        c = self.pool.counts()
        lines = [f"THE NEAREST NOW · subconscious on this computer · v{VERSION}",
                 f"Service: {running} · ticks {self.ticks} · last {self.last_tick or 'never'}",
                 f"Gear {self.gears.gear}: {self.gears.name} ({self.gears.why}) · mood {self.last_mood}",
                 f"Body ({b.get('backend', '?')}): " + (" · ".join(body) or "no reading yet"),
                 f"Loops live: +{c['plus']} / \u2212{c['minus']}"
                 + (f" ({c['held']} held at the floor)" if c["held"] else "")
                 + (f" · dreams {c['dreams']}" if c["dreams"] else "")]
        for cr in self.pool.top_crossings(now):
            lines.append(f"  crossing {cr['kind']} on {cr['tag']} ({cr['strength']}): {cr['why']}")
        waking = sorted(self.pool.live(include_dreams=False), key=lambda lp: -lp.weight_at(now))
        for lp in waking[:6]:
            lines.append(f"  {lp.line()}  [{lp.id}]")
        lines.append(f"Hands: {self.hands.mode}" + (f" · last: {self.hands.done[-1]}" if self.hands.done else ""))
        held = [n for n in self.hands.nudges if n.state == "held"]
        if held:
            lines.append("  holding: " + ", ".join(f"{n.name} until {n.until[11:16]}" for n in held))
        p = self.top.pending
        if p is None:
            lines.append("Wake request: none. All's well is not a message.")
        else:
            state = "READY" if self.top.ready(now) else f"waits until {p['deliver_after']}"
            lines.append(f"Wake request ({state}): {p['top']} since {p['since']}. "
                         "Run `talk` to open it with Claude.")
        if self.cfg.get("repo"):
            lines.append(self._ledger_line())
            w = self._waiting_letters()
            lines.append(f"Letters: {len(w)} from {w[0]['from']} waiting ({w[0]['title'][:60]})" if w
                         else "Letters: none waiting")
        bm = str(self.cfg.get("beats", "off"))
        if bm in ("local", "push") and self.cfg.get("repo"):
            lines.append(f"Beats: {bm} to {self.cfg.get('repo')} · last {self.last_beat or 'not yet'}"
                         + (f" · {self.beat_note}" if self.beat_note else ""))
        else:
            lines.append("Beats: off (python standby.py beat --setup turns them on)")
        lines += self.totem_lines()
        lines.append(f"Data: {self.data}")
        lines.append(NOTE)
        return "\n".join(lines)

    def talk_text(self, now: Optional[dt.datetime] = None) -> str:
        now = now or local_now()
        p = self.top.pending
        if p is not None and p.get("briefing"):
            return doorbell.opening_message(p["briefing"])
        gut = self.middle.feel(now, [])  # mood only; no new reading here
        gut.mood = self.last_mood
        b = self.briefing(now, gut, weave.StepResult(), reason="called")
        b["why"] = "Sean called the top self up"
        return doorbell.opening_message(b)

    # ---------------------------------------------------------------- the service
    def run(self) -> int:
        lock = self.data / "standby.lock"
        try:
            pid = int(lock.read_text().split()[0])
            if pid != os.getpid() and self.alive(pid):
                print(f"already running (pid {pid})")
                return 1
        except (OSError, ValueError, IndexError):
            pass
        lock.write_text(f"{os.getpid()} {local_now().isoformat()}\n", encoding="utf-8")
        stop = self.data / "STOP"
        stop.unlink(missing_ok=True)
        _lighten_self()
        self._say(local_now(), "START", f"standby v{VERSION} started (pid {os.getpid()}, "
                                        f"body {self.body.backend_name}, hands {self.hands.mode})")
        self.save()  # seal the START line too, so the first tick finds its notes whole
        try:
            while not stop.exists():
                try:
                    self.tick()
                except Exception as e:  # noqa: BLE001 - one bad tick never stops the body
                    self._say(local_now(), "ERROR", f"tick failed: {e!r}"[:300])
                    try:
                        self.save()
                    except Exception:  # noqa: BLE001
                        pass
                secs = int((self.cfg.get("tick_seconds") or {}).get(str(self.gears.gear), 300))
                b = self.last_body.get("battery")
                if self.gears.gear == 1 and b and not b[1]:
                    secs *= 2  # lighter still on battery
                end = time.monotonic() + max(5, secs)
                while time.monotonic() < end and not stop.exists():
                    time.sleep(min(5.0, max(0.1, end - time.monotonic())))
        except KeyboardInterrupt:
            pass
        finally:
            now = local_now()
            for ev, line in self.hands.let_go(now, self.alive, force=True):
                self._say(now, ev, line)
            self._say(now, "STOP", "standby stopped; priorities it lowered were put back where it could")
            self.save()
            stop.unlink(missing_ok=True)
            lock.unlink(missing_ok=True)
        return 0


def _lighten_self() -> None:
    """Keep it as light as possible: the service itself runs at low priority."""
    try:
        if sys.platform.startswith("win"):
            from os_body import SET_INFO, QUERY_LIMITED, win
            W = win()
            h = W.open(os.getpid(), SET_INFO | QUERY_LIMITED)
            if h:
                W.k32.SetPriorityClass(h, 0x4000)
                W.close(h)
        else:
            os.nice(10)
    except Exception:  # noqa: BLE001
        pass


# -------------------------------------------------------------------- installing
LABEL = "com.thenearestnow.subconscious"


def install_plan(data: Path, home: Optional[Path] = None, platform: str = sys.platform,
                 python: str = sys.executable) -> list[tuple[Path, str]]:
    """What install writes: (path, content). Nothing needs admin rights."""
    home = home or Path.home()
    script = str(Path(__file__).resolve())
    if platform.startswith("win"):
        pyw = Path(python).with_name("pythonw.exe")
        exe = str(pyw if pyw.exists() else python)
        appdata = Path(os.environ.get("APPDATA") or (home / "AppData" / "Roaming"))
        path = appdata / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup" / \
            "The Nearest Now subconscious.cmd"
        return [(path, f'@echo off\r\nrem The Nearest Now: the subconscious, in standby from login\r\n'
                       f'start "" "{exe}" "{script}" run\r\n')]
    if platform == "darwin":
        import plistlib
        plist = {"Label": LABEL, "ProgramArguments": [python, script, "run"], "RunAtLoad": True,
                 "KeepAlive": {"SuccessfulExit": False}, "ProcessType": "Background",
                 "StandardOutPath": str(data / "standby.out"),
                 "StandardErrorPath": str(data / "standby.err")}
        return [(home / "Library" / "LaunchAgents" / f"{LABEL}.plist",
                 plistlib.dumps(plist).decode("utf-8"))]
    desktop = ("[Desktop Entry]\nType=Application\nName=The Nearest Now subconscious\n"
               f"Exec=\"{python}\" \"{script}\" run\nX-GNOME-Autostart-enabled=true\n"
               "NoDisplay=true\nComment=Standby, middle self, fully awake\n")
    return [(home / ".config" / "autostart" / "the-nearest-now-subconscious.desktop", desktop)]


def install(data: Path, dry: bool = False) -> list[str]:
    out = []
    load_config(data)
    for path, content in install_plan(data):
        if dry:
            out.append(f"would write {path}:\n{content}")
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        out.append(f"wrote {path}")
    if dry:
        return out
    script = str(Path(__file__).resolve())
    if sys.platform == "darwin":
        import subprocess
        p = install_plan(data)[0][0]
        subprocess.run(["launchctl", "unload", str(p)], capture_output=True)
        r = subprocess.run(["launchctl", "load", "-w", str(p)], capture_output=True, text=True)
        out.append("started with launchctl" if r.returncode == 0 else f"launchctl said: {r.stderr.strip()}")
    else:
        import subprocess
        exe = sys.executable
        kw: dict[str, Any] = {"stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL,
                              "stdin": subprocess.DEVNULL}
        if sys.platform.startswith("win"):
            pyw = Path(exe).with_name("pythonw.exe")
            exe = str(pyw) if pyw.exists() else exe
            kw["creationflags"] = 0x00000008 | 0x00000200 | 0x08000000
        else:
            kw["start_new_session"] = True
        subprocess.Popen([exe, script, "run"], **kw)
        out.append("started now in the background")
    out.append(f"data and settings: {data}")
    return out


def uninstall(data: Path, dry: bool = False) -> list[str]:
    out = []
    if not dry:
        (data / "STOP").write_text("stop\n", encoding="utf-8")
        out.append("asked the running service to stop (it puts priorities back first)")
    for path, _ in install_plan(data):
        if path.exists():
            if sys.platform == "darwin" and not dry:
                import subprocess
                subprocess.run(["launchctl", "unload", "-w", str(path)], capture_output=True)
            if not dry:
                path.unlink()
            out.append(f"{'would remove' if dry else 'removed'} {path}")
    out.append(f"kept the data folder {data} (delete it yourself if you want it gone)")
    return out


# -------------------------------------------------------------------- a made-up machine
class FakeMachine:
    """A made-up computer for `simulate` and the tests: a calm day, then a new
    program that runs away and heats the machine."""

    def __init__(self, ncpu: int = 8, runaway_at_h: float = 6.0, runaway_for_h: float = 3.0):
        self.ncpu, self.t = ncpu, 0.0
        self.busy = self.total = 0.0
        self.temp = 45.0
        self.runaway_at, self.runaway_for = runaway_at_h * 3600, runaway_for_h * 3600
        self.cpu: dict[int, float] = {}
        self.calm_if_low_priority = True
        self.lowered: set[int] = set()

    def advance(self, seconds: float) -> None:
        self.t += seconds

    def __call__(self):
        from os_body import Raw
        dt_s = 0.0 if not hasattr(self, "_last") else self.t - self._last
        self._last = self.t
        running = self.runaway_at <= self.t < self.runaway_at + self.runaway_for
        base = 0.08 + 0.04 * ((int(self.t / 300) * 7919) % 13) / 13  # a calm, jittery machine
        procs = {1001: ("explorer", base * 0.3), 1002: ("chrome", base * 0.5),
                 1003: ("reaper", base * 0.2), 1004: ("onedrive", 0.01)}
        if running:
            share = 0.92 if 1666 not in self.lowered else 0.55
            procs[1666] = ("renderfarm", share)
        busy_frac = min(1.0, sum(v for _, v in procs.values()) + 0.02)
        for pid, (_, frac) in procs.items():
            self.cpu[pid] = self.cpu.get(pid, 0.0) + frac * dt_s * self.ncpu
        self.busy += busy_frac * dt_s * self.ncpu
        self.total += dt_s * self.ncpu
        target = 45 + 50 * busy_frac
        self.temp += (target - self.temp) * min(1.0, dt_s / 900)
        return Raw(wall=self.t, cpu_busy=self.busy, cpu_total=self.total,
                   memory_pct=48 + 10 * busy_frac, disk_pct=71.0, temperature=self.temp,
                   battery=(100.0, True),
                   procs=[(pid, name, self.cpu[pid], 300 * 2**20 if pid != 1666 else 900 * 2**20, True)
                          for pid, (name, _) in procs.items()])


class FakePriority:
    def __init__(self, machine: FakeMachine):
        self.m = machine
        self.levels: dict[int, str] = {}

    def get(self, pid: int) -> str:
        return self.levels.get(pid, "normal")

    def lower(self, pid: int) -> bool:
        self.levels[pid] = "below"
        self.m.lowered.add(pid)
        return True

    def restore(self, pid: int) -> bool:
        self.levels[pid] = "normal"
        self.m.lowered.discard(pid)
        return True

    undoable = True


def simulate(data: Path, hours: float = 24, top_answers: bool = True, console: Any = None,
             start: dt.datetime = dt.datetime(2026, 12, 11, 7, 0)) -> dict[str, Any]:
    m = FakeMachine()
    body = OSBody(backend=m, name="made-up machine", ncpu=m.ncpu)
    hands = Hands(mode="nudge", priority=FakePriority(m), self_pid=-1)
    sb = Standby(data, cfg=dict(DEFAULT_CONFIG), body=body, hands=hands, alive=lambda pid: True,
                 console=console, dry_doorbell=True)
    now, end, events = start, start + dt.timedelta(hours=hours), []
    while now < end:
        out = sb.tick(now)
        if out["rang"] or out["doorbell"]:
            events.append((now, "rang: " + "; ".join(out["rang"] + out["doorbell"])))
        if top_answers and sb.top.pending is not None and out["doorbell"]:
            b = sb.top.pending.get("briefing") or {}
            ids = sorted({i for c in b.get("crossings", []) for i in c.get("ids", [])})
            sb.append_ack({"at": now.isoformat(), "by": "simulated top self", "settle": ids,
                           "how": "talked it over with Sean; the new program was a render he started",
                           "saw": sb.top.pending.get("since")})
            events.append((now, f"the top self answered and settled {len(ids)} loops"))
        step = int((sb.cfg["tick_seconds"]).get(str(sb.gears.gear), 300))
        m.advance(step)
        now += dt.timedelta(seconds=step)
    return {"events": events, "log": sb.log.read_all(), "loops": sb.loop_log.read_all(),
            "gear": sb.gears.gear, "counts": sb.pool.counts(), "status": sb.status(now),
            "briefing": (data / "wake_briefing.md").read_text(encoding="utf-8")
            if (data / "wake_briefing.md").exists() else ""}


def set_beats(data: Path, mode: str, repo: Optional[Path] = None) -> list[str]:
    """Turn beats on (push, to the clone this file lives in) or off, in config.json."""
    load_config(data)  # makes the file if it isn't there yet
    path = data / "config.json"
    try:
        cfg = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return [f"can't read {path}; nothing changed"]
    repo = Path(repo or HERE.parent)
    cfg["beats"] = mode
    if mode != "off":
        if not (repo / ".git").exists():
            return [f"{repo} is not a git clone; nothing changed (clone the repository first)"]
        cfg["repo"] = str(repo)
    path.write_text(json.dumps(cfg, indent=1), encoding="utf-8")
    out = [f"beats: {mode}" + (f" (to {repo})" if mode != "off" else "")]
    if mode != "off":
        g = beat.find_git()
        out.append(f"git: {g}" if g else "git: NOT FOUND (install Git for Windows, then try again)")
        out.append("next: `python standby.py beat --now` (one beat now; sign in if asked),")
        out.append("then `python standby.py install` again so the service picks this up.")
    else:
        out.append("next: `python standby.py install` again so the service picks this up.")
    return out


# -------------------------------------------------------------------- command line
def main(argv: Optional[list[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="The Nearest Now: the subconscious on this computer, v" + VERSION)
    ap.add_argument("--data", help="data folder (default ~/.nearest-now)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("run", help="run the service (what the login item runs)")
    sub.add_parser("once", help="one tick, then exit")
    sub.add_parser("status", help="how it is, in plain words")
    t = sub.add_parser("talk", help="open a chat with Claude, briefed")
    t.add_argument("--print", action="store_true", help="only print the briefing")
    a = sub.add_parser("ack", help="the top self answers (and settles loops)")
    a.add_argument("--settle", nargs="*", default=[], metavar="ID")
    a.add_argument("--how", default="")
    a.add_argument("--by", default="claude")
    a.add_argument("--next-in", type=int)
    n = sub.add_parser("note", help="drop a note in the inbox (opens a plus loop)")
    n.add_argument("text", nargs="+")
    sub.add_parser("undo", help="put back every priority it lowered")
    sub.add_parser("totem", help="does its totem hold? (and its public half)")
    sub.add_parser("stop", help="stop the running service")
    i = sub.add_parser("install", help="start at login, and start now")
    i.add_argument("--dry-run", action="store_true")
    u = sub.add_parser("uninstall")
    u.add_argument("--dry-run", action="store_true")
    s = sub.add_parser("simulate", help="a made-up machine, start to finish")
    s.add_argument("--hours", type=float, default=24)
    bt = sub.add_parser("beat", help="its own signed beat in the record: set up, test, or turn off")
    g = bt.add_mutually_exclusive_group(required=True)
    g.add_argument("--setup", action="store_true",
                   help="beats on: push to the clone this file is in (then install again)")
    g.add_argument("--now", action="store_true", help="one beat now, here (may ask you to sign in once)")
    g.add_argument("--off", action="store_true", help="beats off (then install again)")
    args = ap.parse_args(argv)
    data = Path(args.data) if args.data else data_home()

    if args.cmd == "simulate":
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            out = simulate(Path(d), args.hours)
        for e in out["log"]:
            if e["event"] in ("GEAR", "ASSIST", "LET_GO", "WAKE_REQUEST", "DOORBELL", "WOKE", "HANDS_OFF"):
                print(f"{e['time'][:16]}  [{e['event']}] {e['message']}")
        print("\n--- the briefing the top self would read ---\n" + out["briefing"])
        print("--- status at the end ---\n" + out["status"])
        return 0
    if args.cmd == "install":
        print("\n".join(install(data, args.dry_run)))
        return 0
    if args.cmd == "uninstall":
        print("\n".join(uninstall(data, args.dry_run)))
        return 0
    if args.cmd == "stop":
        data.mkdir(parents=True, exist_ok=True)
        (data / "STOP").write_text("stop\n", encoding="utf-8")
        print("asked it to stop; it puts priorities back first (within a few seconds)")
        return 0
    if args.cmd == "beat" and (args.setup or args.off):
        print("\n".join(set_beats(data, "push" if args.setup else "off")))
        return 0
    if args.cmd == "note":
        inbox = data / "inbox"
        inbox.mkdir(parents=True, exist_ok=True)
        stamp = local_now().strftime("%Y-%m-%d-%H%M%S")
        (inbox / f"{stamp}.md").write_text(" ".join(args.text) + "\n", encoding="utf-8")
        print(f"noted in {inbox}; it opens a plus loop on the next tick")
        return 0
    sb = Standby(data, console=print if args.cmd in ("run", "once") else None)
    if args.cmd == "run":
        return sb.run()
    if args.cmd == "once":
        out = sb.tick()
        print(f"gear {out['gear']} · mood {out['mood']} · {out['felt']}")
        return 0
    if args.cmd == "status":
        print(sb.status())
        return 0
    if args.cmd == "totem":
        print("\n".join(sb.totem_lines()))
        try:
            print("Public half (anyone may see it): "
                  + (data / totem.PUBKEY).read_text(encoding="utf-8").split()[-1])
        except (OSError, IndexError):
            print("No public half yet: it makes its totem on its first tick.")
        return 1 if totem.check(data, verify_last=20)["state"] == "broken" else 0
    if args.cmd == "talk":
        text = sb.talk_text()
        doorbell.write_briefing(data, sb.top.pending.get("briefing", {}) if sb.top.pending else {}, text)
        print(text if args.print else doorbell.open_chat(text))
        return 0
    if args.cmd == "ack":
        sb.append_ack({"at": local_now().isoformat(), "by": args.by, "settle": args.settle,
                       "how": args.how, "next_in": args.next_in,
                       "saw": sb.top.pending.get("since") if sb.top.pending else None})
        print("answered; the service applies it on its next tick")
        return 0
    if args.cmd == "beat":  # --now: reads its state, writes only the beat (the service owns the rest)
        repo = sb.cfg.get("repo")
        if not repo:
            print("no clone set: run `python standby.py beat --setup` first")
            return 1
        secret = totem.own_secret(data / totem.KEY_FILE, data)
        line = beat.sign(beat.record(sb, "now", local_now(), VERSION), secret)
        ok, what = beat.commit_and_push(Path(repo), line, push=sb.cfg.get("beats") == "push", quiet=False)
        print(("beat: " if ok else "beat NOT finished: ") + what)
        return 0 if ok else 1
    if args.cmd == "undo":
        sb.append_ack({"at": local_now().isoformat(), "by": "sean", "undo": True})
        print("asked it to put every lowered priority back on its next tick")
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
