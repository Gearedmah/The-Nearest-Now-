import numpy as np

import hinge as H

q = np.random.default_rng(6); u = lambda lo, hi, *s: q.uniform(lo, hi, (*s, 4))
P = dict(g=u(.05, .5, 6), n=u(2, 10), r=u(.05, .5), k=u(.05, .5), w=u(.1, .5))


def test_carried_difference_matches_a_real_one():
    e = 1e-6
    for linked in (True, False):
        f = H.rule(linked, **P); x, s, p, a, b, c = (q.normal(size=(8, 4)) for _ in range(6))
        d = (f(x+e*a, s+e*b, p+e*c, a, b, c)[0] - f(x-e*a, s-e*b, p-e*c, a, b, c)[0])/(2*e)
        assert np.allclose(d, f(x, s, p, a, b, c)[1], rtol=1e-4, atol=1e-6)


def test_unlinked_sides_cannot_hear_each_other_and_linked_ones_can():
    x, s, p, v = (q.normal(size=(8, 4)) for _ in range(4)); y, s2, p2 = x.copy(), s.copy(), p.copy()
    for z in (y, s2, p2): z[3:6] += 1
    U, L = H.rule(False, **P), H.rule(True, **P); mine = [0, 1, 2, 6]
    assert np.allclose(U(x, s, p, v, v, v)[0][mine], U(y, s2, p2, v, v, v)[0][mine])
    assert not np.allclose(L(x, s, p, v, v, v)[0][6], L(y, s2, p2, v, v, v)[0][6])


def test_the_inverse_side_is_the_same_hinge():
    f = H.rule(True, **P); x, s, p, v = (q.normal(size=(8, 4)) for _ in range(4))
    # arrows the other way round on side two = its corners relabelled
    o = np.array([0, 1, 2, 3, 5, 4, 6, 7]); P2 = P | dict(g=P["g"][o[:6]])
    other = H.rule(True, **P2, before=np.array([2, 0, 1, 4, 5, 3]))
    assert np.allclose(other(x[o], s[o], p[o], v[o], v[o], v[o])[0], f(x, s, p, v, v, v)[0][o])
    # everything flipped = the same motion, flipped
    assert np.allclose(f(-x, -s, -p, v, v, v)[0], -f(x, s, p, v, v, v)[0])
    # side two flipped and seeing a flipped dot: the same motion, with side two flipped
    m = np.array([1, 1, 1, -1, -1, -1])[:, None]; pull = lambda c, d: H.pulls("quark", c - m*d, 0, None, None, P["w"])[0]
    c, d = x[:6], x[6]
    assert np.allclose(pull(m*c, d), m*H.pulls("quark", c - d, 0, None, None, P["w"])[0])


def test_bump_happens_once():
    f = H.bumped(lambda x, *r: (np.zeros((8, 1)), None)); total = 0
    for i in range(25100): total += H.DT/2*(f(None)[0][3, 0] + f(None)[0][3, 0])
    assert np.isclose(total, 1)
