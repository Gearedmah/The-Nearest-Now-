"""Every novelty instrument against systems with known answers, the decision
rules, and regression tests for the two instrument failures (L-v2-002, L-v2-005)."""
import math

import numpy as np
import pytest

import novelty as NV
from rotations import random_states

N = 2 ** 13


def test_lz_classic_and_extremes():
    assert NV.lz76_complexity([int(c) for c in "0001101001000101"]) == 6
    assert NV.lz_rate(np.zeros(N, int)) < 0.01


def test_logistic_and_standard_map_exponents():
    assert abs(NV.logistic_lyap(100000) - math.log(2)) < 1e-3
    assert abs(NV.standard_map_lyap(10.0, 100000) - math.log(5)) < 0.05
    assert abs(NV.standard_map_lyap(20.0, 100000) - math.log(10)) < 0.05


def test_entropy_rates_of_known_sources():
    rng = np.random.default_rng(1)
    coin = rng.integers(0, 2, N)
    assert 0.9 < NV.lz_rate(coin) < 1.15
    assert 0.9 < NV.compression_slope(coin) < 1.35
    assert abs(NV.block_entropies(rng.integers(0, 8, N), 1)[0] - 3) < 0.01
    xs = NV.logistic(N)
    assert 0.9 < NV.lz_rate((xs > 0.5).astype(int)) < 1.15


def test_repeat_and_rhyme_references():
    X = NV.circle_rotation(4096, 3 / 7, 0.01)
    assert NV.exact_period(X) == 7
    g = (math.sqrt(5) - 1) / 2
    Xg = NV.circle_rotation(N, g, 0.01)
    assert NV.exact_period(Xg[:4096]) is None
    s = (2 * (Xg[:, 0] > 0) + (Xg[:, 1] > 0)).astype(int)
    assert NV.lz_rate(s) < 0.05 and NV.compression_slope(s) < 0.05


def test_off_boundary_periodic_symbols_have_zero_rate():
    # L-v2-002 regression: started off the partition boundary, a period-7
    # rotation has exactly 7 distinct words of every length >= 3 (exact), and
    # h_L is zero up to finite-count noise (word counts differ by one at most).
    # (First version asserted h_L < 1e-12; finite counts give ~2e-8: L-v2-007.)
    X = NV.circle_rotation(N, 3 / 7, 0.01)
    s = (2 * (X[:, 0] > 0) + (X[:, 1] > 0)).astype(int)
    for L in range(3, 11):
        assert len({tuple(s[i:i + L]) for i in range(len(s) - L + 1)}) == 7
    h = NV.entropy_rate_blocks(s, 10)
    assert np.abs(h[3:]).max() < 7 * 8 / N


def test_seed_collision_is_caught():
    # L-v2-005 regression: a tangent draw from the same seed as the states is
    # parallel to them and must raise, not return NaN; the separate stream works.
    X = random_states(8, 99)
    with pytest.raises(ValueError):
        NV._tangent_basis(X, np.random.default_rng(99))
    V = NV._tangent_basis(X, NV._stream(99))
    assert np.abs(np.sum(V * X, axis=1)).max() < 1e-12


def test_compression_counter_pitfall():
    # a plain counter written as text looks like information to lzma
    text = "\n".join(str(i) for i in range(1, 20001)).encode()
    import lzma
    bits_full = 8 * len(lzma.compress(text, preset=9))
    bits_half = 8 * len(lzma.compress("\n".join(str(i) for i in range(1, 10001)).encode(), preset=9))
    assert (bits_full - bits_half) / 10000 > 0.5
    # lzma's own floor on a constant record is ~0.013 bits/symbol, not 0
    # (L-v2-008); accumulation must sit below the frozen RHYME threshold 0.05
    assert NV.compression_slope(np.ones(20000, dtype=np.uint8)) < 0.05


def test_closest_return_shrinks_for_rhyme():
    g = (math.sqrt(5) - 1) / 2
    a = NV.closest_return(NV.circle_rotation(1000, g, 0.01))
    b = NV.closest_return(NV.circle_rotation(10000, g, 0.01))
    assert b < a


TH = {"chaotic": 0.02}


def test_decision_rules():
    import run_v02 as R
    assert R.decide(0.5, None, False, 1.0, 99, 1.0, 1.0) == "GENERATED"
    assert R.decide(0.0, 4, False, 0.0, 99, 0.0, 0.0) == "REPEAT"
    assert R.decide(0.0, None, True, 1.0, 0.0, 0.0, 1.0) == "IMPORTED"
    assert R.decide(0.0, None, True, 1.0, 5.0, 0.0, 1.0) == "UNDECIDED"
    assert R.decide(0.0, None, False, 0.01, 99, 0.001, 0.01) == "RHYME"
    assert R.decide(0.0, None, False, 0.3, 99, 0.001, 0.3) == "UNDECIDED"
    with pytest.raises(ValueError):
        R.decide(0.0, None, False, float("nan"), 99, 0.001, 0.01)
