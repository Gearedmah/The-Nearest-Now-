#!/usr/bin/env python3
"""The dot as a pivot: quark dot, moving head, quiet outside. See PIVOT_PREDICTIONS.md.

    python3 pivot.py       # a few minutes on 4 cores; writes pivot.json
"""
import json
from concurrent.futures import ProcessPoolExecutor

import numpy as np

import triangle as t
from fourth import DT, SETTLE, SPAN, recorded

N, SHARP = 300, 10
ROUND = np.exp(2j*np.pi*np.arange(3)/3)


def settings():
    q = np.random.default_rng(20261229); u = q.uniform
    return dict(g=u(.05, .5, N), T=u(.5, 30, N), n=u(2, 10, N), r=u(.05, .5, N), k=u(.05, .5, N), w=u(.1, .5, N), g3=u(.05, .5, (3, N)))


def pulls(kind, u, du, x, dx, w):
    """Pull on each corner at distance u from the dot (and its small change)."""
    if kind == "quark":
        a, W = np.abs(u), w**3; d = W + a**3
        return u**3/d, 3*u**2*W/d**2*du
    if kind == "even": return u, du
    a, da = SHARP*np.abs(x), SHARP*np.sign(x)*dx; e = np.exp(a - a.max(0)); s = e/e.sum(0)
    ds = s*(da - (s*da).sum(0))
    return 3*s*u, 3*(ds*u + s*du)


def rule(kind, g, n, r, k, w):
    """x = (WAS, IS, WILL_BE, dot). side = one side ago, spoke = one spoke ago."""
    def f(x, side, spoke, v, vside, vspoke):
        p, dp = t.S(side[[2, 0, 1]], vside[[2, 0, 1]], n); c, dc = p - g*x[:3], dp - g*v[:3]
        if kind == "ring": z = np.zeros_like(x[3:]); return np.concatenate([c, z]), np.concatenate([dc, z])
        a, da = pulls(kind, x[:3] - spoke[3], v[:3] - vspoke[3], x[:3], v[:3], w)
        b, db = pulls(kind, spoke[:3] - x[3], vspoke[:3] - v[3], spoke[:3], vspoke[:3], w)
        return np.concatenate([c - k*a, r*b.mean(0)[None]]), np.concatenate([dc - k*da, r*db.mean(0)[None]])
    return f


def look(x):
    c = x[:, :3]; swing = c.std(0); size = np.sqrt((swing**2).mean()) + 1e-300
    z = c@ROUND; step = np.angle(z[1:]*np.conj(z[:-1])); h = len(step)//2
    halves = step[:h].sum(), step[h:].sum(); net = step.sum(); one_way = abs(net)/(np.abs(step).sum() + 1e-300)
    head = np.abs(c).argmax(1); hop = np.diff(head) % 3; hop = hop[hop > 0]
    same = max((hop == 1).mean(), (hop == 2).mean()) if len(hop) else 0
    return dict(turns=bool(abs(net) >= 10*np.pi and one_way >= .5 and halves[0]*halves[1] > 0), still=bool(x[:, 3].std() <= size/4),
                sweeps=bool(len(hop) >= 10 and same >= .75 and np.bincount(head, minlength=3).min() >= .15*len(head)),
                quiet=bool(c.sum(1).var() <= .25*(swing**2).sum()), backward=bool(net < 0))


def job(a):
    kind, corners, mode = a; s = settings()
    f = rule(kind, s["g3"] if corners == "differ" else s["g"], s["n"], s["r"], s["k"], s["w"]); keep = []
    x0 = np.repeat(np.array(t.STARTS.get(mode, (.6, .3, 0, 0)), float)[:, None], N, 1)
    L, h1, h2, moves, big, _ = t.run(recorded(f, keep), x0, s["T"], DT, SETTLE, SPAN)
    X = np.array(keep); ok = np.isfinite(L) & (big < 1e3); m = ok & (moves > 1e-3); R = [look(X[:, :, j]) for j in np.flatnonzero(m)]
    A = {q: np.array([r[q] for r in R], bool) for q in ("turns", "still", "sweeps", "quiet", "backward")}
    count = lambda v: int(v.sum()); turn, still, sweep, quiet = (A[q] for q in ("turns", "still", "sweeps", "quiet"))
    return a, dict(keep_moving=count(m), rests=count(ok & ~m), runs_away=count(~ok), never_repeats=count(m & (h1 > t.CUT) & (h2 > t.CUT)),
                   turns=count(turn), turns_still=count(turn & still), sweeps=count(sweep), sweeps_still=count(sweep & still), dot_still=count(still),
                   quiet_when_turns_still=count(turn & still & quiet), quiet_when_sweeps_still=count(sweep & still & quiet),
                   quiet_when_turns=count(turn & quiet), quiet_when_not_turning=count(~turn & quiet), turns_backward=count(turn & A["backward"]))


def main():
    two = ("late", "other_start")
    jobs = [(k, c, m) for k in ("quark", "head", "ring") for c in ("alike", "differ") for m in two] + [("even", "alike", m) for m in two]
    with ProcessPoolExecutor(4) as ex: got = dict(ex.map(job, jobs))
    v = {}
    for name, kind, what in (("1_quark_dot", "quark", "turns"), ("2_moving_head", "head", "sweeps")):
        D, F, R = ([got[k, c, m] for m in two] for k, c in ((kind, "alike"), (kind, "differ"), ("ring", "alike")))
        good = what + "_still"
        v[name] = dict(a=all(d[good] >= 75 for d in D), b=all(d[what] >= r[what] + 30 for d, r in zip(D, R)),
                       c=all(f[good] >= d[good]/2 for d, f in zip(D, F)))
        v["3_quiet_outside, " + kind] = all(d[good] >= 20 and d["quiet_when_" + good] >= d[good]/2 for d in D)
    out = {", ".join(k): r for k, r in got.items()}; out["verdict"] = v
    (t.HERE/"pivot.json").write_text(json.dumps(out, indent=1) + "\n")
    cols = list(got[jobs[0]]); print("columns:", cols)
    for k, r in got.items(): print(f"{', '.join(k):28}", *(f"{r[c]:4}" for c in cols))
    print(json.dumps(v, indent=1))


if __name__ == "__main__":
    main()
