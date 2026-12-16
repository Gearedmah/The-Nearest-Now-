"""Models against independent formulas and integrators."""
import numpy as np
import pytest
from scipy.integrate import solve_ivp

import models as M
from rotations import E_AB, N_HAT, random_states


def haake_kicked_top(v, alpha, k):
    """Classical kicked top, written out by hand: rotate about y by alpha,
    then about z by k*z."""
    x, y, z = v
    x1, y1, z1 = x * np.cos(alpha) + z * np.sin(alpha), y, -x * np.sin(alpha) + z * np.cos(alpha)
    a = k * z1
    return np.array([x1 * np.cos(a) - y1 * np.sin(a), x1 * np.sin(a) + y1 * np.cos(a), z1])


@pytest.mark.parametrize("alpha,k", [(np.pi / 2, 6.0), (1.1, 3.0)])
def test_O3k_is_the_kicked_top(alpha, k):
    zp, yp = E_AB, N_HAT
    xp = np.cross(yp, zp)
    Q = np.array([xp, yp, zp])                      # our coordinates -> kicked-top frame
    m = M.Kicked(alpha, k, axis=E_AB)
    for x in random_states(20, 8):
        assert np.abs(Q @ m.step(x) - haake_kicked_top(Q @ x, alpha, k)).max() < 1e-13


def test_rate_modulated_period_by_quadrature():
    m = M.RateModulated(1.0, 0.5)
    for x0 in random_states(4, 9):
        P = m.period(x0)
        x = x0.copy()
        for _ in range(20000):
            x = m.step(x, P / 20000)
        assert np.linalg.norm(x - x0) < 1e-6


@pytest.mark.parametrize("make,z0", [
    (lambda: M.TiltCoupled(1.0, 6.0), np.array([0.6, 0.0, 0.8])),
    (lambda: M.Memory(1.0, 1.5, 2.0), np.array([0.6, 0.0, 0.8, 0.1, -0.2, 0.3]))])
def test_splitting_is_second_order_against_dop853(make, z0):
    m = make()
    T = 2.0
    ref = solve_ivp(lambda t, z: m.rhs(z), (0, T), z0, method="DOP853", rtol=1e-13, atol=1e-14).y[:, -1]
    errs = []
    for n in (200, 400, 800):
        z = z0.copy()
        for _ in range(n):
            z = m.step(z, T / n)
        errs.append(np.linalg.norm(z - ref))
    order = np.log2(errs[0] / errs[1]), np.log2(errs[1] / errs[2])
    assert 1.8 < order[0] < 2.2 and 1.8 < order[1] < 2.2


def test_random_coins_are_one_bit():
    c = M.RandomKicks.coins(100000, 1)
    assert set(np.unique(c)) == {-1.0, 1.0} and abs(c.mean()) < 0.01


def test_quantize_levels():
    u = np.linspace(-1, 1, 1001)
    q = M.quantize(u, 8)
    assert len(np.unique(q)) == 8 and np.abs(q - u).max() <= 1 / 8 + 1e-12


def test_tilt_coupling_conserves_its_hamiltonian():
    """D-4: on |x| = 1, O2c conserves H = omega (a+h+b) + (kappa/2)(x.e)^2, so its
    orbits are level curves of H. Checked with an independent integrator."""
    m = M.TiltCoupled(1.0, 6.0)
    H = lambda x: x.sum() + 3.0 * (x @ m.e) ** 2
    for x0 in random_states(5, 13):
        sol = solve_ivp(lambda t, z: m.rhs(z), (0, 200), x0, method="DOP853", rtol=1e-12, atol=1e-13)
        Hs = np.array([H(z) for z in sol.y.T])
        assert np.abs(Hs - H(x0)).max() < 1e-8
