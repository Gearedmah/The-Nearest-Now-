"""Descending clock laws."""
import math

import numpy as np
import pytest

import descent as D
import models as M
from rotations import E_AB, random_states

LAWS = [("constant", {}), ("geometric", {"q": 0.9}), ("power", {"p": 2.0}), ("power", {"p": 0.5}),
        ("floored", {"f": 0.25, "q": 0.99}), ("stretched", {"lam": 0.1, "beta": 0.5}),
        ("ascending", {"q": 1.001})]


@pytest.mark.parametrize("law,p", LAWS)
def test_first_tick_and_direction(law, p):
    T = D.durations(law, 500, **p)
    assert T[0] == 1.0
    d = np.diff(T)
    if law == "constant":
        assert np.all(d == 0)
    elif law == "ascending":
        assert np.all(d > 0)
    else:
        assert np.all(d < 0)
    if law == "floored":
        assert np.all(T >= p["f"])


def test_totals():
    for q in (0.5, 0.9, 136 / 137):
        assert abs(D.total_duration("geometric", q=q) - 1 / (1 - q)) < 1e-12
        assert abs(D.durations("geometric", 20000, q=q).sum() - 1 / (1 - q)) < 1e-9
    assert abs(D.total_duration("power", p=2.0) - math.pi ** 2 / 6) < 1e-12
    for law, p in [("power", {"p": 1.0}), ("power", {"p": 0.5}), ("floored", {"f": 0.25, "q": 0.99}),
                   ("constant", {}), ("ascending", {"q": 1.01})]:
        assert D.total_duration(law, **p) == math.inf
    s = D.total_duration("stretched", lam=0.1, beta=0.5)
    assert math.isfinite(s) and abs(s - D.durations("stretched", 200000, lam=0.1, beta=0.5).sum()) < 1e-6


def test_slaved_records_identical_under_every_law():
    k = M.Kicked(np.pi / 2, 6.0, axis=E_AB)
    x0 = random_states(1, 3)[0]
    ref = D.run_records(k, x0, D.durations("constant", 300), np.pi / 2, 6.0, "slaved", "fixed")
    for law, p in LAWS:
        rec = D.run_records(k, x0, D.durations(law, 300, **p), np.pi / 2, 6.0, "slaved", "fixed")
        assert np.array_equal(rec, ref)


def test_free_carrier_makes_descent_visible():
    k = M.Kicked(np.pi / 2, 6.0, axis=E_AB)
    x0 = random_states(1, 3)[0]
    a = D.run_records(k, x0, D.durations("constant", 300), np.pi / 2, 6.0, "free", "fixed")
    b = D.run_records(k, x0, D.durations("geometric", 300, q=0.9), np.pi / 2, 6.0, "free", "fixed")
    assert not np.array_equal(a, b)


def test_bad_parameters():
    with pytest.raises(ValueError):
        D.durations("geometric", 10, q=1.1)
    with pytest.raises(ValueError):
        D.durations("ascending", 10, q=0.9)
