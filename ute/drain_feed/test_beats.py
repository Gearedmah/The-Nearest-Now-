import numpy as np

import beats as B
from turn_back import balance


def test_wobbles_solve_the_real_equation():
    s = {k: v[..., :6] for k, v in B.settings().items()}; c = balance(s, 12)
    for j in range(6):
        g, n, E, d, x = s["g"][:, j], s["n"][j], s["E"][j], s["T"][j], c[:, j]; w = B.wobbles(g, n, E, d, x); w = w[np.argmax(w.real)]
        p = x[[2, 0, 1]]; h = 1e-6; f = lambda now, old: (1 - now.sum()/E)*(o := old[[2, 0, 1]])/(1 + o**n) - g*now
        A, L = (np.array([(f(x + h*e, x) - f(x - h*e, x))/(2*h) for e in np.eye(3)]).T, np.array([(f(x, x + h*e) - f(x, x - h*e))/(2*h) for e in np.eye(3)]).T)
        M = A + L*np.exp(-w*d) - w*np.eye(3); assert np.linalg.svd(M, compute_uv=False)[-1] < 1e-5


def test_count_does_not_depend_on_the_grid():
    s = {k: v[..., :60] for k, v in B.settings("delay_doubled").items()}; c = balance(s, 12)
    assert (B.beats(s, c, 64) == B.beats(s, c, 96)).mean() > .97
