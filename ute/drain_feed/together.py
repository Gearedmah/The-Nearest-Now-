#!/usr/bin/env python3
"""Three corners, one shared store, late news, a hump and a gate. See TOGETHER_PREDICTIONS.md.

    python3 together.py       # about two minutes on 4 cores; writes together.json
"""
import json
from concurrent.futures import ProcessPoolExecutor

import numpy as np

import triangle as T
from held_note import CUT, HERE

N = 300
STARTS = {"first": (1.2, .6, .2), "second": (.1, 2., 1.)}


def settings():
    u = np.random.default_rng(2912).uniform
    return dict(g=u(.05, .5, (3, N)), T=u(.5, 30, N), n=u(2, 10, N), m=u(2, 10, N), E=np.exp(u(np.log(5), np.log(40), N)), w=u(2, 4, N))


def rule(s, out="", seen=None):
    """x = (WAS, IS, WILL_BE, store). `out` names the piece taken out. seen = [worst total, lowest value]."""
    g, n, m, E, w = (s[k] for k in "gnmEw")
    def f(x, side, spoke, v, vside, vspoke):
        p, dp = side[[2, 0, 1]], vside[[2, 0, 1]]; c, dc = x[:3], v[:3]
        if seen is not None: seen[:] = max(seen[0], np.abs(x.sum(0)/E - 1).max()), min(seen[1], x.min())
        if out == "hump": q = np.abs(p)**n; dp = n*q/np.maximum(np.abs(p), 1e-12)/(1 + q)**2*np.sign(p)*dp; p = q/(1 + q)  # levels off
        else: p, dp = T.S(p, dp, n)
        y = np.abs(c)/w; q = y**m; G = 1/(1 + q); dG = -G*G*m*q/np.maximum(y, 1e-12)/w*np.sign(c)*dc
        if out == "gate": G, dG = 1., 0.
        P, dP = x[3]/E, v[3]/E; get = P*p*G; dget = dP*p*G + P*dp*G + P*p*dG; back = out != "passing"
        return (np.concatenate([get - g*c, (back*(g*c).sum(0) - get.sum(0))[None]]),
                np.concatenate([dget - g*dc, (back*(g*dc).sum(0) - dget.sum(0))[None]]))
    return f


def job(a):
    out, start, dt = a; s = settings(); c = np.repeat(np.array(STARTS[start])[:, None], N, 1); seen = [0., np.inf]
    _, h1, h2, moves, big, spread = T.run(rule(s, out, seen), np.concatenate([c, (s["E"] - c.sum(0))[None]]), s["T"]*(out != "late"), dt)
    new = (h1 > CUT) & (h2 > CUT) & (big < 1e3)
    return a, new, dict(still_moves=int((moves > 1e-3).sum()), never_repeats=int(new.sum()), of_those_over_10_percent_apart=int((new & (spread > .1)).sum()),
                   middle_distance_apart=float(np.median(spread[new])) if new.any() else None,
                   worst_total=None if out == "passing" else float(seen[0]), lowest_value=float(seen[1]))


def main():
    jobs = [("", "first", .01), ("", "first", .02), ("", "second", .02)] + [(o, "first", .02) for o in ("passing", "hump", "late", "gate")] + [("gate", "second", .02)]
    with ProcessPoolExecutor(4) as ex: got = {a: (new, r) for a, new, r in ex.map(job, jobs)}
    A, B = (got["", s, .02][1] for s in STARTS); base = A["never_repeats"]
    out = {f"{('without ' + a[0]) if a[0] else 'all together'}, {a[1]}, step {a[2]}": r for a, (_, r) in got.items()}
    out["same_verdict_at_half_step"] = int((got["", "first", .02][0] == got["", "first", .01][0]).sum())
    out["never_repeats_from_both_starts"] = int((got["", "first", .02][0] & got["", "second", .02][0]).sum())
    out["verdict"] = {"1_totals_to_zero": all(r["worst_total"] < 1e-9 and r["lowest_value"] >= 0 for r in (A, B)),
                      "2_lasts": all(r["still_moves"] >= 150 for r in (A, B)), "3_new": all(r["never_repeats"] >= 60 for r in (A, B)),
                      "4_three_stay_three": all(r["of_those_over_10_percent_apart"] >= .9*max(1, r["never_repeats"]) for r in (A, B)),
                      **{f"5_{o}_earns_it": base - got[o, "first", .02][1]["never_repeats"] >= 15 for o in ("passing", "hump", "late", "gate")}}
    (HERE/"together.json").write_text(json.dumps(out, indent=1) + "\n")
    for k, v in out.items(): print(k, json.dumps(v))


if __name__ == "__main__":
    main()
