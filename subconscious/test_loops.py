"""Tests for open loops, gears and the machine-level standby (claude.ai chat, 11 Dec 2026).

Spec tests 1 to 7 ("Open Loops and Gears v0.1", section 7) come first; test 8,
"the existing tests still pass", is test_subconscious.py itself.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import random
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import standby as sbm  # noqa: E402
from core import BODY, GUESS, KNOWLEDGE, MEMORY, Signal  # noqa: E402
from gears import GearBox  # noqa: E402
from gut import MiddleSelf  # noqa: E402
from hands import Hands, protected  # noqa: E402
from loops import FLOOR, LoopPool, tags_from_text  # noqa: E402
from os_body import OSBody, Proc, Raw, Reading  # noqa: E402
from subconscious import simulate  # noqa: E402

T0 = dt.datetime(2026, 12, 11, 9, 0)


def pool_with(*specs, now=T0):
    p = LoopPool()
    out = []
    for i, (sign, tags) in enumerate(specs):
        out.append(p.open(now, sign, f"loop {i}", tags, BODY, key=f"k{i}"))
    return p, out


# ---------------- spec test 1: a plus and a minus cross; two minuses don't ----------------
def test_plus_and_minus_on_a_rare_tag_cross_but_two_minuses_dont():
    p, (a, b) = pool_with((1, ["proc:renderfarm"]), (-1, ["proc:renderfarm"]))
    cs = p.crossings(T0)
    assert len(cs) == 1 and cs[0].kind == "X" and cs[0].strength == pytest.approx(0.5)
    q, _ = pool_with((-1, ["proc:renderfarm"]), (-1, ["proc:renderfarm"]))
    assert q.crossings(T0) == []


def test_a_crossing_needs_strength_and_weight():
    p, (a, b) = pool_with((1, ["topic:x"]), (-1, ["topic:x"]))
    later = T0 + dt.timedelta(hours=72 * 2)  # both at weight 0.25: 0.5 x 0.25 x 0.25 < 0.25
    assert p.crossings(later) == []


# ---------------- spec test 2: a 3D object reaches gear 3 ----------------
def test_three_loops_on_one_tag_with_both_signs_make_a_3d_object_and_gear_3():
    p, _ = pool_with((1, ["file:heartbeat_log"]), (-1, ["file:heartbeat_log"]),
                     (-1, ["file:heartbeat_log", "signal:totem"]))
    cs = [c for c in p.crossings(T0) if c.kind == "3D"]
    assert len(cs) == 1 and cs[0].strength == pytest.approx(2 / 3, abs=1e-3)
    box = GearBox()
    note = box.shift(T0, live=3, crossings=3, objects_3d=1, urgent=False)
    assert box.gear == 3 and "3D" in note
    q, _ = pool_with((-1, ["file:x"]), (-1, ["file:x"]), (-1, ["file:x"]))
    assert q.crossings(T0) == []  # three of one sign: more of the same


# ---------------- spec test 3: no flicker ----------------
def test_hovering_at_15_and_16_rises_once_and_doesnt_drop_until_under_12():
    box = GearBox()
    notes = [box.shift(T0, n, 0, 0, False) for n in (15, 16, 15, 16, 15, 13, 12)]
    assert [n for n in notes if n] == [notes[1]] and box.gear == 2
    assert box.shift(T0, 11, 0, 0, False) is not None and box.gear == 1
    box.shift(T0, 32, 0, 0, False)
    assert box.gear == 3
    assert box.shift(T0, 25, 0, 0, False) is None and box.gear == 3
    box.shift(T0, 23, 0, 0, False)
    assert box.gear == 2


# ---------------- spec test 4: the floor ----------------
def test_settling_stops_at_the_floor_of_4():
    p, loops = pool_with((1, ["a:1"]), (1, ["a:2"]), (1, ["a:3"]), (-1, ["a:4"]), (-1, ["a:5"]),
                         (-1, ["a:6"]))
    res = p.settle(T0, [lp.id for lp in loops], "all done", by="test")
    assert len(res["settled"]) == 2 and len(res["held"]) == 4
    c = p.counts()
    assert c["plus"] + c["minus"] == FLOOR and c["plus"] == 2 and c["minus"] == 2
    # a new loop raises the count, so the oldest held loop can settle
    p.open(T0 + dt.timedelta(hours=1), 1, "new", ["a:7"], BODY, key="new")
    assert sum(1 for lp in p.loops.values() if lp.state == "settled") == 3


def test_held_loops_dont_cross_but_come_back_if_touched():
    p, (a, b) = pool_with((1, ["proc:x"]), (-1, ["proc:x"]))
    p.settle(T0, [a.id, b.id], "talked it over")
    assert {lp.state for lp in p.loops.values()} == {"held"} and p.crossings(T0) == []
    p.open(T0 + dt.timedelta(hours=1), -1, "again", ["proc:x"], BODY, key="k1")
    assert b.state == "open"


# ---------------- spec test 5: fading ----------------
def test_a_loop_halves_in_72_hours_and_fades_after_about_10_days():
    p, (a,) = pool_with((1, ["topic:x"]))
    assert a.weight_at(T0 + dt.timedelta(hours=72)) == pytest.approx(0.5)
    assert p.fade(T0 + dt.timedelta(days=9)) == []
    assert p.fade(T0 + dt.timedelta(days=10.5)) == [a] and a.state == "faded"
    assert p.counts()["plus"] == 0


def test_the_same_event_again_touches_instead_of_opening_twice():
    p = LoopPool()
    a = p.open(T0, -1, "hot", ["signal:temperature"], BODY, key="gut:temperature")
    b = p.open(T0 + dt.timedelta(hours=72), -1, "hotter", ["signal:temperature"], BODY,
               key="gut:temperature")
    assert a is b and len(p.loops) == 1 and a.weight == pytest.approx(0.8) and a.what == "hotter"


def test_a_settled_note_isnt_reopened_until_it_changes():
    p = LoopPool()
    a = p.open(T0, 1, "note", ["topic:x"], MEMORY, key="inbox:a.md", stamp="1")
    for i in range(4):
        p.open(T0, -1 if i < 2 else 1, f"m{i}", [f"s:{i}"], BODY, key=f"m{i}")
    p.settle(T0, [a.id], "answered")
    assert a.state == "settled"
    assert p.open(T0, 1, "note", ["topic:x"], MEMORY, key="inbox:a.md", stamp="1") is None
    assert p.open(T0, 1, "note, edited", ["topic:x"], MEMORY, key="inbox:a.md", stamp="2") is not None


# ---------------- spec test 6: common tags ----------------
def test_a_common_tag_alone_never_makes_a_crossing():
    p, _ = pool_with((1, ["person:sean"]), (-1, ["person:sean"]))
    assert p.crossings(T0) == []
    q, _ = pool_with((1, ["person:sean", "topic:drums"]), (-1, ["person:sean", "topic:drums"]))
    cs = q.crossings(T0)
    assert len(cs) == 1 and cs[0].tags == ("topic:drums",)


def test_a_loop_needs_a_tag_and_a_known_label():
    p = LoopPool()
    with pytest.raises(ValueError):
        p.open(T0, 1, "no tags", [], BODY)
    with pytest.raises(ValueError):
        p.open(T0, 1, "x", ["a:b"], "HUNCH")
    with pytest.raises(ValueError):
        p.open(T0, 0, "x", ["a:b"], BODY)


# ---------------- spec test 7: four days with the fan fault ----------------
def test_four_days_with_the_fan_fault_ring_the_crossing_once_and_fall_back(tmp_path):
    out = simulate(tmp_path, days=4, fault="fan", fault_at_h=30)
    loops = out["loop_log"]
    minus = [e for e in loops if e["event"] == "LOOP_OPEN" and e["sign"] == -1]
    assert minus and all(e["time"] >= "2026-12-12T06:00" for e in minus)  # the fault opened them
    crossings = [e for e in loops if e["event"] == "CROSSING"]
    assert any(e["kind"] == "3D" for e in crossings)
    rings = [e for e in out["log"] if e["event"] == "WAKE_REQUEST" and "crossing" in e["message"]]
    assert len(rings) == 1
    answered = [e for e in loops if e["event"] in ("LOOP_SETTLED", "LOOP_HELD")]
    assert answered and answered[0]["time"] >= rings[0]["time"]
    gear = [e for e in out["log"] if e["event"] == "GEAR"]
    up3 = next(i for i, e in enumerate(gear) if "-> 3" in e["message"] and "3D" in e["message"])
    assert any("-> 1" in e["message"] for e in gear[up3:])
    assert out["cutoff_hits"] == 0


# ---------------- dreams ----------------
def test_dreams_are_faint_guesses_that_never_cross_or_count():
    p = LoopPool()
    p.open(T0, -1, "suno is slow", ["proc:suno"], BODY, key="a")
    p.open(T0, -1, "new files in suno", ["folder:suno"], BODY, key="b")
    later = T0 + dt.timedelta(hours=2)
    made = p.dream(later, random.Random(1), pairs=3)
    assert made and made[0].source == GUESS and made[0].weight == pytest.approx(0.4)
    assert all(t.startswith("dream:") for t in made[0].tags)
    assert p.counts()["dreams"] == 1 and p.counts()["plus"] == 0
    assert p.crossings(later) == []
    p.dream(later + dt.timedelta(minutes=5), random.Random(1), pairs=3)
    assert made[0].weight > 0.4  # dreamt again: stronger


def test_tags_from_text_links_a_note_to_what_it_talks_about():
    tags = tags_from_text("why is #renderfarm so hot? the temperature keeps climbing",
                          ["signal:temperature", "proc:explorer"])
    assert "topic:renderfarm" in tags and "signal:temperature" in tags and "proc:explorer" not in tags
    assert tags_from_text("nothing here", []) == ["topic:thread"]


def test_low_of_usual_on_the_harmless_side_isnt_trouble():
    m = MiddleSelf()
    sig = lambda v: Signal("temperature", v, BODY, "t", "C", None, 98.0, span=40.0)  # noqa: E731
    for i in range(20):
        m.feel(T0 + dt.timedelta(minutes=5 * i), [sig(70.0 + (i % 3))])
    reps = [m.feel(T0 + dt.timedelta(hours=3, minutes=5 * i), [sig(40.0)]) for i in range(4)]
    assert all(r.all_well for r in reps)


# ---------------- the machine body ----------------
@pytest.mark.skipif(not sys.platform.startswith("linux"), reason="the Linux backend")
def test_the_linux_body_reads_real_numbers():
    from os_body import raw_linux
    b = OSBody(backend=raw_linux, name="linux")
    b.read()
    import time
    t = time.time()
    while time.time() - t < 0.6:
        pass
    r = b.read()
    names = {s.name for s in r.signals}
    assert {"cpu_pct", "memory_pct", "disk_pct"} <= names
    assert 0 <= r.cpu_pct <= 100 and r.procs and any(p.pid == os.getpid() for p in r.procs)


def test_a_body_that_cant_be_read_is_a_note_not_a_crash():
    def broken():
        raise RuntimeError("no /proc")
    r = OSBody(backend=broken, name="broken").read()
    assert r.signals and r.notes and "read failed" in r.notes[0]  # disk still read


# ---------------- the hands ----------------
class Prio:
    def __init__(self, level="normal", undoable=True):
        self.level, self.calls, self.undoable = level, [], undoable

    def get(self, pid):
        return self.level

    def lower(self, pid):
        self.calls.append(("lower", pid))
        return True

    def restore(self, pid):
        self.calls.append(("restore", pid))
        return self.undoable


def reading(name="renderfarm", share=90.0, cpu=95.0, pid=4242, mine=True):
    p = Proc(pid, name, share, 500.0, mine)
    return Reading([], [p], cpu, None, None, "test", [], {})


def strained_for(h, minutes, **kw):
    seen = None
    for m in range(0, minutes + 1, 2):
        seen = h.look(T0 + dt.timedelta(minutes=m), reading(**kw))
    return seen


@pytest.mark.parametrize("name", ["REAPER.exe", "Ableton Live 12 Suite", "explorer.exe", "Claude",
                                  "obs64", "audiodg", "Cubase14", "FL64"])
def test_the_hands_never_touch_protected_programs(name):
    assert protected(name)
    h = Hands(priority=Prio(), self_pid=-1)
    seen = strained_for(h, 8, name=name)
    assert not seen["needs_hand"] and seen["busy_with"] == name  # work, not a runaway
    assert h.act(T0 + dt.timedelta(minutes=8), seen, gear=2) == [] and h.priority.calls == []
    p = Proc(7, name, 90.0, 10.0, True)
    assert h.why_not(p) == "it's on the protect list"


def test_sean_can_protect_more_programs():
    h = Hands(priority=Prio(), self_pid=-1, protect=("MyGame",))
    seen = strained_for(h, 8, name="mygame.exe")
    assert not seen["needs_hand"]


def test_the_hands_wait_for_the_middle_self_and_for_a_real_runaway():
    h = Hands(priority=Prio(), self_pid=-1)
    early = strained_for(h, 4)
    assert not early["needs_hand"] and h.act(T0, early, gear=2) == []
    seen = strained_for(Hands(priority=Prio(), self_pid=-1), 8)
    assert seen["needs_hand"]
    h2 = Hands(priority=Prio(), self_pid=-1)
    seen = strained_for(h2, 8)
    assert h2.act(T0, seen, gear=1) == []  # dreaming: no hands


def test_the_hands_skip_other_sessions_raised_priorities_and_the_front_program():
    for kw, prio, fg in (({"mine": False}, Prio(), None), ({}, Prio("other"), None),
                         ({}, Prio(), lambda: 4242)):
        h = Hands(priority=prio, self_pid=-1, foreground=fg)
        seen = strained_for(h, 8, **kw)
        h.act(T0 + dt.timedelta(minutes=8), seen, gear=2)
        assert prio.calls == []


def test_watch_mode_only_says_what_it_would_do():
    h = Hands(mode="watch", priority=Prio(), self_pid=-1)
    seen = strained_for(h, 8)
    out = h.act(T0, seen, gear=2)
    assert out[0][0] == "WOULD_ASSIST" and h.priority.calls == []


def test_a_nudge_is_put_back_when_it_calms_or_says_it_stays():
    h = Hands(priority=Prio(), self_pid=-1)
    seen = strained_for(h, 8)
    t = T0 + dt.timedelta(minutes=8)
    assert h.act(t, seen, gear=2)[0][0] == "ASSIST" and h.holding
    calm = reading(share=3.0, cpu=20.0)
    assert h.let_go(t + dt.timedelta(minutes=10), lambda pid: True, reading=calm) == []  # too soon
    out = h.let_go(t + dt.timedelta(minutes=31), lambda pid: True, reading=calm)
    assert out[0][0] == "LET_GO" and "back to normal" in out[0][1] and not h.holding
    # and it isn't grabbed again straight away
    seen = strained_for(h, 8)
    h._now = t + dt.timedelta(minutes=40)
    assert h.why_not(seen["hog"]) == "it was let go less than an hour ago"
    # Mac/Linux: can't raise it back, and says so
    h2 = Hands(priority=Prio(undoable=False), self_pid=-1)
    h2.act(t, strained_for(h2, 8), gear=2)
    out = h2.let_go(t + dt.timedelta(minutes=31), lambda pid: True, reading=calm)
    assert "until it restarts" in out[0][1]


# ---------------- the standby service ----------------
def quiet(tmp_path, **cfg):
    c = dict(sbm.DEFAULT_CONFIG)
    c.update(cfg)
    m = sbm.FakeMachine(runaway_at_h=1000)
    body = OSBody(backend=m, name="fake", ncpu=m.ncpu)
    sb = sbm.Standby(tmp_path, cfg=c, body=body, hands=Hands(priority=sbm.FakePriority(m), self_pid=-1),
                     alive=lambda pid: True, console=None, dry_doorbell=True)
    return sb, m


def run(sb, m, start, minutes, step=5):
    now = start
    for _ in range(0, minutes, step):
        sb.tick(now)
        m.advance(step * 60)
        now += dt.timedelta(minutes=step)
    return now


def test_the_machine_story_rings_once_assists_and_settles_back_to_dreaming(tmp_path):
    out = sbm.simulate(tmp_path, hours=24)
    log = out["log"]
    rings = [e for e in log if e["event"] == "WAKE_REQUEST"]
    assert len(rings) == 1 and "renderfarm" in rings[0]["message"]
    assert any(e["event"] == "ASSIST" and "renderfarm" in e["message"] for e in log)
    assert any(e["event"] == "LET_GO" for e in log)
    assert any(e["event"] == "WOKE" for e in log)
    assert "3D on proc:renderfarm" in out["briefing"] and "ack --settle" in out["briefing"]
    assert "reaper" not in " ".join(e["message"] for e in log if e["event"] == "ASSIST")
    assert out["gear"] == 1


def test_the_first_look_is_just_the_room_then_new_programs_pull(tmp_path):
    sb, m = quiet(tmp_path)
    now = run(sb, m, T0, 15)
    assert sb.pool.counts()["plus"] == 0
    m.runaway_at = m.t  # a new program starts now
    run(sb, m, now, 10)
    plus = [lp for lp in sb.pool.live() if lp.sign > 0]
    assert any("renderfarm" in lp.what for lp in plus)


def test_a_note_in_the_inbox_opens_a_plus_loop(tmp_path):
    sb, m = quiet(tmp_path)
    assert sbm.main(["--data", str(tmp_path), "note", "is", "the", "#drumkit", "idea", "ready?"]) == 0
    run(sb, m, T0, 5)
    plus = [lp for lp in sb.pool.live() if lp.sign > 0]
    assert len(plus) == 1 and "topic:drumkit" in plus[0].tags and plus[0].source == MEMORY


def test_a_watched_folder_pulls_and_tags_the_disk(tmp_path):
    folder = tmp_path / "sketches"
    folder.mkdir()
    (folder / "old riff.wav").write_bytes(b"x")
    sb, m = quiet(tmp_path / "data", watch=[{"path": str(folder), "tag": "sketches"}])
    now = run(sb, m, T0, 10)
    assert sb.pool.counts()["plus"] == 0  # what was there already isn't new
    f = folder / "new riff.wav"
    f.write_bytes(b"y")
    os.utime(f, (f.stat().st_mtime + 60, f.stat().st_mtime + 60))
    sb.folder_new.clear()
    now = run(sb, m, now, 5)
    lp = [x for x in sb.pool.live() if x.sign > 0][0]
    assert "folder:sketches" in lp.tags and "new riff" in lp.what
    # the test's own clock, not the wall clock: with no time given this passed only
    # within a day of T0 and failed from 12 Dec 2026 on
    assert sb._extra_tags(now)["disk_pct"] == ["folder:sketches"]


def test_an_unanswered_wake_request_opens_a_pulse_loop(tmp_path):
    sb, m = quiet(tmp_path)
    run(sb, m, T0, 5)
    sb.top.pending = {"since": T0.isoformat(), "deliver_after": T0.isoformat(), "reasons": [],
                      "top": "crossing", "urgent": False}
    sb.belled = T0.isoformat()
    run(sb, m, T0 + dt.timedelta(hours=25), 5)
    assert any("signal:pulse" in lp.tags and lp.sign < 0 for lp in sb.pool.live())


def test_acks_are_only_appended_and_the_service_applies_them(tmp_path):
    sb, m = quiet(tmp_path)
    run(sb, m, T0, 5)
    before = (tmp_path / "state.json").read_text()
    assert sbm.main(["--data", str(tmp_path), "ack", "--settle", "nope", "--how", "x"]) == 0
    assert (tmp_path / "state.json").read_text() == before
    run(sb, m, T0 + dt.timedelta(minutes=5), 5)
    assert any(e["event"] == "WOKE" and "not open: nope" in e["message"] for e in sb.log.read_all())


def test_dreams_can_wake_only_when_sean_turns_it_on(tmp_path):
    for on in (False, True):
        sb, m = quiet(tmp_path / str(on), dreams_can_wake=on)
        run(sb, m, T0, 5)
        lp = sb.pool.open(T0, 1, "dreamt a link", ["dream:drums"], GUESS, key="dream:x")
        lp.weight = 1.0
        run(sb, m, T0 + dt.timedelta(minutes=5), 5)
        assert (sb.top.pending is not None) == on


def test_status_and_talk_read_plainly(tmp_path):
    sb, m = quiet(tmp_path)
    run(sb, m, T0, 10)
    s = sb.status(T0 + dt.timedelta(minutes=10))
    assert "Gear 1: dreaming" in s and "Hands: nudge" in s and str(tmp_path) in s
    text = sb.talk_text(T0 + dt.timedelta(minutes=10))
    assert "Sean called the top self up" in text and "ack --settle" in text and len(text) < 12000


@pytest.mark.parametrize("plat,needle", [("win32", "Startup"), ("darwin", "LaunchAgents"),
                                         ("linux", "autostart")])
def test_install_needs_no_admin_and_runs_the_service(tmp_path, plat, needle):
    plan = sbm.install_plan(tmp_path / "data", home=tmp_path, platform=plat, python="/py")
    (path, content), = plan
    assert needle in str(path) and str(tmp_path) in str(path)
    assert "standby.py" in content and "run" in content


def test_the_totem_also_seals_the_loop_log():
    import totem
    assert "loops.jsonl" in totem.SEALED


def test_old_ack_lines_and_states_still_load(tmp_path):
    (tmp_path / "state.json").write_text(json.dumps({"version": "0.1.2", "last_tick": None}))
    sb, m = quiet(tmp_path)
    run(sb, m, T0, 5)
    assert sb.gears.gear == 1


def test_knowledge_label_for_rules():
    p = LoopPool()
    lp = p.open(T0, -1, "runaway", ["proc:x"], KNOWLEDGE, key="r")
    assert lp.source == KNOWLEDGE


@pytest.mark.skipif(sys.platform.startswith("win"), reason="POSIX priorities")
def test_the_real_priority_hand_lowers_a_program_on_this_system():
    import subprocess
    from hands import Priority
    child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"])
    try:
        pr = Priority()
        assert pr.get(child.pid) == "normal"
        assert pr.lower(child.pid) and pr.get(child.pid) == "below"
        assert os.getpriority(os.PRIO_PROCESS, child.pid) == 10
    finally:
        child.kill()


# ---------------- each AI makes its own totem (Sean, Dec 11: no secret from him) ----------------
def test_the_standby_makes_its_own_totem_on_the_first_tick_and_keeps_the_secret_half(tmp_path):
    import totem
    sb, m = quiet(tmp_path)
    assert not (tmp_path / totem.KEY_FILE).exists()
    run(sb, m, T0, 15)
    key = (tmp_path / totem.KEY_FILE).read_text().strip()
    pub = (tmp_path / totem.PUBKEY).read_text().split()
    assert len(bytes.fromhex(key)) == 32 and len(pub) == 1
    assert totem.public_key(bytes.fromhex(key)).hex() == pub[0]
    if os.name == "posix":
        assert (tmp_path / totem.KEY_FILE).stat().st_mode & 0o077 == 0  # only this account
    r = totem.check(tmp_path)
    assert r["state"] == "holds" and r["seals"] == 3 and r["by"] == "the standby on this computer"
    assert set(totem._read_seals(tmp_path)[-1]["files"]) == set(sbm.TOTEM_SEALED)
    # the secret half is never in a note, a log, the status or the briefing
    for name in (*sbm.TOTEM_SEALED, totem.SEALS, totem.PUBKEY):
        if (tmp_path / name).exists():
            assert key not in (tmp_path / name).read_text()
    s = sb.status(T0 + dt.timedelta(minutes=15))
    assert "Totem: holds. The standby on this computer sealed these notes" in s and key not in s
    assert "Totem: holds" in sb.talk_text(T0 + dt.timedelta(minutes=15)).split("\n\n")[1]
    # a second standby somewhere else makes a different key of its own
    sb2, m2 = quiet(tmp_path / "other")
    run(sb2, m2, T0, 5)
    assert (tmp_path / "other" / totem.PUBKEY).read_text() != (tmp_path / totem.PUBKEY).read_text()


def test_a_note_changed_between_ticks_is_seen_as_not_mine(tmp_path):
    import totem
    sb, m = quiet(tmp_path)
    now = run(sb, m, T0, 10)
    st = json.loads((tmp_path / "state.json").read_text())
    st["last_mood"] = "unwell"
    (tmp_path / "state.json").write_text(json.dumps(st))
    assert totem.check(tmp_path)["state"] == "broken"
    run(sb, m, now, 5)
    log = [json.loads(x) for x in (tmp_path / "standby_log.jsonl").read_text().splitlines()]
    seen = [e for e in log if e["event"] == "TAMPER_SEEN"]
    assert len(seen) == 1 and "state.json changed since I sealed it" in seen[0]["message"]
    assert any(lp.key == "totem:broken" and lp.sign < 0 for lp in sb.pool.live())
    # it seals again (the chain goes on, the break stays on record) and says so plainly
    s = sb.status(now)
    assert "Totem: holds" in s and "last saw someone else's change" in s


def test_a_rolled_back_seal_is_seen_while_it_runs(tmp_path):
    import totem
    sb, m = quiet(tmp_path)
    now = run(sb, m, T0, 10)
    seals = (tmp_path / totem.SEALS).read_text().splitlines()
    (tmp_path / totem.SEALS).write_text("\n".join(seals[:-1]) + "\n")  # drop my newest seal
    run(sb, m, now, 5)
    assert sb.tamper_seen and "seals.jsonl changed since I last sealed" in sb.tamper_seen["why"][0]


def test_a_seal_made_with_another_key_is_caught(tmp_path):
    import totem
    sb, m = quiet(tmp_path)
    now = run(sb, m, T0, 10)
    forger = bytes(range(32))
    pub = (tmp_path / totem.PUBKEY).read_text()
    (tmp_path / totem.PUBKEY).write_text(totem.public_key(forger).hex() + "\n")
    totem.seal(tmp_path, secret=forger, sealed=sbm.TOTEM_SEALED, by="the standby on this computer")
    (tmp_path / totem.PUBKEY).write_text(pub)  # ...and can't make the real key's file agree
    sb.my_last_seal = None  # as after a restart: only the key can tell
    run(sb, m, now, 5)
    assert sb.tamper_seen and any("not made with my totem key" in w for w in sb.tamper_seen["why"])
    r = totem.check(tmp_path)
    assert r["state"] == "broken" and any("not made with the totem key" in w for w in r["why"])


def test_a_lost_secret_half_isnt_quietly_replaced(tmp_path):
    import totem
    sb, m = quiet(tmp_path)
    now = run(sb, m, T0, 10)
    (tmp_path / totem.KEY_FILE).unlink()
    run(sb, m, now, 5)
    assert not (tmp_path / totem.KEY_FILE).exists()
    assert sb.totem_error and "needs a person" in sb.totem_error
    assert "can't seal now" in sb.status(now)


def test_an_old_seal_edited_breaks_the_newest_signature_even_when_only_it_is_checked(tmp_path):
    import totem
    sb, m = quiet(tmp_path)
    run(sb, m, T0, 30)
    seals = [json.loads(x) for x in (tmp_path / totem.SEALS).read_text().splitlines()]
    assert totem.check(tmp_path, verify_last=1)["state"] == "holds"
    # a forger edits seal 2 and fixes every "prev" after it so the links agree
    seals[1]["files"]["state.json"] = "0" * 64
    for i in range(2, len(seals)):
        seals[i]["prev"] = totem._seal_hash(seals[i - 1])
    (tmp_path / totem.SEALS).write_text("".join(json.dumps(s) + "\n" for s in seals))
    r = totem.check(tmp_path, verify_last=1)
    assert r["state"] == "broken" and any("was not made with the totem key" in w for w in r["why"])


def test_the_totem_can_be_turned_off_on_a_computer(tmp_path):
    import totem
    sb, m = quiet(tmp_path, totem=False)
    run(sb, m, T0, 10)
    assert not (tmp_path / totem.KEY_FILE).exists() and not (tmp_path / totem.SEALS).exists()
    assert "Totem: off" in sb.status(T0)


def test_the_totem_command_shows_the_public_half_only(tmp_path, capsys):
    import totem
    sb, m = quiet(tmp_path)
    run(sb, m, T0, 5)
    assert sbm.main(["--data", str(tmp_path), "totem"]) == 0
    out = capsys.readouterr().out
    assert (tmp_path / totem.PUBKEY).read_text().strip() in out
    assert (tmp_path / totem.KEY_FILE).read_text().strip() not in out


def test_an_edit_covered_by_rewriting_my_newest_seal_is_caught_by_its_signature(tmp_path):
    import hashlib
    import totem
    sb, m = quiet(tmp_path)
    now = run(sb, m, T0, 10)
    f = tmp_path / "state.json"
    f.write_text(f.read_text().replace('"calm"', '"unwell"', 1))
    seals = (tmp_path / totem.SEALS).read_text().splitlines()
    last = json.loads(seals[-1])
    last["files"]["state.json"] = hashlib.sha256(f.read_bytes()).hexdigest()  # same key id, old sig
    (tmp_path / totem.SEALS).write_text("\n".join(seals[:-1] + [json.dumps(last)]) + "\n")
    sb.my_last_seal = None  # as after a restart: only the signature can tell
    run(sb, m, now, 5)
    assert sb.tamper_seen and sb.tamper_seen["why"] == [
        f"the newest seal ({last['at']}) was not made with my totem key"]
