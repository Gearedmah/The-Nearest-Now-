import numpy as np
import pytest

import balance as B

RNG = np.random.default_rng(7)


def rot_matrix(k, a):  # independent: matrix exponential form, built by hand
    K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * K @ K


def test_axes():
    assert abs(B.E @ B.U) < 1e-15
    assert abs(np.linalg.norm(B.E) - 1) < 1e-15 and abs(np.linalg.norm(B.U) - 1) < 1e-15


def test_rotate_matches_matrix_and_keeps_norm():
    x = B.random_starts(50, RNG)
    ang = RNG.uniform(-7, 7, 50)
    got = B.rotate(x, B.U, ang)
    want = np.array([rot_matrix(B.U, a) @ v for v, a in zip(x, ang)])
    assert np.abs(got - want).max() < 1e-13
    assert np.abs(np.linalg.norm(got, axis=1) - 1).max() < 1e-14


@pytest.mark.parametrize("kappa,lam", [(0, 0), (6, 0), (3, 0.3), (8, 0.8), (1, 1.0)])
def test_step_keeps_energy(kappa, lam):
    x = B.random_starts(64, RNG)
    m = x.copy()
    for _ in range(500):
        x, m = B.step(x, m, kappa, lam)
    assert np.abs(np.linalg.norm(x, axis=1) - 1).max() < 1e-12


def test_no_memory_is_the_kicked_top_by_hand():
    x = B.random_starts(20, RNG)
    got, _ = B.step(x, x.copy(), 6.0, 0.0)
    want = []
    for v in x:
        v = rot_matrix(B.E, np.pi / 2) @ v
        v = rot_matrix(B.U, 6.0 * (v @ B.U)) @ v
        want.append(v)
    assert np.abs(got - np.array(want)).max() < 1e-13


def test_full_pull_lands_on_memory():
    x = B.random_starts(10, RNG)
    m = B.random_starts(10, RNG) * 0.7
    got, _ = B.step(x, m, 0.0, 1.0, phi=0.0)
    mhat = m / np.linalg.norm(m, axis=1, keepdims=True)
    assert np.abs(got - mhat).max() < 1e-12


def test_memory_update():
    x = B.random_starts(5, RNG)
    m = np.zeros((5, 3))
    _, m2 = B.step(x, m, 0.0, 0.0, phi=0.0)
    assert np.abs(m2 - 0.1 * x).max() < 1e-15


def test_carrier_off_reading_constant():  # P6's argument
    x = B.random_starts(16, RNG)
    m = x.copy()
    r0 = x @ B.U
    for _ in range(200):
        x, m = B.step(x, m, 6.0, 0.0, phi=0.0)
    assert np.abs(x @ B.U - r0).max() < 1e-12


@pytest.mark.parametrize("kappa,lam", [(0, 0), (6, 0), (6, 0.8)])
def test_still_point_on_carrier_axis(kappa, lam):
    x = np.array([B.E, -B.E])
    x2, m2 = B.step(x, x.copy(), kappa, lam)
    assert np.abs(x2 - x).max() < 1e-15 and np.abs(m2 - x).max() < 1e-15


def test_measures_on_known_cases():
    x0 = B.random_starts(8, np.random.default_rng(B.SEED))
    carrier = B.run_cell(0, 0, x0, steps=2000)
    assert not carrier["generating"].any() and carrier["recognisable"].all() and carrier["moving"].all()
    assert np.abs(carrier["exponent"]).max() < 1e-6
    chaos = B.run_cell(6, 0, x0, steps=2000)
    assert chaos["generating"].all() and not chaos["recognisable"].any()
    frozen = B.run_cell(0, 0.5, x0, steps=2000)
    assert not frozen["moving"].any()


def test_twin_parallel_to_start_is_refused():
    x0 = B.random_starts(4, np.random.default_rng(B.SEED))
    with pytest.raises(ValueError):
        B.run_cell(6, 0, x0, steps=2000, rng=np.random.default_rng(B.SEED))


def test_too_few_steps_refused():
    with pytest.raises(ValueError):
        B.run_cell(0, 0, B.random_starts(2, RNG), steps=1500)
