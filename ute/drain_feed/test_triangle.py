import numpy as np

import triangle as t

VERSIONS = [t.MAIN, "ring_no_center", "center_only_shares", "all_only_share", "push_back"]
g, n, r = np.full(4, .2), np.array([2.5, 4, 6, 9]), np.full(4, .3)


def test_carried_difference_matches_a_real_one():
    q = np.random.default_rng(1); e = 1e-6
    for ver in VERSIONS:
        x, a, b, u, v, w = (q.normal(size=(4, 4)) for _ in range(6)); f = t.rule(ver, g, n, r)
        d = (f(x+e*u, a+e*v, b+e*w, u, v, w)[0] - f(x-e*u, a-e*v, b-e*w, u, v, w)[0])/(2*e)
        assert np.allclose(d, f(x, a, b, u, v, w)[1], rtol=1e-5, atol=1e-6)


def test_arrows_go_was_is_willbe_was():
    """Something only at WAS feeds IS by the side, and all three only through I."""
    z = np.zeros((4, 4)); was = z.copy(); was[0] = .5; I = z.copy(); I[3] = .5
    f = t.rule(t.MAIN, g, n, r)
    by_side = f(z, was, z, z, z, z)[0]
    assert (by_side[1] > 0).all() and (by_side[[0, 2, 3]] == 0).all()
    by_center = f(z, z, I, z, z, z)[0]
    assert (by_center[:3] > 0).all() and np.ptp(by_center[:3], axis=0).max() == 0
    assert (f(z, z, was, z, z, z)[0][3] > 0).all()


def test_sharing_only_goes_flat_and_equal():
    x0 = np.repeat(np.array([[.6], [.3], [0], [0]]), 4, 1)
    _, _, _, moves, big, spread = t.run(t.rule("all_only_share", g, n, r), x0, np.full(4, 2.), .02, 400, 400)
    assert (moves < 1e-3).all() and (spread < 1e-3).all() and (big > .01).all()
