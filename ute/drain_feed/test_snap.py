import numpy as np

import snap as S

P = (np.array([[.1]*3 + [.14]*3]).T, np.array([6.]), np.array([.3]), np.array([.2]), np.array([.3])); T = np.array([5.])


def go(x0, over=True, steps=22000, begin=20.):
    f = S.Snap(S.rule(True, *P), over, begin=begin); last = {}
    def g(x, a, b, v, *r):
        if f.calls % 2 == 0: last["x"], last["v"] = x.copy(), v.copy()
        return f(x, a, b, v, *r)
    S.t.run(g, x0, T, S.DT, 0, steps*S.DT); return last["x"][:7, 0], last["v"][:7, 0], f


def first():
    x0 = np.zeros((8 + S.SLOTS, 1)); x0[:8, 0] = S.STARTS["late"]; return x0


def test_carried_difference_matches_a_real_one_through_snaps():
    x0 = first(); d = np.random.default_rng(0).normal(size=x0.shape); e = 1e-6   # run() starts from this same difference
    x, v, f = go(x0); assert len(f.log) >= 3
    real = go(x0 + e*d)[0] - go(x0 - e*d)[0]
    assert abs(real@v)/np.linalg.norm(real)/np.linalg.norm(v) > .999


def test_push_halves_forever_or_starts_over():
    size = lambda over: [b for _, _, b in go(first(), over, 45000)[2].log]
    a, b = size(False), size(True)
    assert len(a) > 7 and np.allclose(a, .5**np.arange(len(a)))
    assert len(b) > 7 and b[7] == 1 and np.allclose(b[:7], a[:7])


def test_no_snap_is_the_plain_hinge():
    f = S.Snap(S.rule(True, *P), True, begin=1e9); x, a, b, v, c, d = np.random.default_rng(1).normal(size=(6, 8 + S.SLOTS, 1))
    assert np.allclose(f(x, a, b, v, c, d)[0][:8], S.rule(True, *P)(*(y[:8] for y in (x, a, b, v, c, d)))[0])
