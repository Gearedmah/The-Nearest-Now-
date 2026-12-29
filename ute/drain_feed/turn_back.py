#!/usr/bin/env python3
"""How hard does each setting turn back at its balance point? See FORETELL_PREDICTIONS.md.

At the balance point every corner gets exactly what it loses. If the last corner held
1% more there, this one would end up with about k% less (gate included). The number is
the middle (geometric mean) k of the three corners: one number, no run needed.
"""
import numpy as np
from scipy.optimize import least_squares


def balance(s, tries=40):
    """The balance point of every setting: the most even one, if there are several."""
    N = len(s["T"]); out = np.full((3, N), np.nan); q = np.random.default_rng(0)
    starts = np.vstack([np.zeros(3), np.full(3, .3), np.full(3, -.3), q.uniform(-2.5, 2, (tries, 3))])
    for j in range(N):
        g, n, m, E, w = s["g"][:, j], s["n"][j], s["m"][j], s["E"][j], s["w"][j]; best = np.inf
        def off(z):  # log(get / lose)
            c = np.exp(z); p = c[[2, 0, 1]]
            return np.log(np.maximum(1 - c.sum()/E, 1e-9)) + np.log(p) - np.log1p(p**n) - np.log1p((c/w)**m) - np.log(g*c)
        for z0 in starts:
            r = least_squares(off, z0, bounds=(-8, 4), xtol=1e-12, ftol=1e-12)
            if np.abs(r.fun).max() < 1e-7 and np.ptp(r.x) < best - 1e-6: best = np.ptp(r.x); out[:, j] = np.exp(r.x)
    return out


def turn_back(s, c=None):
    c = balance(s) if c is None else c; r = c[[2, 0, 1]]**s["n"]; y = (c/s["w"])**s["m"]
    k = ((s["n"] - 1)*r - 1)/(1 + r)/(1 + s["m"]*y/(1 + y)); p = k.prod(0)
    return np.cbrt(p), k
