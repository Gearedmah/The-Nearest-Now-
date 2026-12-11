"""
os_body.py - the real body: the computer the standby service runs on.

The design sketch's first body was simulated because Claude can't see its own
hardware. On Sean's computer there is a real one to tend. This reads its
vital signs with plain Python (no packages; psutil is used only if it happens
to be installed):

    cpu_pct       how busy the whole machine was since the last look
    memory_pct    memory in use (hard ceiling 98%)
    disk_pct      the home drive's fill (hard ceiling 99%)
    temperature   the hottest sensor it can read (Linux; others usually can't
                  without admin rights)
    battery_pct   on battery only, with a hard floor of 5%; plugged in, it's
                  learned separately and never trouble

plus the programs running: which one is using the machine, which uses the most
memory, and which are new. The hard bands are the floor and ceiling the body
must never cross (never learned away); "normal" is learned inside them by the
middle self (core.NormalSense).

Backends: Windows (ctypes, kernel32 and user32), macOS (ps, vm_stat, sysctl,
pmset), Linux (/proc and /sys), or psutil if present. Only the Linux backend
was run in the build session (Claude's workspace is Linux); the Windows and
macOS ones are written to their documented interfaces but untested there.
Every read is wrapped so that a missing reading is skipped, never a crash.

Written by Claude (claude.ai chat, 11 Dec 2026). Idea: Sean Battle.
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Optional

from core import BODY, Signal
from loops import tag

DEFAULT_BANDS: dict[str, dict[str, float]] = {
    "memory_pct": {"ceiling": 98.0, "span": 20.0},
    "disk_pct": {"ceiling": 99.0, "span": 20.0},
    "temperature": {"ceiling": 98.0, "span": 40.0},
    "battery_pct": {"floor": 5.0, "span": 40.0},
}


@dataclass
class Raw:
    """One raw read: cumulative counters, before any differences are taken."""
    wall: float = 0.0
    cpu_busy: Optional[float] = None    # cumulative busy seconds, all cores
    cpu_total: Optional[float] = None   # cumulative seconds, all cores
    memory_pct: Optional[float] = None
    disk_pct: Optional[float] = None
    temperature: Optional[float] = None
    battery: Optional[tuple[float, bool]] = None   # (percent, plugged in)
    procs: list[tuple[int, str, float, float, bool]] = field(default_factory=list)
    #        pid, name, cumulative cpu seconds, rss bytes, mine (the user's own session)
    notes: list[str] = field(default_factory=list)


@dataclass
class Proc:
    pid: int
    name: str
    share: float      # % of the whole machine since the last look
    rss_mb: float
    mine: bool

    @property
    def tag(self) -> str:
        return tag("proc", self.name)


@dataclass
class Reading:
    signals: list[Signal]
    procs: list[Proc]
    cpu_pct: Optional[float]
    temperature: Optional[float]
    battery: Optional[tuple[float, bool]]
    backend: str
    notes: list[str]
    tags_for: dict[str, list[str]]

    @property
    def top_cpu(self) -> Optional[Proc]:
        return self.procs[0] if self.procs else None

    @property
    def top_mem(self) -> Optional[Proc]:
        return max(self.procs, key=lambda p: p.rss_mb) if self.procs else None


def clean_name(name: str) -> str:
    n = os.path.basename(str(name).replace("\\", "/")).strip()
    return re.sub(r"\.exe$", "", n, flags=re.I) or "?"


# ---------------------------------------------------------------- Linux
def _read(path: str) -> str:
    with open(path, encoding="utf-8", errors="replace") as f:
        return f.read()


def raw_linux() -> Raw:
    r = Raw(wall=time.monotonic())
    try:
        parts = [float(x) for x in _read("/proc/stat").splitlines()[0].split()[1:9]]
        r.cpu_total = sum(parts) / os.sysconf("SC_CLK_TCK")
        r.cpu_busy = r.cpu_total - (parts[3] + parts[4]) / os.sysconf("SC_CLK_TCK")
    except (OSError, ValueError, IndexError):
        r.notes.append("cpu: /proc/stat unreadable")
    try:
        mem = {}
        for line in _read("/proc/meminfo").splitlines():
            k, _, v = line.partition(":")
            mem[k] = float(v.split()[0])
        r.memory_pct = 100.0 * (1 - mem["MemAvailable"] / mem["MemTotal"])
    except (OSError, ValueError, KeyError, ZeroDivisionError):
        r.notes.append("memory: /proc/meminfo unreadable")
    r.temperature = _linux_temp()
    r.battery = _linux_battery()
    tck = os.sysconf("SC_CLK_TCK")
    page = os.sysconf("SC_PAGE_SIZE")
    uid = os.getuid()
    for d in os.listdir("/proc"):
        if not d.isdigit():
            continue
        try:
            s = _read(f"/proc/{d}/stat")
            rp = s.rfind(")")
            name = s[s.find("(") + 1:rp]
            rest = s[rp + 2:].split()
            cpu = (float(rest[11]) + float(rest[12])) / tck
            rss = float(rest[21]) * page
            mine = os.stat(f"/proc/{d}").st_uid == uid
            r.procs.append((int(d), name, cpu, rss, mine))
        except (OSError, ValueError, IndexError):
            continue
    return r


def _linux_temp() -> Optional[float]:
    best = None
    preferred = ("x86_pkg_temp", "cpu", "soc", "coretemp", "k10temp", "tctl", "acpitz")
    for z in sorted(Path("/sys/class/thermal").glob("thermal_zone*")):
        try:
            kind = _read(str(z / "type")).strip().lower()
            v = float(_read(str(z / "temp")).strip()) / 1000.0
        except (OSError, ValueError):
            continue
        if 1.0 < v < 150.0 and any(p in kind for p in preferred):
            best = v if best is None else max(best, v)
    return best


def _linux_battery() -> Optional[tuple[float, bool]]:
    pct, plugged, found = None, None, False
    for ps in Path("/sys/class/power_supply").glob("*"):
        try:
            kind = _read(str(ps / "type")).strip()
            if kind == "Battery":
                pct = float(_read(str(ps / "capacity")).strip())
                found = True
                st = _read(str(ps / "status")).strip().lower()
                if plugged is None:
                    plugged = st in ("charging", "full", "not charging")
            elif kind == "Mains":
                plugged = _read(str(ps / "online")).strip() == "1"
        except (OSError, ValueError):
            continue
    return (pct, bool(plugged)) if found and pct is not None else None


# ---------------------------------------------------------------- macOS
def _run(args: list[str], timeout: float = 10) -> str:
    try:
        return subprocess.run(args, capture_output=True, text=True, timeout=timeout).stdout
    except (OSError, subprocess.SubprocessError):
        return ""


def _ps_time(s: str) -> float:
    days = 0.0
    if "-" in s:
        d, s = s.split("-", 1)
        days = float(d)
    secs = 0.0
    for part in s.split(":"):
        secs = secs * 60 + float(part)
    return days * 86400 + secs


def raw_mac() -> Raw:
    r = Raw(wall=time.monotonic())
    uid = os.getuid()
    for line in _run(["ps", "-axo", "pid=,uid=,rss=,time=,comm="]).splitlines():
        bits = line.split(None, 4)
        if len(bits) < 5:
            continue
        try:
            r.procs.append((int(bits[0]), clean_name(bits[4]), _ps_time(bits[3]),
                            float(bits[2]) * 1024, int(bits[1]) == uid))
        except ValueError:
            continue
    try:
        total = float(_run(["sysctl", "-n", "hw.memsize"]).strip())
        vm = _run(["vm_stat"])
        page = float(re.search(r"page size of (\d+)", vm).group(1))  # type: ignore[union-attr]
        pages = {k.strip(): float(v.strip(" .")) for k, v in
                 (ln.split(":", 1) for ln in vm.splitlines()[1:] if ":" in ln)}
        free = sum(pages.get(k, 0.0) for k in ("Pages free", "Pages inactive", "Pages speculative",
                                                 "Pages purgeable"))
        r.memory_pct = max(0.0, min(100.0, 100.0 * (1 - free * page / total)))
    except (ValueError, AttributeError, ZeroDivisionError):
        r.notes.append("memory: vm_stat unreadable")
    batt = _run(["pmset", "-g", "batt"])
    m = re.search(r"(\d+)%", batt)
    if m and "InternalBattery" in batt:
        r.battery = (float(m.group(1)), "AC Power" in batt)
    r.notes.append("temperature: not readable on macOS without admin rights")
    return r


# ---------------------------------------------------------------- Windows
class _Win:
    """kernel32/user32 through ctypes, set up once."""

    def __init__(self) -> None:
        import ctypes
        from ctypes import wintypes as w
        self.ct, self.w = ctypes, w
        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        u32 = ctypes.WinDLL("user32", use_last_error=True)
        self.k32, self.u32 = k32, u32

        class FILETIME(ctypes.Structure):
            _fields_ = [("lo", w.DWORD), ("hi", w.DWORD)]

        class MEMORYSTATUSEX(ctypes.Structure):
            _fields_ = [("dwLength", w.DWORD), ("dwMemoryLoad", w.DWORD),
                        ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                        ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                        ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                        ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]

        class SYSTEM_POWER_STATUS(ctypes.Structure):
            _fields_ = [("ACLineStatus", w.BYTE), ("BatteryFlag", w.BYTE),
                        ("BatteryLifePercent", w.BYTE), ("SystemStatusFlag", w.BYTE),
                        ("BatteryLifeTime", w.DWORD), ("BatteryFullLifeTime", w.DWORD)]

        class PROCESSENTRY32W(ctypes.Structure):
            _fields_ = [("dwSize", w.DWORD), ("cntUsage", w.DWORD), ("th32ProcessID", w.DWORD),
                        ("th32DefaultHeapID", ctypes.c_size_t), ("th32ModuleID", w.DWORD),
                        ("cntThreads", w.DWORD), ("th32ParentProcessID", w.DWORD),
                        ("pcPriClassBase", w.LONG), ("dwFlags", w.DWORD),
                        ("szExeFile", w.WCHAR * 260)]

        class PROCESS_MEMORY_COUNTERS(ctypes.Structure):
            _fields_ = [("cb", w.DWORD), ("PageFaultCount", w.DWORD),
                        ("PeakWorkingSetSize", ctypes.c_size_t), ("WorkingSetSize", ctypes.c_size_t),
                        ("QuotaPeakPagedPoolUsage", ctypes.c_size_t), ("QuotaPagedPoolUsage", ctypes.c_size_t),
                        ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                        ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                        ("PagefileUsage", ctypes.c_size_t), ("PeakPagefileUsage", ctypes.c_size_t)]

        class LASTINPUTINFO(ctypes.Structure):
            _fields_ = [("cbSize", w.UINT), ("dwTime", w.DWORD)]

        self.FILETIME, self.MEMORYSTATUSEX = FILETIME, MEMORYSTATUSEX
        self.SYSTEM_POWER_STATUS, self.PROCESSENTRY32W = SYSTEM_POWER_STATUS, PROCESSENTRY32W
        self.PMC, self.LASTINPUTINFO = PROCESS_MEMORY_COUNTERS, LASTINPUTINFO
        P = ctypes.POINTER
        k32.GetSystemTimes.argtypes = [P(FILETIME), P(FILETIME), P(FILETIME)]
        k32.GetSystemTimes.restype = w.BOOL
        k32.GlobalMemoryStatusEx.argtypes = [P(MEMORYSTATUSEX)]
        k32.GlobalMemoryStatusEx.restype = w.BOOL
        k32.GetSystemPowerStatus.argtypes = [P(SYSTEM_POWER_STATUS)]
        k32.GetSystemPowerStatus.restype = w.BOOL
        k32.CreateToolhelp32Snapshot.argtypes = [w.DWORD, w.DWORD]
        k32.CreateToolhelp32Snapshot.restype = w.HANDLE
        k32.Process32FirstW.argtypes = [w.HANDLE, P(PROCESSENTRY32W)]
        k32.Process32FirstW.restype = w.BOOL
        k32.Process32NextW.argtypes = [w.HANDLE, P(PROCESSENTRY32W)]
        k32.Process32NextW.restype = w.BOOL
        k32.OpenProcess.argtypes = [w.DWORD, w.BOOL, w.DWORD]
        k32.OpenProcess.restype = w.HANDLE
        k32.CloseHandle.argtypes = [w.HANDLE]
        k32.CloseHandle.restype = w.BOOL
        k32.GetProcessTimes.argtypes = [w.HANDLE, P(FILETIME), P(FILETIME), P(FILETIME), P(FILETIME)]
        k32.GetProcessTimes.restype = w.BOOL
        k32.K32GetProcessMemoryInfo.argtypes = [w.HANDLE, P(PROCESS_MEMORY_COUNTERS), w.DWORD]
        k32.K32GetProcessMemoryInfo.restype = w.BOOL
        k32.ProcessIdToSessionId.argtypes = [w.DWORD, P(w.DWORD)]
        k32.ProcessIdToSessionId.restype = w.BOOL
        k32.GetCurrentProcessId.restype = w.DWORD
        k32.GetPriorityClass.argtypes = [w.HANDLE]
        k32.GetPriorityClass.restype = w.DWORD
        k32.SetPriorityClass.argtypes = [w.HANDLE, w.DWORD]
        k32.SetPriorityClass.restype = w.BOOL
        k32.GetTickCount.restype = w.DWORD
        k32.GetExitCodeProcess.argtypes = [w.HANDLE, P(w.DWORD)]
        k32.GetExitCodeProcess.restype = w.BOOL
        u32.GetLastInputInfo.argtypes = [P(LASTINPUTINFO)]
        u32.GetLastInputInfo.restype = w.BOOL
        u32.GetForegroundWindow.restype = w.HWND
        u32.GetWindowThreadProcessId.argtypes = [w.HWND, P(w.DWORD)]
        u32.GetWindowThreadProcessId.restype = w.DWORD
        self.invalid = ctypes.c_void_p(-1).value
        sess = w.DWORD(0)
        k32.ProcessIdToSessionId(k32.GetCurrentProcessId(), ctypes.byref(sess))
        self.session = sess.value

    @staticmethod
    def secs(ft: Any) -> float:
        return ((ft.hi << 32) | ft.lo) / 1e7

    def open(self, pid: int, access: int) -> Optional[int]:
        h = self.k32.OpenProcess(access, False, pid)
        return h or None

    def close(self, h: Optional[int]) -> None:
        if h:
            self.k32.CloseHandle(h)

    def idle_seconds(self) -> Optional[float]:
        li = self.LASTINPUTINFO()
        li.cbSize = self.ct.sizeof(li)
        if not self.u32.GetLastInputInfo(self.ct.byref(li)):
            return None
        return ((self.k32.GetTickCount() - li.dwTime) & 0xFFFFFFFF) / 1000.0

    def foreground_pid(self) -> Optional[int]:
        hwnd = self.u32.GetForegroundWindow()
        if not hwnd:
            return None
        pid = self.w.DWORD(0)
        self.u32.GetWindowThreadProcessId(hwnd, self.ct.byref(pid))
        return pid.value or None


_WIN: Optional[_Win] = None


def win() -> _Win:
    global _WIN
    if _WIN is None:
        _WIN = _Win()
    return _WIN


QUERY_LIMITED, VM_READ, SET_INFO = 0x1000, 0x0010, 0x0200


def raw_windows() -> Raw:
    W = win()
    ct, k32 = W.ct, W.k32
    r = Raw(wall=time.monotonic())
    idle, kern, user = W.FILETIME(), W.FILETIME(), W.FILETIME()
    if k32.GetSystemTimes(ct.byref(idle), ct.byref(kern), ct.byref(user)):
        r.cpu_total = W.secs(kern) + W.secs(user)   # kernel time includes idle time
        r.cpu_busy = r.cpu_total - W.secs(idle)
    ms = W.MEMORYSTATUSEX()
    ms.dwLength = ct.sizeof(ms)
    if k32.GlobalMemoryStatusEx(ct.byref(ms)) and ms.ullTotalPhys:
        r.memory_pct = 100.0 * (1 - ms.ullAvailPhys / ms.ullTotalPhys)
    ps = W.SYSTEM_POWER_STATUS()
    if k32.GetSystemPowerStatus(ct.byref(ps)) and not (ps.BatteryFlag & 128) \
            and ps.BatteryLifePercent != 255:
        r.battery = (float(ps.BatteryLifePercent), ps.ACLineStatus == 1)
    r.notes.append("temperature: Windows doesn't share it without admin rights")
    snap = k32.CreateToolhelp32Snapshot(0x2, 0)
    if snap in (None, W.invalid):
        r.notes.append("programs: no process snapshot")
        return r
    try:
        pe = W.PROCESSENTRY32W()
        pe.dwSize = ct.sizeof(pe)
        ok = k32.Process32FirstW(snap, ct.byref(pe))
        while ok:
            pid, name = int(pe.th32ProcessID), clean_name(pe.szExeFile)
            if pid > 4:
                h = W.open(pid, QUERY_LIMITED | VM_READ) or W.open(pid, QUERY_LIMITED)
                if h:
                    try:
                        c, e, kt, ut = W.FILETIME(), W.FILETIME(), W.FILETIME(), W.FILETIME()
                        cpu = W.secs(kt) + W.secs(ut) if k32.GetProcessTimes(
                            h, ct.byref(c), ct.byref(e), ct.byref(kt), ct.byref(ut)) else 0.0
                        pmc = W.PMC()
                        pmc.cb = ct.sizeof(pmc)
                        rss = float(pmc.WorkingSetSize) if k32.K32GetProcessMemoryInfo(
                            h, ct.byref(pmc), pmc.cb) else 0.0
                        sess = W.w.DWORD(0)
                        mine = bool(k32.ProcessIdToSessionId(pid, ct.byref(sess))) \
                            and sess.value == W.session and W.session != 0
                        r.procs.append((pid, name, cpu, rss, mine))
                    finally:
                        W.close(h)
            ok = k32.Process32NextW(snap, ct.byref(pe))
    finally:
        k32.CloseHandle(snap)
    return r


# ---------------------------------------------------------------- psutil (optional)
def raw_psutil() -> Raw:
    import psutil  # type: ignore
    r = Raw(wall=time.monotonic())
    t = psutil.cpu_times()
    total = sum(t)
    r.cpu_total, r.cpu_busy = total, total - t.idle - getattr(t, "iowait", 0.0)
    r.memory_pct = float(psutil.virtual_memory().percent)
    try:
        b = psutil.sensors_battery()
        if b is not None:
            r.battery = (float(b.percent), bool(b.power_plugged))
    except (AttributeError, NotImplementedError):
        pass
    try:
        temps = psutil.sensors_temperatures()  # Linux, FreeBSD
        vals = [x.current for v in temps.values() for x in v if 1 < (x.current or 0) < 150]
        r.temperature = max(vals) if vals else None
    except (AttributeError, NotImplementedError):
        pass
    me = None
    try:
        me = psutil.Process().username()
    except Exception:  # noqa: BLE001
        pass
    for p in psutil.process_iter(["pid", "name", "username"]):
        try:
            ct = p.cpu_times()
            r.procs.append((p.info["pid"], clean_name(p.info["name"] or "?"), ct.user + ct.system,
                            float(p.memory_info().rss), p.info.get("username") == me))
        except Exception:  # noqa: BLE001 (gone, denied)
            continue
    return r


def pick_backend(prefer_psutil: bool = True) -> tuple[str, Callable[[], Raw]]:
    if prefer_psutil:
        try:
            import psutil  # type: ignore  # noqa: F401
            return "psutil", raw_psutil
        except ImportError:
            pass
    if sys.platform.startswith("win"):
        return "windows", raw_windows
    if sys.platform == "darwin":
        return "macos", raw_mac
    return "linux", raw_linux


# ---------------------------------------------------------------- the body
class OSBody:
    """Reads the machine and turns counters into rates and Signals."""

    def __init__(self, backend: Optional[Callable[[], Raw]] = None, name: str = "",
                 bands: Optional[dict[str, dict[str, float]]] = None,
                 home: Optional[Path] = None, ncpu: Optional[int] = None):
        if backend is None:
            name, backend = pick_backend()
        self.backend_name = name or "custom"
        self.backend = backend
        self.bands = {k: dict(v) for k, v in DEFAULT_BANDS.items()}
        for k, v in (bands or {}).items():
            self.bands.setdefault(k, {}).update(v)
        self.home = home or Path.home()
        self.ncpu = ncpu or os.cpu_count() or 1
        self.prev: Optional[Raw] = None
        self.prev_cpu: dict[int, tuple[str, float]] = {}

    def _band(self, name: str) -> dict[str, Any]:
        b = self.bands.get(name, {})
        return {"floor": b.get("floor"), "ceiling": b.get("ceiling"), "span": b.get("span")}

    def read(self) -> Reading:
        try:
            raw = self.backend()
        except Exception as e:  # noqa: BLE001 - a body that can't be read is a note, not a crash
            raw = Raw(wall=time.monotonic(), notes=[f"read failed: {e!r}"[:200]])
        if raw.disk_pct is None:
            try:
                u = shutil.disk_usage(self.home)
                raw.disk_pct = 100.0 * u.used / u.total
            except OSError:
                pass
        prev, self.prev = self.prev, raw
        wall = (raw.wall - prev.wall) if prev else 0.0
        procs: list[Proc] = []
        seen: dict[int, tuple[str, float]] = {}
        for pid, name, cpu, rss, mine in raw.procs:
            seen[pid] = (name, cpu)
            share = 0.0
            if wall > 0:
                before = self.prev_cpu.get(pid)
                if before is not None and before[0] == name:
                    used = cpu - before[1]
                else:  # new since the last look: all its time is recent, if that's plausible
                    used = cpu if cpu <= wall * self.ncpu * 1.05 else 0.0
                share = max(0.0, min(100.0, 100.0 * used / (wall * self.ncpu)))
            procs.append(Proc(pid, name, share, rss / 2**20, mine))
        self.prev_cpu = seen
        procs.sort(key=lambda p: -p.share)
        cpu_pct = None
        if prev and wall > 0:
            if raw.cpu_total is not None and prev.cpu_total is not None \
                    and raw.cpu_total > prev.cpu_total and raw.cpu_busy is not None \
                    and prev.cpu_busy is not None:
                cpu_pct = 100.0 * (raw.cpu_busy - prev.cpu_busy) / (raw.cpu_total - prev.cpu_total)
            else:
                cpu_pct = sum(p.share for p in procs)
            cpu_pct = max(0.0, min(100.0, cpu_pct))
        return self._signals(raw, procs, cpu_pct)

    def _signals(self, raw: Raw, procs: list[Proc], cpu_pct: Optional[float]) -> Reading:
        src = f"this computer ({self.backend_name})"
        sig: list[Signal] = []
        tags_for: dict[str, list[str]] = {}
        top = procs[0] if procs and procs[0].share >= 10 else None
        topm = max(procs, key=lambda p: p.rss_mb) if procs else None
        if cpu_pct is not None:
            sig.append(Signal("cpu_pct", cpu_pct, BODY, src, "%", watch="high"))
            if top:
                tags_for["cpu_pct"] = [top.tag]
        if raw.memory_pct is not None:
            sig.append(Signal("memory_pct", raw.memory_pct, BODY, src, "%", **self._band("memory_pct")))
            if topm:
                tags_for["memory_pct"] = [topm.tag]
        if raw.disk_pct is not None:
            sig.append(Signal("disk_pct", raw.disk_pct, BODY, f"{src}: home drive", "%",
                              **self._band("disk_pct")))
        if raw.temperature is not None:
            sig.append(Signal("temperature", raw.temperature, BODY, src, "C", **self._band("temperature")))
            if top:
                tags_for["temperature"] = [top.tag]
        if raw.battery is not None:
            pct, plugged = raw.battery
            if plugged:
                sig.append(Signal("battery_pct", pct, BODY, f"{src}: battery", "%", context="plugged",
                                  watch="low"))
            else:
                sig.append(Signal("battery_pct", pct, BODY, f"{src}: battery", "%",
                                  context="battery", **self._band("battery_pct")))
                if top:
                    tags_for["battery_pct"] = [top.tag]
        return Reading(sig, procs, cpu_pct, raw.temperature, raw.battery, self.backend_name,
                       raw.notes, tags_for)
