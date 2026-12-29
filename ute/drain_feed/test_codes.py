import numpy as np

import codes as C

q = np.random.default_rng(6); s = C.settings(1); hinge = q.uniform(.5, 2, (3, C.N))


def test_carried_difference_and_totals():
    x, y, u, v = (q.uniform(.1, 3, (4, C.N)) for _ in range(4)); e = 1e-6; f = C.rule(s, hinge, -.3, .3); z = 0*x
    d = (f(x + e*u, y + e*v, z, z, z, z)[0] - f(x - e*u, y - e*v, z, z, z, z)[0])/(2*e); a, b = f(x, y, z, u, v, z)
    assert np.allclose(d, b, rtol=1e-4, atol=1e-5) and np.abs(a.sum(0)).max() < 1e-12


def test_same_code_cancels_at_a_balanced_hinge_and_two_codes_do_not():
    y = q.uniform(.1, 3, (4, C.N)); x = y.copy(); n = s["n"]; p = y[[2, 0, 1]]/(1 + y[[2, 0, 1]]**n)
    t = dict(s, g=x[3]/s["E"]*p/x[:3]); z = 0*x; v = z.copy(); v[0] = 1  # x balances with these drains; nudge one corner
    slope = lambda a, b: C.rule(t, x[:3], a, b)(x, y, z, v, z, z)[1][:3]
    assert np.abs(C.rule(t, x[:3], .3, .3)(x, y, z, z, z, z)[0]).max() < 1e-12
    assert np.allclose(slope(.3, .3), slope(0, 0)) and np.allclose(slope(-.3, .3)[0], .4*slope(0, 0)[0]) and np.allclose(slope(.3, -.3)[0], 1.6*slope(0, 0)[0])


def collatz_loops(sign, top=2000):
    loops = set()
    for k in range(1, top):
        x = sign*k; seen = set()
        while x not in seen: seen.add(x); x = x//2 if x % 2 == 0 else 3*x + 1
        y, loop = x, [x]
        while (y := y//2 if y % 2 == 0 else 3*y + 1) != x: loop.append(y)
        loops.add(min(loop, key=abs))
    return loops


def test_collatz_goes_differently_below_zero():
    assert collatz_loops(1) == {1} and collatz_loops(-1) == {-1, -5, -17}
