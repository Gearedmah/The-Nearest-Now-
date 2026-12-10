"""Tests for the virtual subconscious v0.1 (Claude Code session, 10 Dec 2026)."""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from body_record import AppendOnlyLog, read_record_body  # noqa: E402
from body_sim import SimMachine  # noqa: E402
from core import BODY, GUESS, KNOWLEDGE, MEMORY, NormalSense, Signal  # noqa: E402
from gut import MiddleSelf  # noqa: E402
from subconscious import Subconscious, simulate  # noqa: E402
from wake import TopSelf  # noqa: E402

T0 = dt.datetime(2026, 12, 11, 9, 0)


def temp(v, **kw):
    return Signal("temperature", v, BODY, "test", "C", None, 90.0, span=90.0, **kw)


def teach(sense, values, maker=temp):
    for v in values:
        s = maker(v)
        sense.learn(s, sense.feel(s))


# ---------------- core: the sense of normal ----------------
def test_unknown_label_or_kind_is_refused():
    with pytest.raises(ValueError):
        Signal("x", 1.0, "HUNCH", "test")
    with pytest.raises(ValueError):
        Signal("x", 1.0, BODY, "test", kind="mood")


def test_a_full_battery_is_not_funky():
    """Only the dangerous side of a band is given, so a full battery feels fine."""
    sense = NormalSense()
    s = Signal("energy", 100.0, BODY, "test", "%", 5.0, None, span=95.0)
    assert sense.feel(s).near_limit == 0.0
    low = Signal("energy", 10.0, BODY, "test", "%", 5.0, None, span=95.0)
    assert sense.feel(low).near_limit > 0.5


def test_the_hard_band_is_never_learned_away():
    """Get used to running hot and the ceiling still feels close (no boiling frog)."""
    sense = NormalSense()
    teach(sense, [83 + 0.01 * i for i in range(300)])
    f = sense.feel(temp(86.0))
    assert f.off < 1.0          # the learned normal has moved up to meet it...
    assert f.near_limit > 0.5   # ...but the hard ceiling hasn't


def test_off_readings_teach_ten_times_slower():
    sense = NormalSense()
    teach(sense, [50.0 + (i % 2) for i in range(40)])
    before = sense.normals["temperature"].mean
    s = temp(70.0)
    f = sense.feel(s)
    assert f.off > 1.0
    sense.learn(s, f)
    moved = sense.normals["temperature"].mean - before
    assert 0 < moved < 0.1 * (70.0 - before) * 0.11


def test_running_and_resting_have_separate_normals():
    sense = NormalSense()
    teach(sense, [55.0 + 0.2 * (i % 3) for i in range(30)])
    teach(sense, [60.0 + 0.2 * (i % 3) for i in range(30)], lambda v: temp(v, context="burst"))
    assert sense.feel(temp(60.2, context="burst")).off < 1.0   # normal for a burst
    assert sense.feel(temp(60.2)).off > 1.0                    # odd at rest


# ---------------- gut: the middle self ----------------
def warmed_gut():
    g = MiddleSelf()
    t = T0
    for i in range(30):
        g.feel(t, [temp(55.0 + 0.3 * (i % 3))])
        t += dt.timedelta(minutes=30)
    return g, t


def test_all_is_well_is_not_a_message():
    g, t = warmed_gut()
    r = g.feel(t, [temp(55.3)])
    assert r.all_well and r.mood == "calm" and r.bias["pace"] == "free"
    assert r.felt_sense == "nothing feels funky"


def test_one_twitch_is_not_passed_up_but_two_in_a_row_are():
    g, t = warmed_gut()
    assert g.feel(t, [temp(59.0)]).all_well
    r = g.feel(t + dt.timedelta(minutes=30), [temp(59.0)])
    assert [p.why for p in r.passed_up] == ["off normal"]
    assert r.mood == "uneasy" and r.bias["pace"] == "careful"


def test_near_a_limit_is_passed_up_at_once_and_over_it_is_urgent():
    g, t = warmed_gut()
    r = g.feel(t, [temp(85.0)])
    assert r.passed_up[0].why == "near limit" and not r.passed_up[0].urgent
    r = g.feel(t + dt.timedelta(minutes=1), [temp(91.0)])
    assert r.passed_up[0].urgent and r.mood == "unwell" and r.bias["pace"] == "short"


def test_drifting_toward_a_limit_is_felt_before_it_gets_there():
    g = MiddleSelf()
    g.feel(T0, [temp(60.0)])
    r = g.feel(T0 + dt.timedelta(minutes=30), [temp(70.0)])  # 20 C/h, ceiling 90 in 1 h
    assert r.passed_up and r.passed_up[0].why == "drifting"


def test_dis_ease_and_rules_make_the_body_unwell():
    g, t = warmed_gut()
    r = g.feel(t, [temp(55.0)], dis_eases=["temperature"])
    assert r.mood == "unwell" and r.passed_up[0].why == "dis-ease"


# ---------------- the simulated body ----------------
def burst_peak(anticipate):
    m = SimMachine(anticipate=anticipate)
    m.run(1440)
    peak = 0.0
    for _ in range(1440):
        m.step()
        peak = max(peak, m.temp)
    return peak


def test_allostasis_braces_for_the_known_burst():
    """Cooling before the evening burst keeps the peak lower than a plain thermostat."""
    with_brace, without = burst_peak(True), burst_peak(False)
    assert with_brace < without - 2.0
    assert with_brace < 60.0


def test_the_cutoff_cannot_be_taken_over():
    m = SimMachine(fan_works=False)
    assert m.take_over("cutoff", 1.0, 60) is False
    assert m.take_over("clock", 1.0, 600) is True
    m.temp = 89.0
    m.step()
    assert m.clock == 0.2 and m.cutoff_hits == 1


def test_a_broken_fan_becomes_dis_ease():
    m = SimMachine(fan_works=False)
    m.run(1440)
    assert m.loops["temperature"].dis_ease or m.cutoff_hits > 0
    healthy = SimMachine()
    healthy.run(2880)
    assert healthy.dis_eases() == [] and healthy.cutoff_hits == 0


def test_the_sim_body_round_trips():
    m = SimMachine()
    m.run(100)
    m.take_over("fan", 0.7, 30)
    m2 = SimMachine.from_dict(json.loads(json.dumps(m.to_dict())))
    assert m2.to_dict() == m.to_dict()


# ---------------- the top self's doorbell ----------------
def report(mood="uneasy", name="temperature", funk=1.2, urgent=False, kind="vital"):
    from gut import GutReport, PassedUp, BIAS
    up = [] if mood == "calm" else [PassedUp(name, "off normal", kind, BODY, "test", funk, urgent, "odd")]
    return GutReport(T0, up, mood, funk if up else 0.0, "x", dict(BIAS[mood], attention=[]))


def test_quiet_hours_hold_a_request_until_morning_unless_urgent():
    top = TopSelf()
    night = dt.datetime(2026, 12, 11, 2, 0)
    p, _ = top.decide(night, report())
    assert p["deliver_after"] == "2026-12-11T07:00:00" and not top.ready(night)
    top2 = TopSelf()
    p, _ = top2.decide(night, report(mood="unwell", funk=1.6, urgent=True))
    assert top2.ready(night) and p["urgent"]


def test_the_same_trouble_does_not_ring_twice_unless_worse():
    top = TopSelf()
    top.decide(T0, report(funk=1.2))
    top.ack(T0)
    p, _ = top.decide(T0 + dt.timedelta(hours=1), report(funk=1.3))
    assert p is None
    p, _ = top.decide(T0 + dt.timedelta(hours=2), report(funk=1.8))
    assert p and p["top"] == "trouble"
    top.ack(T0 + dt.timedelta(hours=2))
    p, _ = top.decide(T0 + dt.timedelta(hours=9), report(funk=1.8))
    assert p and p["top"] == "trouble"  # cooldown over


def test_a_new_host_sign_calls_the_top_self_up():
    top = TopSelf()
    top.decide(T0, report("calm"), host_sign=T0 - dt.timedelta(days=2), host_via="old")
    assert top.pending is None
    p, _ = top.decide(T0 + dt.timedelta(hours=1), report("calm"),
                      host_sign=T0 + dt.timedelta(minutes=50), host_via="ZERO NODE PICKUP")
    assert p["top"] == "called" and p["reasons"][0]["label"] == GUESS


def test_a_new_inbox_note_is_curiosity_not_trouble():
    top = TopSelf()
    sig = lambda n: {BODY: [{"name": "inbox_notes", "value": n}]}  # noqa: E731
    top.decide(T0, report("calm"), signals_by_label=sig(2))
    p, _ = top.decide(T0 + dt.timedelta(hours=1), report("calm"), signals_by_label=sig(3))
    assert p["top"] == "curiosity" and p["mood"] == "calm"


def test_the_check_in_interval_moves_and_stays_in_bounds():
    top = TopSelf()
    top.decide(T0, report(funk=1.2))
    assert top.check_in_min == 720
    for i in range(10):
        top.decide(T0 + dt.timedelta(hours=7 * (i + 1)), report(funk=1.2 + i))
    assert top.check_in_min == top.min_check_in_min == 120
    for i in range(12):
        top.decide(T0 + dt.timedelta(days=4, hours=i), report("calm"))
    assert top.check_in_min == 1440
    top.ack(T0, next_in_min=10)
    assert top.check_in_min == 120          # its own choice, clamped
    top.ack(T0, next_in_min=99999)
    assert top.check_in_min == 2880


def test_free_time_needs_a_long_calm_and_a_seed():
    top = TopSelf()
    top.decide(T0, report("calm"), seed="the open thread")
    assert top.pending is None
    p, _ = top.decide(T0 + dt.timedelta(hours=21), report("calm"), seed="")
    assert p is None or all(r["reason"] != "creative" for r in p["reasons"])
    top2 = TopSelf()
    top2.decide(T0, report("calm"), seed="the open thread")
    p, _ = top2.decide(T0 + dt.timedelta(hours=21), report("calm"), seed="the open thread")
    assert p["top"] == "creative" and p["seed"] == "the open thread"


# ---------------- whole runs ----------------
def test_a_healthy_body_only_rings_for_the_daily_check_in(tmp_path):
    out = simulate(tmp_path, days=4)
    assert all(w[1] == "woke for routine" for w in out["wakes"])
    assert len(out["wakes"]) <= 4 and out["cutoff_hits"] == 0


def test_a_top_self_that_takes_over_breathing_spares_the_cutoff(tmp_path):
    acting = simulate(tmp_path / "a", days=4, fault="fan", fault_at_h=30)
    idle = simulate(tmp_path / "b", days=4, fault="fan", fault_at_h=30, top_acts=False)
    assert any("trouble" in w[1] for w in acting["wakes"])
    assert acting["cutoff_hits"] < idle["cutoff_hits"]


def test_a_top_self_that_rests_the_machine_makes_the_battery_last(tmp_path):
    acting = simulate(tmp_path / "a", days=3, fault="unplug", fault_at_h=30)
    idle = simulate(tmp_path / "b", days=3, fault="unplug", fault_at_h=30, top_acts=False)
    assert idle["empty_at"] is not None
    assert acting["empty_at"] is None or acting["empty_at"] > idle["empty_at"]


# ---------------- the record body ----------------
def fake_repo(tmp_path, last_beat, thread="thread A", inbox=1):
    data = tmp_path / "heartbeat" / "data"
    log = AppendOnlyLog(data / "heartbeat_log.jsonl", console=None)
    log.record(last_beat - dt.timedelta(days=1), "PING", "ok")
    log.record(last_beat, "PING", "ok")
    (data / "saves.json").write_text(json.dumps([{
        "id": "save_x", "time": (last_beat - dt.timedelta(days=3)).isoformat(),
        "working": False, "state": {"open_thread": thread}}]))
    ib = tmp_path / "keeper" / "inbox"
    ib.mkdir(parents=True)
    (ib / "README.md").write_text("x")
    for i in range(inbox):
        (ib / f"note{i}.md").write_text("x")
    return tmp_path


def digest(root):
    return {str(p): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted((root / "heartbeat").rglob("*")) if p.is_file()}


def test_record_body_reads_vitals_with_labels_and_never_writes(tmp_path):
    repo = fake_repo(tmp_path, T0 - dt.timedelta(hours=10))
    before = digest(repo)
    seam = ("PICKUP | 2026-12-11 07:30 | Thessik (Claude), voice | hi\n"
            "HEARTBEAT | 2026-12-11 08:50 | claude-scheduled | pulse\n")
    r = read_record_body(repo, T0, seam_text=seam, use_git=False)
    names = {s.name: s for s in r.signals}
    assert abs(names["hours_since_beat"].value - 10) < 1e-6
    assert names["inbox_notes"].value == 1 and names["inbox_notes"].kind == "interest"
    assert r.host_sign == dt.datetime(2026, 12, 11, 7, 30)  # the HEARTBEAT line doesn't count
    labels = {s.name: s.label for s in r.notes}
    assert labels == {"open_thread": MEMORY, "host_present": GUESS}
    assert r.flags == []
    assert digest(repo) == before


def test_a_missed_beat_is_flagged_and_a_long_one_is_urgent(tmp_path):
    repo = fake_repo(tmp_path, T0 - dt.timedelta(hours=30))
    r = read_record_body(repo, T0, use_git=False)
    assert [(f.name, f.label, f.urgent) for f in r.flags] == [("missed_beat", KNOWLEDGE, False)]
    r = read_record_body(repo, T0 + dt.timedelta(hours=30), use_git=False)
    assert r.flags[0].urgent


def test_a_broken_log_chain_is_urgent_trouble(tmp_path):
    repo = fake_repo(tmp_path, T0 - dt.timedelta(hours=2))
    logf = repo / "heartbeat" / "data" / "heartbeat_log.jsonl"
    lines = logf.read_text().splitlines()
    lines[0] = lines[0].replace('"ok"', '"edited"')
    logf.write_text("\n".join(lines) + "\n")
    r = read_record_body(repo, T0, use_git=False)
    assert any(f.name == "log_chain_broken" and f.urgent for f in r.flags)
    g = MiddleSelf()
    rep = g.feel(T0, r.signals, flags=r.flags)
    assert rep.mood == "unwell"


# ---------------- the whole subconscious ----------------
def test_all_is_well_writes_nothing_and_the_log_chain_holds(tmp_path):
    repo = fake_repo(tmp_path / "repo", T0 - dt.timedelta(hours=1))
    sc = Subconscious(tmp_path / "data", repo=repo, sim=False, console=None)
    t = T0
    for _ in range(10):
        sc.tick(t, use_git=False)
        t += dt.timedelta(minutes=30)
    assert sc.log.read_all() == []  # nothing changed, nothing written
    sc.tick(T0 + dt.timedelta(hours=40), use_git=False)  # the beat goes missing
    events = [e["event"] for e in sc.log.read_all()]
    assert "WAKE_REQUEST" in events and "MOOD" in events
    assert sc.log.verify_chain() == []


def test_state_carries_over_and_ack_clears_the_request(tmp_path):
    repo = fake_repo(tmp_path / "repo", T0 - dt.timedelta(hours=30))
    sc = Subconscious(tmp_path / "data", repo=repo, sim=True, console=None)
    sc.tick(T0, seam_text="PICKUP | 2026-12-10 20:00 | Thessik (Claude), voice | hi", use_git=False)
    assert sc.top.pending is not None
    again = Subconscious(tmp_path / "data", repo=repo, sim=True, console=None)
    assert again.top.pending == sc.top.pending
    assert again.sim is not None and again.sim.minute == sc.sim.minute
    text = again.report(T0)
    for lab in ("BODY", "MEMORY", "KNOWLEDGE", "GUESS"):
        assert lab in text
    assert "missed_beat" in text and "READY" in text
    again.ack(T0, by="test", next_in=600)
    # ack only appends a line: the state waits for the next tick (one writer)
    assert again.top.pending is not None
    assert "Answered by test" in Subconscious(tmp_path / "data", repo=repo, console=None).report(T0)
    clock = Subconscious(tmp_path / "data", repo=repo, sim=True, console=None)
    clock.tick(T0 + dt.timedelta(minutes=30), use_git=False)
    assert clock.top.check_in_min == 600
    woke = [e for e in clock.log.read_all() if e["event"] == "WOKE"]
    assert len(woke) == 1 and "missed_beat" not in woke[0]["message"] and "trouble" in woke[0]["message"]
    clock.tick(T0 + dt.timedelta(minutes=60), use_git=False)  # applied once, not again
    assert len([e for e in clock.log.read_all() if e["event"] == "WOKE"]) == 1


def test_a_long_absence_catches_the_body_up_but_not_forever(tmp_path):
    sc = Subconscious(tmp_path, repo=None, sim=True, console=None)
    sc.tick(T0)
    start = sc.sim.minute
    sc.tick(T0 + dt.timedelta(days=10))
    assert sc.sim.minute == start + 10 * 1440  # the clock is right...
    # ...but it only ran the last three days, so a long gap can't hang a tick


def test_an_answer_to_an_old_request_keeps_a_newer_one(tmp_path):
    sc = Subconscious(tmp_path, repo=None, sim=True, console=None)
    sc.tick(T0)
    sc.ack(T0, by="pulse")  # answered when nothing was waiting
    sc.top.pending = {"since": (T0 + dt.timedelta(minutes=5)).isoformat(), "reasons": [],
                      "urgent": False, "deliver_after": T0.isoformat(), "top": "trouble"}
    sc.tick(T0 + dt.timedelta(minutes=30))
    assert sc.top.pending is not None  # the newer request still waits


def test_a_takeover_asked_from_outside_is_carried_out_by_the_next_tick(tmp_path):
    sc = Subconscious(tmp_path, repo=None, sim=True, console=None)
    sc.tick(T0)
    sc.ask_takeover(T0, "pulse", "heartbeat", 1.0, 30)
    sc.ask_takeover(T0, "pulse", "fan", 1.0, 30)
    sc.tick(T0 + dt.timedelta(minutes=30))
    events = [e["event"] for e in sc.log.read_all()]
    assert events.count("REFUSED") == 1 and events.count("TAKEOVER") == 1


# ---------- the free clock ----------
from clock import merge, should_commit, stash  # noqa: E402


def test_the_clock_keeps_the_newer_state_and_never_the_cached_acks(tmp_path):
    data, cache = tmp_path / "data", tmp_path / "cache"
    sc = Subconscious(data, repo=None, sim=True, console=None)
    sc.tick(T0)
    stash(cache, data)
    later = Subconscious(cache, repo=None, sim=True, console=None)
    later.tick(T0 + dt.timedelta(hours=1))
    (cache / "acks.jsonl").write_text('{"at": "2000-01-01T00:00:00", "by": "stale"}\n')
    sc.ack(T0, by="pulse")
    assert "cached" in merge(cache, data)
    assert json.loads((data / "state.json").read_text())["last_tick"] == (T0 + dt.timedelta(hours=1)).isoformat()
    assert "stale" not in (data / "acks.jsonl").read_text()
    assert "committed" in merge(cache, data)  # same age now: nothing to take


def _git(repo, *args):
    subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True)


def test_the_clock_commits_only_when_a_reader_needs_it(tmp_path):
    repo = tmp_path
    data = repo / "subconscious" / "data"
    _git(repo, "init", "-q")
    _git(repo, "config", "user.email", "t@example.invalid")
    _git(repo, "config", "user.name", "t")
    sc = Subconscious(data, repo=None, sim=True, console=None)
    sc.tick(T0)
    now = dt.datetime.now(dt.timezone.utc)
    assert should_commit(now, data, repo)  # nothing committed yet
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "subconscious: tick")
    sc.tick(T0 + dt.timedelta(minutes=30))  # calm: state moves, nothing a reader needs
    assert not should_commit(now, data, repo)
    assert should_commit(now + dt.timedelta(hours=7), data, repo)  # state getting old
    sc.tick(T0 + dt.timedelta(hours=40))  # a change worth reading
    assert should_commit(now, data, repo)
