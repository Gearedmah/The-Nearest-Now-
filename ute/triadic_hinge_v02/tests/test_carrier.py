"""Carrier versus information."""
import numpy as np

import carrier as CR
import models as M
from rotations import N_HAT, SQRT3, energy, random_states, total, v01


def test_fit_recovers_v01_carrier():
    x0 = random_states(1, 4)[0]
    th = 0.7
    X = v01.analytic(np.arange(500) * th / SQRT3, x0, 1.0)
    r = CR.carrier_residual(X)
    assert r["rms_residual_rel"] < 1e-12
    assert abs(abs(r["axis"] @ N_HAT) - 1) < 1e-12 and abs(r["angle"] - th) < 1e-12


def test_fm_message_rides_on_unchanged_circle():
    x0 = random_states(1, 5)[0]
    for seed in (1, 2, 3):
        bits = np.random.default_rng(seed).integers(0, 2, 40)
        t, X, Xm = CR.fm_transmit(x0, bits)
        assert np.array_equal(CR.fm_receive(t, X, x0), bits)
        assert np.abs(total(X) - total(x0)).max() < 1e-12
        assert np.abs(energy(X) - energy(x0)).max() < 1e-12
        perm = np.random.default_rng(seed + 10).permutation(bits)
        _, _, Xm2 = CR.fm_transmit(x0, perm)
        assert np.array_equal(Xm, Xm2)          # the carrier's own clock sees no difference


def test_modulation_is_not_information():
    # O2s: large residual from the fitted carrier, but it stays on the circle
    x0 = random_states(1, 6)[0]
    m = M.RateModulated(1.0, 0.5)
    x, Xs = x0.copy(), [x0.copy()]
    for _ in range(400):
        for _ in range(20):
            x = m.step(x, 0.9069 / 20)
        Xs.append(x.copy())
    Xs = np.array(Xs)
    assert CR.carrier_residual(Xs)["rms_residual_rel"] > 1e-3
    assert np.abs(total(Xs) - total(x0)).max() < 1e-12
