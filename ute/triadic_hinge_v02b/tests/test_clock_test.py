"""Checks of the v0.2B instruments on short runs (300 kicks, 16 starts).
The full runs are in results/; these tests only check the machinery."""
import re
from pathlib import Path

import numpy as np
import pytest

import clock_test as CT
import descent as D
import models as M
import novelty as NV
from rotations import E_AB, random_states

SRC = Path(__file__).resolve().parents[1] / "src"


@pytest.fixture
def small(monkeypatch):
    monkeypatch.setitem(CT.CFG, "ticks", 300)
    monkeypatch.setitem(CT.CFG, "window_stretch", 100)
    monkeypatch.setitem(CT.CFG, "window_record", 100)
    return random_states(16, CT.CFG["seed_states"])


@pytest.fixture
def c0(small):
    return {ax: CT.run_one("constant", {}, "C3", ax, small)[1] for ax in CT.AXES}


def test_c1_turns_are_v02s_free_carrier():
    T = D.durations("power", 50, p=1.0)
    th, _ = D.tick_angles(T, CT.CFG["theta0"], 6.0, "free", "fixed")
    assert np.array_equal(CT.turns("C1", T, CT.CFG["theta0"]), th)


def test_constant_clock_same_in_every_arm():
    T = np.ones(20)
    a = [CT.turns(arm, T, CT.CFG["theta0"]) for arm in CT.ARMS]
    assert np.array_equal(a[0], a[1]) and np.array_equal(a[1], a[2])


def test_c1_tangent_run_bit_identical_to_v02(small):
    T = D.durations("geometric", 300, q=0.99)
    k = M.Kicked(CT.CFG["theta0"], 6.0, axis=E_AB)
    ours = CT.tangent_run(k, small, CT.turns("C1", T, CT.CFG["theta0"]), 6.0, CT.CFG["seed_tangent"])
    theirs = D.stretch_under_clock(k, small, T, CT.CFG["theta0"], 6.0, "free", "fixed", seed=CT.CFG["seed_tangent"])
    assert np.array_equal(ours, theirs)


def test_c3_states_identical_to_c0(small, c0):
    for law, p in (("geometric", {"q": 0.9}), ("power", {"p": 1.0})):
        rec, _ = CT.run_one(law, p, "C3", "ab", small, c0["ab"])
        assert rec["states_identical_to_C0"] and rec["readings_identical_to_C0"]
        assert rec["internal_auc_vs_C0"] == 0.5


def test_c1_states_differ_from_c0(small, c0):
    rec, _ = CT.run_one("geometric", {"q": 0.9}, "C1", "ab", small, c0["ab"])
    assert not rec["states_identical_to_C0"]


def test_reference_observer_sees_c3_descent(small, c0):
    rec, _ = CT.run_one("power", {"p": 1.0}, "C3", "h", small, c0["h"])
    assert rec["reference_auc_vs_C0"] == 1.0 and rec["reference_tells"]
    assert not rec["internal_tells"]


def test_drift_is_rounding(small):
    rec, _ = CT.run_one("power", {"p": 0.5}, "C2", "ab", small)
    assert rec["drift_max"] < CT.CFG["thresholds"]["drift"]


def test_streams_independent(small):
    """Tangent vectors come from a different stream than the states (L-v2-005)."""
    a = np.random.default_rng(CT.CFG["seed_states"]).normal(size=3)
    b = NV._stream(CT.CFG["seed_tangent"]).normal(size=3)
    assert not np.allclose(a, b)
    k = M.Kicked(CT.CFG["theta0"], 6.0, axis=E_AB)
    T = np.ones(10)
    CT.tangent_run(k, small, CT.turns("C1", T, CT.CFG["theta0"]), 6.0, CT.CFG["seed_tangent"])


def test_twin_agrees_with_tangent_on_constant_clock(small):
    rec, _ = CT.run_one("constant", {}, "C1", "ab", small)
    assert rec["twin_agree_count"] >= 14


def test_auc():
    assert CT.auc([1, 2, 3], [1, 2, 3]) == 0.5
    assert CT.auc([4, 5], [1, 2]) == 1.0
    assert CT.auc([1, 2], [4, 5]) == 0.0


def test_no_forbidden_constants():
    pats = [r"6\.67\d*\s*[eE]\s*-?\s*11", r"5\.39\d*\s*[eE]\s*-?\s*44", r"1\.05\d*\s*[eE]\s*-?\s*34",
            r"6\.62\d*\s*[eE]\s*-?\s*34", r"299792458", r"2\.99792\d*\s*[eE]\s*\+?8",
            r"scipy\.constants", r"from\s+scipy\s+import\s+constants",
            r"\b(hbar|G_newton|G_N|t_planck|planck_time|l_planck|gravitational_constant)\b"]
    files = sorted(SRC.glob("*.py"))
    assert len(files) >= 2
    for f in files:
        for p in pats:
            assert not re.search(p, f.read_text()), f"{f.name}: {p}"
