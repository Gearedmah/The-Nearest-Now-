#!/usr/bin/env python3
"""One door, one hinge, a code for each way through. See CODES_PREDICTIONS.md.

    python3 codes.py       # about a minute on 4 cores; writes codes.json
"""
import json
from concurrent.futures import ProcessPoolExecutor

import numpy as np

import together as G
import triangle as T
from held_note import CUT, HERE
from turn_back import balance

N = 300


def settings(seed):
    u = np.random.default_rng(seed).uniform
    return dict(g=u(.05, .5, (3, N)), T=u(.5, 30, N), n=u(2, 10, N), m=np.full(N, 2.), E=np.exp(u(np.log(5), np.log(40), N)), w=np.full(N, 1e9))


def door(x, dx, hinge, code):
    """1 at the hinge. code > 0: narrower when full, wider when empty. code < 0: the other way."""
    y = x/hinge; h = (y*y - 1)/(y*y + 1); D = np.exp(-code*h); return D, -code*D*4*y/(y*y + 1)**2*dx/hinge


def rule(s, hinge, way_in, way_out, seen=None):
    g, n, E = s["g"], s["n"], s["E"]
    def f(x, side, spoke, v, vside, vspoke):
        if seen is not None: seen[:] = max(seen[0], np.abs(x.sum(0)/E - 1).max()), min(seen[1], x.min())
        p, dp = T.S(side[[2, 0, 1]], vside[[2, 0, 1]], n); c, dc = x[:3], v[:3]; P, dP = x[3]/E, v[3]/E
        A, dA = door(c, dc, hinge, way_in); B, dB = door(c, dc, hinge, way_out)
        get, dget = P*p*A, dP*p*A + P*dp*A + P*p*dA; lose, dlose = g*c*B, g*dc*B + g*c*dB
        return np.concatenate([get - lose, (lose - get).sum(0)[None]]), np.concatenate([dget - dlose, (dlose - dget).sum(0)[None]])
    return f


def part(a):
    seed, way_in, way_out, start, ix, span = a; s = {k: v[..., ix] for k, v in settings(seed).items()}; c = balance(s, 12); seen = [0., np.inf]
    c = np.where(np.isfinite(c), c, 1.); x0 = np.repeat(np.array(G.STARTS[start])[:, None], len(ix), 1)
    _, h1, h2, moves, big, spread = T.run(rule(s, c, way_in, way_out, seen), np.concatenate([x0, (s["E"] - x0.sum(0))[None]]), s["T"], .02 if span > 1000 else .04, span/4, span)
    return (h1 > CUT) & (h2 > CUT) & (big < 1e3), moves > 1e-3, spread, seen


DOORS = {"none": (0, 0), "riemann_a": (.3, .3), "riemann_b": (-.3, -.3), "collatz_stirring": (-.3, .3), "collatz_calming": (.3, -.3)}


def main():
    Q = np.array_split(np.arange(N), 2); keys = [(d, s) for s in G.STARTS for d in DOORS]
    with ProcessPoolExecutor(4) as ex: got = list(ex.map(part, [(8128, *DOORS[d], s, ix, 2000) for d, s in keys for ix in Q]))
    out = {}
    for i, k in enumerate(keys):
        new, moves, apart = (np.concatenate([r[j] for r in got[2*i:2*i + 2]]) for j in range(3)); seen = [r[3] for r in got[2*i:2*i + 2]]
        out[", ".join(k)] = dict(still_moves=int(moves.sum()), never_repeats=int(new.sum()), share_of_movers=float((new & moves).sum()/moves.sum()),
                                 over_10_percent_apart=int((new & (apart > .1)).sum()), worst_total=float(max(a for a, _ in seen)), lowest_value=float(min(b for _, b in seen)))
    r = {d: out[f"{d}, first"] for d in DOORS}; m = {d: r[d]["still_moves"] - r["none"]["still_moves"] for d in DOORS}
    R, S = [r["riemann_a"], r["riemann_b"]], r["collatz_stirring"]
    out["verdict"] = {"1_totals_to_zero": all(x["worst_total"] < 1e-9 and x["lowest_value"] >= 0 for x in r.values()),
                      "2_riemann_cannot_stir": all(abs(m[d]) <= 6 for d in ("riemann_a", "riemann_b")),
                      "3_collatz_can": m["collatz_stirring"] >= 15 and m["collatz_calming"] <= -15,
                      "4_more_new": all(S["never_repeats"] >= x["never_repeats"] + 15 for x in R),
                      "5_seans_guess": all(S["share_of_movers"] >= x["share_of_movers"] + .1 for x in R)}
    (HERE/"codes.json").write_text(json.dumps(out, indent=1) + "\n")
    for k, v in out.items(): print(k, json.dumps(v))


if __name__ == "__main__":
    main()
