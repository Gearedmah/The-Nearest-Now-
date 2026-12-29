import numpy as np

import was_is as w


def test_plain_version_is_the_original_triad():
    """With S plain, no drain and WAS free, IS and WILL_BE follow a, h, b exactly."""
    a, h, b = q = np.random.default_rng(3).normal(size=3)
    got = w.triad(np.zeros(1), np.zeros(1))(np.array([[h], [b]]), np.array([[a], [0.]]), np.zeros((2, 1)), np.zeros((2, 1)))[0]
    assert np.allclose(got[:, 0], [a - b, h - a])


def test_carried_difference_matches_a_real_one():
    q = np.random.default_rng(1); e = 1e-6; g = np.full(4, .2)
    for n in (np.zeros(4), np.ones(4), np.array([2.5, 4, 6, 9])):
        x, y, u, v = (q.normal(size=(2, 4)) for _ in range(4)); f = w.triad(g, n)
        d = (f(x + e*u, y + e*v, u, v)[0] - f(x - e*u, y - e*v, u, v)[0])/(2*e)
        assert np.allclose(d, f(x, y, u, v)[1], rtol=1e-5, atol=1e-6)
