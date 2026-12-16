"""Every v0.2 coupling conserves a^2+h^2+b^2 (to rounding); which ones keep a+h+b."""
import numpy as np
import pytest

import models as M
from rotations import E_AB, E_H, N_HAT, energy, random_states, total

X = random_states(16, 11)
N = 3000
TOL = 2e-15 * N * 10


@pytest.mark.parametrize("axis,levels", [(E_AB, None), (E_H, None), (N_HAT, None), (E_AB, 8)])
def test_kicked_energy(axis, levels):
    k = M.Kicked(np.pi / 2, 6.0, axis=axis, levels=levels)
    Y = X.copy()
    for _ in range(N):
        Y = k.step(Y)
    assert np.abs(energy(Y) - 1).max() < TOL


def test_random_and_verifier_energy():
    rk = M.RandomKicks(np.pi / 2, 1.0)
    c = rk.coins(N, 5)
    assert np.abs(energy(rk.run(X[0], c)) - 1).max() < TOL
    Xr, hist, _ = M.Verifier(np.pi / 2, 1.0, 6).run(X[1], N)
    assert np.abs(energy(Xr) - 1).max() < TOL and hist.verify()


@pytest.mark.parametrize("make", [lambda: M.RateModulated(1.0, 0.5), lambda: M.TiltCoupled(1.0, 6.0)])
def test_flow_energy(make):
    m = make()
    Y = X.copy()
    for _ in range(N):
        Y = m.step(Y, 0.01)
    assert np.abs(energy(Y) - 1).max() < TOL


def test_memory_energy_any_memory():
    Z = np.c_[X, random_states(16, 12) * 3.0]
    m = M.Memory(1.0, 2.0, 2.0)
    for _ in range(N):
        Z = m.step(Z, 0.01)
    assert np.abs(energy(Z[:, :3]) - 1).max() < TOL


def test_sum_kept_only_by_untilted_axes():
    s0 = total(X)
    r = M.RateModulated(1.0, 0.5)
    al = M.Kicked(np.pi / 2, 6.0, axis=N_HAT)
    Y1, Y2 = X.copy(), X.copy()
    for _ in range(500):
        Y1, Y2 = r.step(Y1, 0.01), al.step(Y2)
    assert np.abs(total(Y1) - s0).max() < 1e-12
    assert np.abs(total(Y2) - s0).max() < 1e-11
    for m in (M.Kicked(np.pi / 2, 6.0, axis=E_AB), M.Kicked(np.pi / 2, 6.0, axis=E_H)):
        Y = X.copy()
        for _ in range(50):
            Y = m.step(Y)
        assert np.abs(total(Y) - s0).max() > 1e-2       # tilting the axis breaks a+h+b
