import numpy as np

import bridge as B

q = np.random.default_rng(4); k, w, n = q.uniform(.05, .5, (3, 5)), q.uniform(.1, .6, 5), q.uniform(2, 20, 5)


def test_carried_difference_matches_a_real_one():
    x, y, u, v = (q.uniform(.05, 1, (3, 5)) for _ in range(4)); e = 1e-7
    d = (B.sent(x + e*u, y + e*v, u, v, k, w, n)[0] - B.sent(x - e*u, y - e*v, u, v, k, w, n)[0])/(2*e)
    assert np.allclose(d, B.sent(x, y, u, v, k, w, n)[1], rtol=1e-4, atol=1e-6)


def test_gate_opens_for_empty_and_shuts_for_full():
    one = np.ones((3, 5)); g = lambda y: B.sent(one, y*one, 0, 0, k, w, n)[0]/k
    assert np.allclose(g(0), 1) and (g(10) < .01).all()


def test_total_is_kept_and_smaller_steps_agree():
    T = np.array([2., 7., 15., 0., 1.])
    for slow in (True, False):
        X, *_, worst = B.run((.6, .3, .1), T, slow, n, w, k, 40, 100); assert worst < 1e-12
        Y = B.run((.6, .3, .1), T, slow, n, w, k, 40, 100, dt=.01)[0][::2]; assert np.abs(X - Y[:len(X)]).max() < 2e-3
