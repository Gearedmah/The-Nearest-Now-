"""
hands.py - the middle self's hands: small, careful help for the computer.

Sean's ask (11 Dec 2026): the middle level "can actually assist the computer
if it needs assisting". The sketch's rule for the body applies: some things
run themselves and can't be meddled with (a heartbeat), others run themselves
but can be taken over when needed (breathing). On a computer, the breathing
the subconscious may take over is a program's priority:

    a runaway   one program taking most of a strained machine (busy over 85%,
                or hot) for several minutes in a row
    the hand    lower that program's priority one step ("below normal"), so
                everything else gets the processor first. Nothing is closed,
                paused or deleted, ever.
    letting go  on Windows the priority is put back once the time is up (30
                minutes) and the program has calmed down, or after 3 hours at most,
                or when it ends. Then it's left alone for an hour. On Mac and Linux
                an ordinary user can't raise a priority again, so there the
                nudge lasts until that program restarts; this is said in the
                log line every time.

It never touches: the system's own programs, the desktop, audio services,
music and recording software (DAWs), the Claude app, the program in front of
Sean (Windows), anything not in his own session, anything already running at
a raised priority (it asked for that, like a DAW does), or its own process.
Add names to `protect` in the config to keep anything else out of its hands.

Modes (config "hands"): "nudge" (act), "watch" (say what it would do, do
nothing), "off".

Memory and a full disk get no hand: the only real fixes (closing a program,
deleting files) aren't reversible, so those go up to the top self instead.

Written by Claude (claude.ai chat, 11 Dec 2026). Idea: Sean Battle.
"""
from __future__ import annotations

import datetime as dt
import os
import sys
from dataclasses import dataclass, field
from typing import Any, Callable, Optional

from os_body import Proc, Reading, clean_name

PROTECT = (
    # operating systems, desktops, audio
    "system", "idle", "registry", "smss", "csrss", "wininit", "winlogon", "services", "lsass",
    "svchost", "dwm", "explorer", "fontdrvhost", "sihost", "taskhostw", "ctfmon", "runtimebroker",
    "searchhost", "searchindexer", "startmenuexperiencehost", "shellexperiencehost", "textinputhost",
    "audiodg", "conhost", "msmpeng", "securityhealthservice", "memcompression", "wudfhost",
    "launchd", "kernel_task", "windowserver", "loginwindow", "finder", "dock", "coreaudiod",
    "systemuiserver", "mds", "mds_stores", "systemd", "init", "kthreadd", "xorg", "xwayland",
    "gnome-shell", "kwin_x11", "kwin_wayland", "plasmashell", "pulseaudio", "pipewire",
    "wireplumber", "jackd", "sshd",
    # music, recording and streaming
    "reaper", "ableton", "live", "fl64", "fl", "flstudio", "fl studio", "cubase", "nuendo",
    "studio one", "studioone", "logic pro", "pro tools", "protools", "audacity", "bitwig",
    "garageband", "mixcraft", "cakewalk", "ardour", "reason", "obs", "obs64", "obs32",
    "audio assault", "amplitube", "guitar rig", "neural dsp",
    # Claude
    "claude",
)
STRAIN_CPU = 85.0
STRAIN_TEMP = 90.0
HOG_SHARE = 25.0      # % of the whole machine
HOG_MINUTES = 6.0     # strained by the same program this long before a hand
NUDGE_MINUTES = 30.0
HOLD_MAX_MINUTES = 180.0   # never hold a program lower than this, whatever happens
REST_MINUTES = 60.0        # after letting go, leave that program alone this long (no flapping)


def protected(name: str, extra: tuple[str, ...] = ()) -> bool:
    n = clean_name(name).lower()
    for p in PROTECT + tuple(x.lower() for x in extra):
        if n == p or (len(p) >= 4 and n.startswith(p)):
            return True
    return False


# ---------------------------------------------------------------- priority, per OS
NORMAL, BELOW_NORMAL = 0x20, 0x4000


def _win_get(pid: int) -> Optional[int]:
    from os_body import QUERY_LIMITED, win
    W = win()
    h = W.open(pid, QUERY_LIMITED)
    if not h:
        return None
    try:
        return int(W.k32.GetPriorityClass(h)) or None
    finally:
        W.close(h)


def _win_set(pid: int, cls: int) -> bool:
    from os_body import QUERY_LIMITED, SET_INFO, win
    W = win()
    h = W.open(pid, SET_INFO | QUERY_LIMITED)
    if not h:
        return False
    try:
        return bool(W.k32.SetPriorityClass(h, cls))
    finally:
        W.close(h)


class Priority:
    """Get and set a program's priority. 'normal' is the only level it will lower
    from; the level it lowers to is 'below normal' (Windows) or nice 10 (Mac, Linux)."""

    def __init__(self) -> None:
        self.windows = sys.platform.startswith("win")

    def get(self, pid: int) -> Optional[str]:
        try:
            if self.windows:
                c = _win_get(pid)
                return {NORMAL: "normal", BELOW_NORMAL: "below"}.get(c or 0, "other" if c else None)
            n = os.getpriority(os.PRIO_PROCESS, pid)
            return "normal" if n == 0 else ("below" if n > 0 else "other")
        except (OSError, AttributeError):
            return None

    def lower(self, pid: int) -> bool:
        try:
            if self.windows:
                return _win_set(pid, BELOW_NORMAL)
            os.setpriority(os.PRIO_PROCESS, pid, 10)
            return True
        except (OSError, AttributeError):
            return False

    def restore(self, pid: int) -> bool:
        try:
            if self.windows:
                return _win_set(pid, NORMAL)
            os.setpriority(os.PRIO_PROCESS, pid, 0)
            return True
        except (OSError, AttributeError):
            return False  # ordinary users can't raise priority on Mac/Linux

    @property
    def undoable(self) -> bool:
        return self.windows


@dataclass
class Nudge:
    pid: int
    name: str
    at: str
    until: str
    undoable: bool
    state: str = "held"   # held / let go / stays
    let_go_at: Optional[str] = None

    def to_dict(self) -> dict[str, Any]:
        return dict(self.__dict__)


@dataclass
class Hands:
    mode: str = "nudge"                  # nudge / watch / off
    protect: tuple[str, ...] = ()
    priority: Any = field(default_factory=Priority)
    foreground: Optional[Callable[[], Optional[int]]] = None
    self_pid: int = field(default_factory=os.getpid)
    strained_since: Optional[str] = None
    hog: Optional[tuple[int, str]] = None
    calm_since: Optional[str] = None
    nudges: list[Nudge] = field(default_factory=list)
    done: list[str] = field(default_factory=list)   # lines for the briefing
    _now: dt.datetime = field(default_factory=dt.datetime.now, repr=False)
    told: set = field(default_factory=set, repr=False)   # each "left it alone" said once

    # ---- seeing the need ----
    def look(self, now: dt.datetime, r: Reading) -> dict[str, Any]:
        """Is the machine strained by one program? Returns what the gears and the
        loops need to know: needs_hand, the hog, and how long."""
        hot = r.temperature is not None and r.temperature >= STRAIN_TEMP
        strained = (r.cpu_pct is not None and r.cpu_pct >= STRAIN_CPU) or hot
        top = r.top_cpu
        out: dict[str, Any] = {"strained": strained, "needs_hand": False, "hog": None, "minutes": 0.0}
        if not strained or top is None or top.share < HOG_SHARE:
            self.strained_since, self.hog = None, None
            if self.calm_since is None:
                self.calm_since = now.isoformat(timespec="seconds")
            return out
        self.calm_since = None
        if protected(top.name, self.protect):
            # the machine is working hard for something trusted (a DAW rendering, the
            # desktop): that's work, not a runaway, and no business of the hands
            self.strained_since, self.hog = None, None
            out["busy_with"] = top.name
            return out
        if self.hog != (top.pid, top.name):
            self.hog, self.strained_since = (top.pid, top.name), now.isoformat(timespec="seconds")
        minutes = (now - dt.datetime.fromisoformat(self.strained_since or now.isoformat())).total_seconds() / 60
        out.update(hog=top, minutes=minutes, hot=hot)
        out["needs_hand"] = minutes >= HOG_MINUTES
        return out

    def why_not(self, p: Proc) -> Optional[str]:
        if self.mode == "off":
            return "hands are off"
        if p.pid == self.self_pid or p.pid <= 4:
            return "it's the system or me"
        if protected(p.name, self.protect):
            return "it's on the protect list"
        if not p.mine:
            return "it isn't in Sean's own session"
        if self.foreground is not None:
            try:
                if self.foreground() == p.pid:
                    return "it's the program in front of Sean"
            except Exception:  # noqa: BLE001
                pass
        if any(n.pid == p.pid and n.state == "held" for n in self.nudges):
            return "it already has a hand on it"
        for n in self.nudges:
            if n.name == p.name and n.state != "held" and n.let_go_at and \
                    (self._now - dt.datetime.fromisoformat(n.let_go_at)).total_seconds() < REST_MINUTES * 60:
                return "it was let go less than an hour ago"
        lvl = self.priority.get(p.pid)
        if lvl != "normal":
            return f"its priority is {lvl or 'unreadable'}, not normal"
        return None

    # ---- acting ----
    def act(self, now: dt.datetime, seen: dict[str, Any], gear: int) -> list[tuple[str, str]]:
        """In gear 2 or 3, put a hand on a runaway. Returns (event, line) pairs to log."""
        out: list[tuple[str, str]] = []
        p: Optional[Proc] = seen.get("hog")
        if gear < 2 or not seen.get("needs_hand") or p is None:
            return out
        self._now = now
        reason = self.why_not(p)
        what = f"{p.name} (pid {p.pid}) at {p.share:.0f}% of the machine for {seen['minutes']:.0f} min"
        if reason:
            quiet = ("it already has a hand on it", "it was let go less than an hour ago")
            key = f"{p.pid}:{reason}"
            if reason not in quiet and key not in self.told:
                self.told.add(key)
                out.append(("HANDS_OFF", f"left {what} alone: {reason}"))
            return out
        if self.mode == "watch":
            out.append(("WOULD_ASSIST", f"would lower the priority of {what} (watch mode)"))
            return out
        if not self.priority.lower(p.pid):
            out.append(("HANDS_OFF", f"tried to lower {what}; the system refused"))
            return out
        undo = self.priority.undoable
        until = now + dt.timedelta(minutes=NUDGE_MINUTES)
        self.nudges.append(Nudge(p.pid, p.name, now.isoformat(timespec="seconds"),
                                 until.isoformat(timespec="seconds"), undo))
        tail = (f"it goes back to normal once it calms down (from {until:%H:%M}), "
                f"when it ends, or in 3 hours at most"
                if undo else "on this system it stays lower until the program restarts")
        line = f"lowered the priority of {what}; nothing closed; {tail}"
        self.done.append(f"{now:%m-%d %H:%M} {line}")
        self.done = self.done[-10:]
        out.append(("ASSIST", line))
        return out

    @property
    def holding(self) -> bool:
        return any(n.state == "held" for n in self.nudges)

    def let_go(self, now: dt.datetime, alive: Callable[[int], bool], force: bool = False,
               reading: Optional[Reading] = None) -> list[tuple[str, str]]:
        """Put priorities back when the time is up and the program has calmed down,
        after HOLD_MAX_MINUTES at most, when it ends, or on undo."""
        out = []
        shares = {p.pid: p.share for p in reading.procs} if reading is not None else {}
        for n in self.nudges:
            if n.state != "held":
                continue
            if not alive(n.pid):
                n.state, n.let_go_at = "let go", now.isoformat(timespec="seconds")
                continue
            held_min = (now - dt.datetime.fromisoformat(n.at)).total_seconds() / 60
            calmed = shares.get(n.pid, 0.0) < HOG_SHARE
            due = force or held_min >= HOLD_MAX_MINUTES or \
                (now >= dt.datetime.fromisoformat(n.until) and calmed)
            if not due:
                continue
            n.let_go_at = now.isoformat(timespec="seconds")
            if n.undoable and self.priority.restore(n.pid):
                n.state = "let go"
                out.append(("LET_GO", f"put {n.name} (pid {n.pid}) back to normal priority"))
            else:
                n.state = "stays"
                out.append(("LET_GO", f"{n.name} (pid {n.pid}) stays at lower priority until it "
                                      "restarts (this system won't let an ordinary user raise it)"))
        self.nudges = [n for n in self.nudges if n.state == "held"] + \
            [n for n in self.nudges if n.state != "held"][-10:]
        return out

    def to_dict(self) -> dict[str, Any]:
        return {"strained_since": self.strained_since, "hog": list(self.hog) if self.hog else None,
                "calm_since": self.calm_since, "nudges": [n.to_dict() for n in self.nudges],
                "done": self.done}

    def load(self, d: dict[str, Any]) -> None:
        d = d or {}
        self.strained_since = d.get("strained_since")
        self.hog = tuple(d["hog"]) if d.get("hog") else None  # type: ignore[assignment]
        self.calm_since = d.get("calm_since")
        self.nudges = [Nudge(**n) for n in d.get("nudges", [])]
        self.done = list(d.get("done", []))
