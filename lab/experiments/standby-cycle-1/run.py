"""standby-cycle-1: four days away and one return, on temp copies of heartbeat/data.
Only the clock is replaced. Never writes to heartbeat/data."""
import contextlib, datetime as dt, hashlib, io, json, shutil, sys, tempfile
from collections import Counter
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
DATA = ROOT / "heartbeat" / "data"
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "heartbeat"))
import heartbeat_v05_1 as hb

def digest():
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(DATA.iterdir())}

def T(s):
    return dt.datetime.fromisoformat(s)

class Run:
    def __init__(self, name):
        self.name, self.bad = name, []
        self.dir = Path(tempfile.mkdtemp(prefix="standby-cycle-"))
        self.data = self.dir / "data"
        shutil.copytree(DATA, self.data)
        self.log = self.data / "heartbeat_log.jsonl"
        self.orig = self.log.read_text(encoding="utf-8").splitlines()
        self.page = ["ZERO NODE (synthetic page)"]
        print(f"\n== {name}")

    def stamp(self, kind, when, who="Thessik · L3 · voice"):
        self.page.append(f"{kind} | {when} | {who} | synthetic line")

    def new(self):
        return [json.loads(x) for x in self.log.read_text(encoding="utf-8").splitlines()[len(self.orig):]]

    def pulse(self, when, want=None):
        page = self.dir / "page.txt"
        page.write_text("\n".join(self.page) + "\n", encoding="utf-8")
        hb.local_now = lambda tz=None: T(when)
        before, buf = len(self.new()), io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = hb.main(["--challenge", "--responder", "claude-scheduled", "--seam-log", str(page),
                          "--data-dir", str(self.data)])
        state = json.loads((self.data / "host_state.json").read_text())["liveness"]
        events = [e["event"] for e in self.new()[before:]]
        said = next((x for x in buf.getvalue().splitlines() if x.startswith(("HOST ", "SLEEP", "CHALLENGE"))), "?")
        challenged = "SESSION_CHALLENGE" in events
        ok = rc == 0 and (want is None or (state == want and challenged == (want == "ALIVE")))
        if not ok:
            self.bad.append(f"{when}: {state}, challenge={challenged}, wanted {want}")
        print(f"{when} {state:8} {dict(Counter(events))} | {said}{'' if ok else '  <-- NOT AS WANTED'}")
        return state, events

    def close(self):
        lines = self.log.read_text(encoding="utf-8").splitlines()
        chain = hb.AppendOnlyLog(self.log, console=None).verify_chain()
        if lines[:len(self.orig)] != self.orig:
            self.bad.append("original log lines changed")
        if chain:
            self.bad.append(f"chain: {chain}")
        print(f"chain problems: {chain or 'none'}; original {len(self.orig)} lines kept: "
              f"{lines[:len(self.orig)] == self.orig}; lines added: {len(lines) - len(self.orig)}")
        shutil.rmtree(self.dir)
        return self.bad

before, bad = digest(), []
for kind in ("PICKUP", "HANDOFF"):
    r = Run(f"four days away, return by {kind}")
    r.stamp("PICKUP", "2026-12-31 18:00")
    r.pulse("2026-12-31T20:47:00", "ALIVE")
    mark = len(r.new())
    for d in (1, 2, 3, 4):
        r.stamp("HEARTBEAT", f"2027-01-0{d} 12:00", "Thessik · L1 · pulse (claude-scheduled)")
        r.stamp("PICKUP", f"2027-01-0{d} 12:30", "claude-scheduled")
        r.pulse(f"2027-01-0{d}T20:47:00", "STANDBY")
    r.stamp(kind, "2027-01-05 12:00")
    r.pulse("2027-01-05T20:47:00", "ALIVE")
    c = Counter(e["event"] for e in r.new()[mark:])
    if c["HOST_UNREACHABLE"] != 1 or c["HOST_RETURNED"] != 1:
        r.bad.append(f"entries/returns: {c['HOST_UNREACHABLE']}/{c['HOST_RETURNED']}")
    print("since day 0:", dict(c))
    bad += r.close()

for stamp, want in (("20:48", "ALIVE"), ("20:46", "STANDBY")):
    r = Run(f"threshold: last stamp 31 Dec {stamp}, pulse 1 Jan 20:47")
    r.stamp("PICKUP", "2026-12-31 18:00")
    r.pulse("2026-12-31T20:47:00", "ALIVE")
    r.stamp("PICKUP", f"2026-12-31 {stamp}")
    r.pulse("2027-01-01T20:47:00", want)
    bad += r.close()

r = Run("PROBE (outside the pass mark): PICKUP inside the backoff")
r.stamp("PICKUP", "2026-12-31 18:00")
r.pulse("2026-12-31T20:47:00")
r.pulse("2027-01-01T20:47:00")
r.stamp("PICKUP", "2027-01-01 20:55")
r.pulse("2027-01-01T21:00:00")
r.pulse("2027-01-01T21:18:00")
bad += r.close()

same = digest() == before
if not same:
    bad.append("heartbeat/data changed")
print(f"\nheartbeat/data byte-identical: {same}")
print("PASS" if not bad else "MISS: " + "; ".join(bad))
