"""UTE-001: the triad ODE. Invariants, independent solutions, convergence,
dimensional checks, and negative controls."""
import numpy as np
import pytest

import triad as T

RNG = np.random.default_rng(20261129)
STATES = [np.array([1.0, 0.2, -0.5]),     # nonzero sum
          np.array([1.0, -1.0, 0.0]),     # neutral sum
          np.array([2.0, 0.0, 0.0]),      # nonzero sum, one channel
          RNG.normal(size=3)]
OMEGAS = [1.0, 1.3, -0.7, 4.0]


def test_rhs_is_the_matrix_form():
    for x in RNG.normal(size=(20, 3)):
        for w in OMEGAS:
            np.testing.assert_allclose(T.rhs(x, w), w * T.M @ x, atol=1e-14)
    np.testing.assert_array_equal(T.M, T.cross_matrix([1, 1, 1]))


@pytest.mark.parametrize("x0", STATES)
@pytest.mark.parametrize("w", OMEGAS)
def test_closed_form_matches_scipy_expm(x0, w):
    tau = np.linspace(0, 12, 97)
    np.testing.assert_allclose(T.analytic(tau, x0, w), T.expm_solution(tau, x0, w), atol=1e-11)
    np.testing.assert_allclose(T.propagator(3.1, w) @ x0, T.expm_solution([3.1], x0, w)[0], atol=1e-12)


@pytest.mark.parametrize("x0", STATES)
def test_closed_form_matches_adaptive_integrator(x0):
    t, x, _ = T.adaptive(x0, 1.3, 20.0, "DOP853", rtol=1e-12, atol=1e-14)
    np.testing.assert_allclose(x, T.analytic(t, x0, 1.3), atol=1e-9)


@pytest.mark.parametrize("x0", STATES)
@pytest.mark.parametrize("w", OMEGAS)
def test_invariants_along_closed_form(x0, w):
    x = T.analytic(np.linspace(0, 50, 1001), x0, w)
    assert np.max(np.abs(T.drift(T.linear_invariant(x)))) < 1e-12
    assert np.max(np.abs(T.relative_drift(T.quadratic_invariant(x)))) < 1e-12


@pytest.mark.parametrize("x0", STATES)
def test_equal_amplitudes_120_degrees_and_offset(x0):
    w = 1.3
    tau = np.linspace(0, 10, 301)
    off, A, phi0 = T.neutral_sum_form(tau, x0, w)
    np.testing.assert_allclose(T.neutral_sum_eval(tau, off, A, phi0, w), T.analytic(tau, x0, w), atol=1e-12)
    assert off == pytest.approx(x0.sum() / 3)
    # each component oscillates about s/3 with the same amplitude
    x = T.analytic(np.linspace(0, T.period(w), 4001), x0, w)
    np.testing.assert_allclose(0.5 * (x.max(0) + x.min(0)), off, atol=1e-6)
    np.testing.assert_allclose(0.5 * (x.max(0) - x.min(0)), A, atol=1e-6)


@pytest.mark.parametrize("w", [1.3, -1.3])
def test_h_is_a_delayed_by_a_third_of_a_cycle(w):
    """For omega > 0, h(tau) = a(tau - P/3) and b(tau) = a(tau + P/3); omega < 0 swaps them."""
    x0 = STATES[0]
    P = T.period(w)
    tau = np.linspace(0, 10, 101)
    a_late = T.analytic(tau - np.sign(w) * P / 3, x0, w)[:, 0]
    a_early = T.analytic(tau + np.sign(w) * P / 3, x0, w)[:, 0]
    x = T.analytic(tau, x0, w)
    np.testing.assert_allclose(x[:, 1], a_late, atol=1e-12)
    np.testing.assert_allclose(x[:, 2], a_early, atol=1e-12)


def test_eigenvalues():
    for w in OMEGAS:
        ev = np.sort_complex(T.eigenvalues(w))
        np.testing.assert_allclose(ev.real, 0, atol=1e-12)
        np.testing.assert_allclose(np.sort(ev.imag), [-np.sqrt(3) * abs(w), 0, np.sqrt(3) * abs(w)], atol=1e-12)


# ---------------------------------------------------------------- controls

@pytest.mark.parametrize("method", list(T.FIXED_STEP_METHODS))
def test_omega_zero_nothing_moves(method):
    x0 = STATES[0]
    _, x = T.FIXED_STEP_METHODS[method](x0, 0.0, 5.0, 0.05)
    np.testing.assert_array_equal(x, np.tile(x0, (len(x), 1)))
    np.testing.assert_allclose(T.analytic([0, 3, 7], x0, 0.0), np.tile(x0, (3, 1)), atol=0)
    assert T.first_return(x0, 0.0) == 0.0  # a fixed point: no first return to find


def test_state_on_the_axis_is_fixed():
    x0 = np.array([0.3, 0.3, 0.3])
    np.testing.assert_allclose(T.analytic(np.linspace(0, 20, 50), x0, 1.3), np.tile(x0, (50, 1)), atol=1e-15)
    assert T.first_return(x0, 1.3) == 0.0


def test_negative_omega_runs_backwards():
    tau = np.linspace(0, 8, 81)
    for x0 in STATES:
        np.testing.assert_allclose(T.analytic(tau, x0, -1.3), T.analytic(-tau, x0, 1.3), atol=1e-12)


def test_only_omega_tau_matters():
    """Dimensional check: omega has no scale of its own (assumption audit T-2)."""
    tau = np.linspace(0, 6, 61)
    for k in [0.1, 2.0, 37.0]:
        np.testing.assert_allclose(T.analytic(tau / k, STATES[0], 1.3 * k), T.analytic(tau, STATES[0], 1.3), atol=1e-12)


# ------------------------------------------------------- recurrence (novelty)

@pytest.mark.parametrize("x0", STATES)
@pytest.mark.parametrize("w", OMEGAS)
def test_every_orbit_returns_exactly(x0, w):
    P = T.period(w)
    np.testing.assert_allclose(T.analytic([P, 2 * P, 7 * P], x0, w), np.tile(x0, (3, 1)), atol=1e-11)
    assert T.first_return(x0, w, tau_max=3 * P) == pytest.approx(P, rel=1e-6)


def test_no_return_before_one_period():
    x0, w = STATES[0], 1.3
    P = T.period(w)
    d = np.linalg.norm(T.analytic(np.linspace(0.02 * P, 0.98 * P, 2000), x0, w) - x0, axis=1)
    assert d.min() > 0.05 * np.linalg.norm(T.decompose(x0)[1])


# ------------------------------------------------------- integrators and drift

def test_euler_drift_is_reported_and_predicted():
    x0, w, h, te = STATES[0], 1.3, 0.01, 100.0
    t, x = T.euler(x0, w, te, h)
    q = T.quadratic_invariant(x)
    assert q[-1] > 100 * q[0]  # Euler inflates a^2+h^2+b^2 by more than 100x here
    assert q[-1] == pytest.approx(T.predicted_quadratic("euler", x0, w, h, len(t) - 1), rel=1e-9)
    assert np.max(np.abs(T.drift(T.linear_invariant(x)))) < 1e-12  # the linear invariant survives


def test_rk4_drift_is_small_negative_and_predicted():
    x0, w, h, te = STATES[0], 1.3, 0.01, 100.0
    t, x = T.rk4(x0, w, te, h)
    q = T.quadratic_invariant(x)
    pred = T.predicted_quadratic("rk4", x0, w, h, len(t) - 1)
    assert q[-1] < q[0]
    assert q[-1] - q[0] == pytest.approx(pred - q[0], rel=1e-3)


@pytest.mark.parametrize("method", ["implicit_midpoint", "exact_step"])
def test_invariant_preserving_methods_keep_both_invariants(method):
    x0, w, h, te = STATES[0], 1.3, 0.01, 100.0
    _, x = T.FIXED_STEP_METHODS[method](x0, w, te, h)
    assert np.max(np.abs(T.relative_drift(T.quadratic_invariant(x)))) < 1e-10  # rounding only
    assert np.max(np.abs(T.drift(T.linear_invariant(x)))) < 1e-10


def test_implicit_midpoint_has_phase_error_but_no_amplitude_error():
    x0, w, h, te = STATES[1], 1.0, 0.1, 50.0
    _, x = T.implicit_midpoint(x0, w, te, h)
    err = np.linalg.norm(x[-1] - T.analytic([te], x0, w)[0])
    assert err > 1e-3  # the phase lags: drift moved from amplitude into timing
    assert abs(T.relative_drift(T.quadratic_invariant(x))[-1]) < 1e-12


@pytest.mark.parametrize("method,steps", [
    ("euler", [0.02, 0.01, 0.005, 0.0025]),
    ("implicit_midpoint", [0.1, 0.05, 0.025, 0.0125]),
    ("rk4", [0.2, 0.1, 0.05, 0.025]),
])
def test_convergence_order(method, steps):
    slope, errs = T.observed_order(method, STATES[0], 1.0, 5.0, steps)
    assert all(e1 > e2 for e1, e2 in zip(errs, errs[1:]))
    assert abs(slope - T.NOMINAL_ORDER[method]) < 0.1


def test_adaptive_drift_shrinks_with_tolerance_but_is_not_zero():
    x0 = STATES[0]
    drifts = []
    for rtol, atol in [(1e-3, 1e-6), (1e-6, 1e-9), (1e-10, 1e-12)]:
        _, x, _ = T.adaptive(x0, 1.3, 1000.0, "RK45", rtol, atol)
        drifts.append(abs(T.relative_drift(T.quadratic_invariant(x))[-1]))
        assert np.max(np.abs(T.drift(T.linear_invariant(x)))) < 1e-12
    assert drifts[0] > drifts[1] > drifts[2] > 1e-10


# ------------------------------------------------- the checks are not vacuous

def test_drift_checker_detects_a_broken_trajectory():
    x = T.analytic(np.linspace(0, 10, 101), STATES[0], 1.3)
    broken = x * (1 + 1e-6 * np.arange(len(x)))[:, None]
    assert np.max(np.abs(T.relative_drift(T.quadratic_invariant(broken)))) > 1e-5
    assert np.max(np.abs(T.drift(T.linear_invariant(broken)))) > 1e-6


def test_model_energy_normalization_is_free():
    x = T.analytic(np.linspace(0, 10, 101), STATES[0], 1.3)
    for k in [1e-3, 1.0, 42.0]:
        E = T.model_energy(x, k)
        assert np.max(np.abs(E - E[0])) < 1e-11 * k
    np.testing.assert_allclose(T.model_energy(x, 42.0) / T.model_energy(x, 1.0), 42.0)
    with pytest.raises(ValueError):
        T.model_energy(x, 0.0)
