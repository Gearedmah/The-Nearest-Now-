"""UTE-002: phase sums. Signed cancellation, constant model energy, and
measurement are tested as separate things."""
import numpy as np
import pytest

import phase as P
import triad as T

RNG = np.random.default_rng(20261129)


def test_symmetric_three_phase_sums():
    theta = RNG.uniform(0, 2 * np.pi, 500)
    for A in [0.3, 1.0, 7.5]:
        u = P.symmetric_signals(theta, A)
        np.testing.assert_allclose(u.sum(1), 0, atol=1e-13 * A)
        np.testing.assert_allclose((u ** 2).sum(1), 1.5 * A * A, rtol=1e-13)


@pytest.mark.parametrize("seed", range(6))
def test_phasor_predictions_match_samples(seed):
    rng = np.random.default_rng(seed)
    amps, phases = rng.uniform(0.2, 2.0, 3), rng.uniform(0, 2 * np.pi, 3)
    pred, meas = P.predicted_sums(amps, phases), P.measured_sums(amps, phases)
    for key in pred:
        assert meas[key] == pytest.approx(pred[key], rel=1e-5, abs=1e-12)


def _balanced_cases(n=20):
    rng = np.random.default_rng(7)
    for _ in range(n):
        A = rng.uniform(0.1, 5.0)
        phases = rng.uniform(0, 2 * np.pi) + rng.permutation(P.SYMMETRIC_PHASES)
        yield np.full(3, A), phases


def test_balanced_iff_equal_amplitudes_and_120_degrees():
    """Numerical side of the theorem: S = Q = 0 exactly when the amplitudes are
    equal and the phases 120 degrees apart."""
    for amps, phases in _balanced_cases():
        assert P.is_balanced(amps, phases) and P.equal_and_120(amps, phases)
        for d in [1e-3, 0.2]:
            bent = phases.copy()
            bent[1] += d
            assert not P.is_balanced(amps, bent) and not P.equal_and_120(amps, bent)
            scaled = amps.copy()
            scaled[2] *= 1 + d
            assert not P.is_balanced(scaled, phases) and not P.equal_and_120(scaled, phases)
    for seed in range(50):  # random triples are (almost surely) neither
        rng = np.random.default_rng(100 + seed)
        amps, phases = rng.uniform(0.2, 2, 3), rng.uniform(0, 2 * np.pi, 3)
        assert P.is_balanced(amps, phases) == P.equal_and_120(amps, phases) == False  # noqa: E712


@pytest.mark.parametrize("delta", [1e-3, 0.1, 0.5, 1.0, 2.0, np.pi])
def test_phase_offset_sweep(delta):
    meas = P.measured_sums(*P.phase_offset_case(delta))
    pred = P.phase_offset_prediction(delta)
    for key in pred:
        assert meas[key] == pytest.approx(float(pred[key]), rel=1e-5, abs=1e-12)


@pytest.mark.parametrize("eps", [-0.9, -0.5, -1e-3, 0.1, 1.0, 3.0])
def test_amplitude_sweep(eps):
    meas = P.measured_sums(*P.amplitude_case(eps))
    pred = P.amplitude_prediction(eps)
    for key in pred:
        assert meas[key] == pytest.approx(float(pred[key]), rel=1e-5, abs=1e-12)


def test_signed_cancellation_without_constant_energy():
    amps, phases = P.CANCEL_NOT_CONSTANT
    S, Q = P.phasor_sums(amps, phases)
    assert abs(S) < 1e-14 and Q == pytest.approx(2j, abs=1e-14)
    m = P.measured_sums(amps, phases)
    assert m["signed_sum_amplitude"] < 1e-12
    assert m["squared_sum_oscillation"] == pytest.approx(1.0, rel=1e-6)


def test_constant_energy_without_signed_cancellation():
    amps, phases = P.CONSTANT_NOT_CANCEL
    S, Q = P.phasor_sums(amps, phases)
    assert abs(Q) < 1e-14 and S == pytest.approx(1 + 1j * np.sqrt(3), abs=1e-14)
    m = P.measured_sums(amps, phases)
    assert m["squared_sum_oscillation"] < 1e-12
    assert m["signed_sum_amplitude"] == pytest.approx(2.0, rel=1e-6)


def test_zero_signed_sum_is_not_zero_energy():
    for A in [0.5, 2.0]:
        r = P.single_channel_readings(A)
        assert abs(r["time_average"]) < 1e-12
        assert r["mean_square"] == pytest.approx(A * A / 2)
        u = P.symmetric_signals(np.linspace(0, 2 * np.pi, 100), A)
        assert np.all(np.abs(u.sum(1)) < 1e-12) and np.all((u ** 2).sum(1) > 1.4 * A * A)


def test_triad_rotating_part_is_balanced():
    """The link between 001 and 002: the ODE's rotating part is a balanced three-phase set."""
    x0, w = np.array([1.0, 0.2, -0.5]), 1.3
    tau = np.linspace(0, 3 * T.period(w), 3001)
    off, amp, lag = P.fit_waves(tau, T.analytic(tau, x0, w), np.sqrt(3) * w)
    np.testing.assert_allclose(off, x0.sum() / 3, atol=1e-12)
    assert P.equal_and_120(amp, -lag, tol=1e-9) and P.is_balanced(amp, -lag, tol=1e-9)


# ---------------------------------------------------------- coupling asymmetry

def test_equal_skew_coupling_is_the_spec_model():
    np.testing.assert_array_equal(P.skew_generator([1, 1, 1]), T.M)
    rep = P.invariant_report(P.skew_generator([1, 1, 1]), [1.0, 0.2, -0.5], np.linspace(0, 20, 201))
    assert rep["max_abs_change_sum"] < 1e-12 and rep["max_rel_change_sq"] < 1e-11


@pytest.mark.parametrize("c", [[1.0, 0.5, 2.0], [1.0, 1.0, 1.2], [0.2, 3.0, 1.0]])
def test_unequal_skew_coupling(c):
    x0 = np.array([1.0, 0.2, -0.5])
    tau = np.linspace(0, 20, 2001)
    G = P.skew_generator(c)
    x = P.evolve(G, x0, tau)
    rep = P.invariant_report(G, x0, tau)
    assert rep["skew_symmetric"]
    assert rep["max_rel_change_sq"] < 1e-11                         # |x|^2 kept
    assert np.max(np.abs(x @ np.array(c) - np.dot(c, x0))) < 1e-12  # c . x kept
    assert rep["max_abs_change_sum"] > 1e-2                         # a+h+b not kept
    Om, par, amp, lag = P.skew_component_waves(c, x0)
    f_off, f_amp, f_lag = P.fit_waves(tau, x, Om)
    np.testing.assert_allclose(f_off, par, atol=1e-10)
    np.testing.assert_allclose(f_amp, amp, atol=1e-10)
    np.testing.assert_allclose(np.angle(np.exp(1j * (f_lag - lag))), 0, atol=1e-9)
    assert not P.equal_and_120(amp, -lag, tol=1e-3)  # the equal-amplitude 120 degree pattern is gone


@pytest.mark.parametrize("eps", [0.05, -0.05, 0.3])
def test_non_skew_circulant_coupling(eps):
    x0 = np.array([1.0, 0.2, -0.5])
    tau = np.linspace(0, 20, 401)
    G = P.circulant_generator(eps)
    x = P.evolve(G, x0, tau)
    np.testing.assert_allclose(x, P.circulant_prediction(eps, x0, tau), atol=1e-10 * np.exp(abs(eps) * 20))
    rep = P.invariant_report(G, x0, tau)
    assert not rep["skew_symmetric"]
    assert rep["max_abs_change_sum"] > 1e-2 and rep["max_rel_change_sq"] > 1e-2  # neither invariant kept
    # absolute floor: the sum decays while |x| grows, so rounding is set by |x|, not by the sum
    np.testing.assert_allclose(x.sum(1), x0.sum() * np.exp(-eps * tau), rtol=1e-10,
                               atol=1e-12 * np.abs(x).max())
    perp0 = x0 - x0.mean()
    perp = x - x.mean(1, keepdims=True)
    np.testing.assert_allclose((perp ** 2).sum(1), (perp0 @ perp0) * np.exp(eps * tau), rtol=1e-10)
    # cyclic symmetry survives: with the growth removed, the rotating part is still balanced
    Om = np.sqrt(3) * (2 + eps) / 2
    off, amp, lag = P.fit_waves(tau, perp * np.exp(-eps * tau / 2)[:, None], Om)
    assert P.equal_and_120(amp, -lag, tol=1e-8)


def test_circulant_eigenvalues():
    for eps in [0.0, 0.05, -0.2]:
        # sorted by imaginary part: the real parts can be +-0 rounding noise (ledger L-005)
        ev = np.linalg.eigvals(P.circulant_generator(eps))
        want = np.array([-eps, eps / 2 + 1j * np.sqrt(3) * (2 + eps) / 2, eps / 2 - 1j * np.sqrt(3) * (2 + eps) / 2])
        np.testing.assert_allclose(ev[np.argsort(ev.imag)], want[np.argsort(want.imag)], atol=1e-12)
