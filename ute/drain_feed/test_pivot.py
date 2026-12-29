import numpy as np

import pivot as P

q = np.random.default_rng(2); tt = np.arange(4000)*.5


def wave(way=1, common=0.):
    return np.column_stack([np.cos(.1*tt - way*2*np.pi*j/3) + common*np.cos(.037*tt) for j in range(3)] + [0*tt])


def test_carried_difference_matches_a_real_one():
    e = 1e-6; a = lambda lo, hi: q.uniform(lo, hi, 4)
    for kind in ("ring", "quark", "head", "even"):
        f = P.rule(kind, a(.05, .5), a(2, 10), a(.05, .5), a(.05, .5), a(.1, .5)); x, s, p, u, v, w = (q.normal(size=(4, 4)) for _ in range(6))
        d = (f(x+e*u, s+e*v, p+e*w, u, v, w)[0] - f(x-e*u, s-e*v, p-e*w, u, v, w)[0])/(2*e)
        assert np.allclose(d, f(x, s, p, u, v, w)[1], rtol=1e-4, atol=1e-6), kind


def test_pull_is_loose_near_and_steady_far():
    p = P.pulls("quark", np.array([[.01], [5.], [50.]]), 0, None, None, .3)[0][:, 0]
    assert p[0] < 1e-4 and .99 < p[1] <= p[2] <= 1


def test_no_order_is_built_into_the_dot():
    """Relabelling the corners just relabels the pulls."""
    x = q.normal(size=(3, 5)); o = [1, 0, 2]
    for kind in ("quark", "head"):
        assert np.allclose(P.pulls(kind, x, x, x, x, .3)[0][o], P.pulls(kind, x[o], x, x[o], x, .3)[0])


def test_look_tells_turning_from_not():
    for way in (1, -1):
        r = P.look(wave(way)); assert r["turns"] and r["sweeps"] and r["quiet"] and r["still"]
    assert P.look(wave(1, 1.))["turns"] and not P.look(wave(1, 1.))["quiet"]
    noise = np.array([np.convolve(q.normal(size=4040), np.ones(20), "same")[20:-20] for _ in range(4)]).T
    r = P.look(noise); assert not (r["turns"] or r["sweeps"] or r["quiet"] or r["still"])
    together = np.column_stack([np.cos(.1*tt)]*3 + [0*tt]); assert not P.look(together)["turns"]
