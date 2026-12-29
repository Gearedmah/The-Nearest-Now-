#!/usr/bin/env python3
"""The dot as a hinge between two triangles. See HINGE_PREDICTIONS.md.

    python3 hinge.py       # a few minutes on 4 cores; writes hinge.json
"""
import json
from concurrent.futures import ProcessPoolExecutor

import numpy as np

import triangle as t
from fourth import DT, SETTLE, SPAN, recorded
from pivot import look, pulls

N = 300
STARTS = {"late": (.6, .3, 0, -.4, .5, .2, 0, 0), "other_start": (1.7, -.5, .9, .3, -1.2, .6, 0, 0)}
BEFORE = np.array([2, 0, 1, 5, 3, 4])  # who feeds whom, on each side


def settings():
    q = np.random.default_rng(20261230); u = q.uniform
    s = dict(T=u(.5, 30, N), n=u(2, 10, N), r=u(.05, .5, N), k=u(.05, .5, N), w=u(.1, .5, N))
    return s | dict(alike=np.repeat(u(.05, .5, (2, N)), 3, 0), differ=u(.05, .5, (6, N)))


def rule(linked, g, n, r, k, w, before=BEFORE):
    """x = (three corners, three corners, dot, second dot). Linked: one dot for all six."""
    mine = np.zeros(6, int) if linked else np.repeat([0, 1], 3)
    def f(x, side, spoke, v, vside, vspoke):
        p, dp = t.S(side[before], vside[before], n); c, dc = p - g*x[:6], dp - g*v[:6]; D, dD = x[6:], v[6:]
        a, da = pulls("quark", x[:6] - spoke[6:][mine], v[:6] - vspoke[6:][mine], None, None, w)
        b, db = pulls("quark", spoke[:6] - D[mine], vspoke[:6] - dD[mine], None, None, w)
        if linked: d, dd = (np.stack([y.mean(0), 0*y[0]]) for y in (b, db))
        else: d, dd = (np.stack([y[:3].mean(0), y[3:].mean(0)]) for y in (b, db))
        return np.concatenate([c - k*a, r*d]), np.concatenate([dc - k*da, r*dd])
    return f


def bumped(f, corner=3, size=1.):
    """Adds `size` to one corner, once, at time SETTLE."""
    n = [0]; at = round(SETTLE/DT)
    def g(x, *rest):
        i = n[0]//2; n[0] += 1; c, dc = f(x, *rest)
        if i == at: c = c.copy(); c[corner] += size/DT
        return c, dc
    return g


def walk(f, mode, T, span):
    keep = []; x0 = np.repeat(np.array(STARTS[mode])[:, None], len(T), 1)
    L, h1, h2, *_ = t.run(recorded(f, keep), x0, T, DT, SETTLE, span)
    return np.array(keep), np.isfinite(L) & (h1 > t.CUT) & (h2 > t.CUT)


def job(a):
    kind, corners, mode = a; s = settings(); T = s["T"]
    make = lambda: rule(kind == "hinge", s[corners], s["n"], s["r"], s["k"], s["w"])
    X, new = walk(make(), mode, T, SPAN); A, B = X[:, :3], X[:, 3:6]
    ok = np.isfinite(X).all((0, 1)) & (np.abs(X).max((0, 1)) < 1e3)
    move = ok & (np.ptp(A[-600:], axis=0).max(0) > 1e-3) & (np.ptp(B[-600:], axis=0).max(0) > 1e-3)
    sw = [np.sqrt(S.var(0).mean(0)) for S in (A, B)]; still = move & (X[:, 6].std(0) <= np.minimum(*sw)/4)
    step = np.array([m and np.abs(np.corrcoef(X[:, :6, j].T)[:3, 3:]).max() >= .9 for j, m in enumerate(move)])
    turn = np.array([m and all(look(np.column_stack([S[:, :, j], X[:, 6, j]]))["turns"] for S in (A, B)) for j, m in enumerate(move)])
    c = lambda v: int(v.sum())
    out = dict(both_move=c(move), breaks=c(~ok), never_repeats=c(new & ok), both_turn=c(turn), in_step=c(step))
    if kind == "hinge":
        Y, _ = walk(bumped(make()), mode, T, 200); far = np.zeros(N)
        for j in range(N):
            m = 1 + int(np.ceil(6*T[j]/.5)); far[j] = np.sqrt(((Y[:m, :3, j] - X[:m, :3, j])**2).mean())/(sw[0][j] + 1e-300)
        carry = move & (far >= .1)
        out |= dict(still=c(still), carries=c(carry), still_carries=c(still & carry), still_not_in_step=c(still & ~step),
                    hinge=c(still & carry & ~step), still_never_repeats=c(still & new), hinge_never_repeats=c(still & carry & ~step & new),
                    reach_when_still=np.round(np.percentile(far[still], [50, 25, 75]), 3).tolist(),
                    reach_when_not_still=np.round(np.percentile(far[move & ~still], [50, 25, 75]), 3).tolist())
    return a, out


def main():
    two = ("late", "other_start")
    jobs = [(k, c, m) for k, c in (("hinge", "alike"), ("hinge", "differ"), ("unlinked", "alike"), ("unlinked", "differ")) for m in two]
    with ProcessPoolExecutor(4) as ex: got = dict(ex.map(job, jobs))
    H, D, U = ([got[k, c, m] for m in two] for k, c in (("hinge", "alike"), ("hinge", "differ"), ("unlinked", "alike")))
    out = {", ".join(k): r for k, r in got.items()}
    out["verdict"] = {"1_pin_still": all(h["still"] >= 150 for h in H),
                      "2_room_for_new": all(h["never_repeats"] >= u["never_repeats"] + 15 for h, u in zip(H, U)),
                      "3_carries": all(h["still_carries"] >= h["still"]/2 for h in H),
                      "4_own_way": all(h["still_not_in_step"] >= h["still"]/2 for h in H),
                      "5_hinge": all(h["hinge"] >= 75 for h in H),
                      "6_unlike_corners": all(d["hinge"] >= h["hinge"]/2 for h, d in zip(H, D))}
    (t.HERE/"hinge.json").write_text(json.dumps(out, indent=1) + "\n")
    for k, v in out.items(): print(k, json.dumps(v))


if __name__ == "__main__":
    main()
