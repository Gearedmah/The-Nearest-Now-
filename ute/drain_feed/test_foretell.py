import numpy as np

import foretell as F
import together as G
from turn_back import balance, turn_back

s = {k: v[..., :12] for k, v in F.settings("fresh").items()}; c = balance(s)


def test_balance_point_really_balances():
    x = np.concatenate([c, (s["E"] - c.sum(0))[None]]); z = 0*x; assert np.abs(G.rule(s)(x, x, z, z, z, z)[0]).max() < 1e-6


def test_turn_matches_a_real_nudge():
    """Nudge the last corner 0.01% and see where this corner would then balance (store held)."""
    k = turn_back(s, c)[1]; e = 1e-4; P = 1 - c.sum(0)/s["E"]; p = c[[2, 0, 1]]*(1 + e); S = P*p/(1 + p**s["n"])
    lo, hi = c*.9, c*1.1
    for _ in range(80):
        mid = (lo + hi)/2; up = S/(1 + (mid/s["w"])**s["m"]) > s["g"]*mid; lo, hi = np.where(up, mid, lo), np.where(up, hi, mid)
    assert np.allclose(-np.log(mid/c)/e, k, atol=.02)


def test_sorting():
    new = np.array([0, 0, 1, 1], bool); assert F.sorts(np.array([1, 2, 3, 4.]), new) == 1 and F.sorts(np.ones(4), new) == .5
