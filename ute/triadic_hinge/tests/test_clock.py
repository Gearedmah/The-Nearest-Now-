"""UTE-003: clock laws. Fixed and varying ratios, finite totals, the Zeno
point, scale covariance, and the clock acting on the triad."""
import math

import numpy as np
import pytest

import clock as C

Q_SWEEP = [0.05, 0.3, 0.5, 0.8, 0.95, 0.99]


def test_constant_clock_has_no_finite_total():
    for N in [10, 1000]:
        assert C.cycle_starts(C.durations_constant(N, 2.0))[-1] == pytest.approx(2.0 * N)
    assert C.total_geometric(1.0) == np.inf
    assert C.partial_sum_geometric(1000, 1.0) == 1000.0


@pytest.mark.parametrize("q", Q_SWEEP)
@pytest.mark.parametrize("N", [1, 10, 100, 1000])
def test_geometric_partial_sums(q, N):
    d = C.durations_geometric(N, q, 1.7)
    S, total = math.fsum(d), C.total_geometric(q, 1.7)
    assert S == pytest.approx(C.partial_sum_geometric(N, q, 1.7), rel=1e-12)
    # the gap total - S_N = T0 q^N/(1-q) is positive, but below rounding once q^N < ~1e-15,
    # so the strict inequality is only checked where floating point can see it (ledger L-004)
    assert S <= total
    if q ** N > 1e-12:
        assert total - S == pytest.approx(1.7 * q ** N / (1 - q), rel=1e-6)


@pytest.mark.parametrize("q", Q_SWEEP)
def test_geometric_total_is_finite(q):
    """Infinitely many cycles, finite total: the Zeno-type accumulation."""
    total = C.total_geometric(q)
    assert total == pytest.approx(1 / (1 - q))
    N = int(np.ceil(np.log(1e-12) / np.log(q)))  # enough cycles for q^N < 1e-12
    assert math.fsum(C.durations_geometric(N, q)) == pytest.approx(total, rel=1e-11)


def test_expanding_clock_diverges():
    for q in [1.01, 1.5]:
        assert C.total_geometric(q) == np.inf
        s = [C.partial_sum_geometric(N, q) for N in (10, 100, 1000)]
        assert s[0] < s[1] < s[2] and s[2] > 100 * s[0]


def test_completed_cycles_closed_form_matches_counting():
    rng = np.random.default_rng(20261129)
    for q in [0.3, 0.8, 0.95]:
        d = C.durations_geometric(2000, q)
        t = rng.uniform(0, 0.999 * C.total_geometric(q), 200)
        np.testing.assert_array_equal(C.completed_cycles_geometric(t, q), C.completed_cycles(t, d))
    assert C.completed_cycles_geometric(C.total_geometric(0.8) + 1.0, 0.8) == np.inf


def test_zeno_point_phase_blows_up():
    q = 0.8
    total = C.total_geometric(q)
    d = C.durations_geometric(400, q)
    gaps = 10.0 ** -np.arange(1, 9)
    cycles = C.phase_cycles(total - gaps, d)
    assert np.all(np.diff(cycles) > 0)
    # each factor of 10 closer to the Zeno point adds log(10)/|log q| cycles (~10.3 for q = 0.8)
    np.testing.assert_allclose(np.diff(cycles), np.log(10) / abs(np.log(q)), rtol=0.03)
    rate = C.instantaneous_rate(d)
    assert rate[-1] / rate[0] == pytest.approx(q ** -399)


@pytest.mark.parametrize("p", [1.5, 2.0, 3.0])
def test_power_law_finite_for_p_above_1(p):
    N = 1000
    S = math.fsum(C.durations_power(N, p))
    lo, hi = C.power_tail_bounds(N, p)
    assert lo <= C.total_power(p) - S <= hi


@pytest.mark.parametrize("p", [0.5, 1.0])
def test_power_law_diverges_for_p_at_most_1(p):
    assert C.total_power(p) == np.inf
    S = [math.fsum(C.durations_power(N, p)) for N in (10 ** 3, 10 ** 4, 10 ** 5)]
    # each tenfold of cycles adds at least ln(10) - 0.01 for p = 1, more for p < 1
    assert S[1] - S[0] > np.log(10) - 0.01 and S[2] - S[1] > np.log(10) - 0.01


def test_power_law_as_a_varying_ratio():
    for p in [0.5, 1.5, 3.0]:
        np.testing.assert_allclose(C.durations_from_ratios(C.power_ratios(99, p)), C.durations_power(100, p), rtol=1e-12)
        r = C.power_ratios(10 ** 5, p)
        assert np.all(r < 1) and r[-1] == pytest.approx(1.0, abs=1e-4)


def test_random_ratio_clock_is_reproducible_and_bounded():
    d1, r1 = C.durations_random_ratio(400, 0.6, 0.9, seed=20261129)
    d2, r2 = C.durations_random_ratio(400, 0.6, 0.9, seed=20261129)
    d3, _ = C.durations_random_ratio(400, 0.6, 0.9, seed=1)
    np.testing.assert_array_equal(d1, d2)
    assert not np.array_equal(d1, d3)
    assert np.all((r1 >= 0.6) & (r1 <= 0.9))
    for d in (d1, d3):
        assert 1 / (1 - 0.6) <= math.fsum(d) <= 1 / (1 - 0.9)


def test_bad_parameters_are_refused():
    with pytest.raises(ValueError):
        C.durations_geometric(5, 0.0)
    with pytest.raises(ValueError):
        C.durations_from_ratios([0.5, -0.1])


# ------------------------------------------------------- units and phase

@pytest.mark.parametrize("law", ["geometric", "power", "random"])
def test_scale_covariance_no_absolute_frequency(law):
    """Rescale T0 by k and look at time k t: durations scale by k, phase is unchanged.
    So 360 degrees per cycle fixes phase, not seconds."""
    def make(T0):
        if law == "geometric":
            return C.durations_geometric(80, 0.7, T0)
        if law == "power":
            return C.durations_power(80, 1.5, T0)
        return C.durations_random_ratio(80, 0.6, 0.9, 5, T0)[0]
    t = np.linspace(0, 0.95 * C.cycle_starts(make(1.0))[-1], 57)
    for k in [1e-3, 2.5, 1e6]:
        np.testing.assert_allclose(make(k), k * make(1.0), rtol=1e-12)
        np.testing.assert_allclose(C.phase_degrees(k * t, make(k)), C.phase_degrees(t, make(1.0)), atol=1e-8)


def test_360_degrees_at_every_cycle_end_for_any_T0():
    for T0 in [1e-6, 1.0, 1e6]:
        d = C.durations_geometric(30, 0.8, T0)
        ends = C.cycle_starts(d)[1:]
        np.testing.assert_allclose(C.phase_degrees(ends, d), 360.0 * np.arange(1, 31), rtol=1e-12)


# ------------------------------------------------------ clock acting on the triad

def test_geometric_clock_on_triad_returns_every_cycle_in_finite_time():
    x0 = np.array([1.0, 0.2, -0.5])
    d = C.durations_geometric(25, 0.8)
    t, x = C.triad_under_clock(x0, d, samples_per_cycle=32)
    ends = np.searchsorted(t, C.cycle_starts(d)[1:] - 1e-12)
    np.testing.assert_allclose(x[ends], np.tile(x0, (len(d), 1)), atol=1e-9)
    s = C.orbit_summary(x)
    assert s["max_abs_change_sum"] < 1e-12 and s["max_rel_change_sq"] < 1e-9
    assert t[-1] < C.total_geometric(0.8)  # 25 full revolutions before the Zeno point


def test_smooth_varying_rate_only_reparametrizes():
    x0 = np.array([1.0, 0.2, -0.5])
    t, xn, xe = C.triad_smooth_rate(x0, lambda t: 1 + 0.5 * np.sin(t), lambda t: t + 0.5 * (1 - np.cos(t)), 30.0)
    np.testing.assert_allclose(xn, xe, atol=1e-9)
    s = C.orbit_summary(xn)
    assert s["max_abs_change_sum"] < 1e-12 and s["max_rel_change_sq"] < 1e-9
