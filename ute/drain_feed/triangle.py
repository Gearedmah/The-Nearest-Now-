#!/usr/bin/env python3
"""WAS, IS, WILL BE as a triangle with I at the center. See TRIANGLE_PREDICTIONS.md.

    python3 triangle.py       # about two minutes on 4 cores; writes triangle.json
"""
import json
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from held_note import CUT, HERE

N = 300
SPOKE = 1/np.sqrt(3)  # corner to center, when a side is 1
STARTS = {"other_start": (1.7, -.5, .9, 0)}


def settings():
    q = np.random.default_rng(333)
    return dict(g=q.uniform(.05, .5, N), T=q.uniform(.5, 30, N), n=q.uniform(2, 10, N), r=q.uniform(.05, .5, N))


def S(x, dx, n):
    r = np.abs(x) + 1e-300; d = 1 + r**n
    return x/d, (1 + (1 - n)*r**n)/d**2*dx


def rule(version, g, n, r):
    """x = (WAS, IS, WILL_BE, I). side = x one side ago, spoke = x one spoke ago."""
    share = version == "all_only_share"
    def f(x, side, spoke, v, vside, vspoke):
        prev, dprev = side[[2, 0, 1]], vside[[2, 0, 1]]; I, dI = spoke[3], vspoke[3]
        if not share:
            prev, dprev = S(prev, dprev, n)
            if version != "center_only_shares": I, dI = S(I, dI, n)
        w = 0 if version == "ring_no_center" else .5
        gain = g if share else 1
        c = gain*((1 - w)*prev + w*I) - g*x[:3]; dc = gain*((1 - w)*dprev + w*dI) - g*v[:3]
        if version == "push_back": c = c - x[[1, 2, 0]]; dc = dc - v[[1, 2, 0]]
        return (np.concatenate([c, r*(spoke[:3].mean(0) - x[3])[None]]),
                np.concatenate([dc, r*(vspoke[:3].mean(0) - v[3])[None]]))
    return f


def run(f, x0, T, dt, settle=500, span=2000):
    """Heun steps with two delays, and a tiny difference v carried along."""
    n = x0.shape[1]; ix = np.arange(n); la, lb = (np.round(k*T/dt).astype(int) for k in (1, SPOKE))
    B = la.max() + 2; X = np.repeat(x0[None], B, 0); V = np.repeat(np.random.default_rng(0).normal(size=x0.shape)[None], B, 0)
    x, v = X[0].copy(), V[0].copy(); N0, M = round(settle/dt), round((settle + span)/dt)
    s = np.zeros(n); half = s.copy(); lo = np.full((3, n), np.inf); hi = -lo; spread = np.zeros(n); size = np.zeros(n)
    zero = la == 0
    def back(i, lag, xn, vn):
        j = (i - lag) % B; a, b = X[j, :, ix].T, V[j, :, ix].T
        return (np.where(zero, xn, a), np.where(zero, vn, b)) if zero.any() else (a, b)
    for i in range(M):
        X[i % B], V[i % B] = x, v
        (a, da), (b, db) = back(i, la, x, v), back(i, lb, x, v)
        k, dk = f(x, a, b, v, da, db); xp, vp = x + dt*k, v + dt*dk
        (a, da), (b, db) = back(i + 1, la, xp, vp), back(i + 1, lb, xp, vp)
        k2, dk2 = f(xp, a, b, vp, da, db)
        x, v = x + dt/2*(k + k2), v + dt/2*(dk + dk2)
        if i % 200 == 199:
            L = np.sqrt((v**2).sum(0) + (V[::10]**2).sum(1).mean(0)); v = v/L; V /= L
            if i >= N0: s += np.log(L)
            if i < (N0 + M)//2: half = s.copy()
        if i >= M - round(300/dt) and i % 5 == 0:
            c = x[:3]; lo = np.minimum(lo, c); hi = np.maximum(hi, c)
            spread += c.max(0) - c.min(0); size += np.abs(c).max(0)
    return s/span, half*2/span, (s - half)*2/span, (hi - lo).max(0), np.maximum(abs(hi), abs(lo)).max(0), spread/np.maximum(size, 1e-300)


def job(a):
    version, mode = a; s = settings()
    n = np.ones(N) if version == "levels_off" else s["n"]
    x0 = np.repeat(np.array(STARTS.get(mode, (.6, .3, 0, 0)), float)[:, None], N, 1)
    L, h1, h2, moves, big, spread = run(rule(version, s["g"], n, s["r"]), x0, s["T"]*(mode != "no_delay"),
                                        .01 if mode == "finer" else .02)
    away = ~np.isfinite(L) | ~(big < 1e3); new = ~away & (h1 > CUT) & (h2 > CUT)
    return version, mode, L, new, ~away & ~new & (moves < 1e-3), away, spread


MAIN = "triangle_with_I"


def main():
    jobs = [(MAIN, m) for m in ("finer", "late", "other_start", "no_delay")] + \
           [("ring_no_center", m) for m in ("late", "other_start", "no_delay")] + \
           [(v, "late") for v in ("center_only_shares", "all_only_share", "levels_off", "push_back")]
    with ProcessPoolExecutor(4) as ex:
        got = {(v, m): r for v, m, *r in ex.map(job, jobs)}
    out = {}
    for (v, m), (L, new, rest, away, spread) in got.items():
        out.setdefault(v, {})[m] = dict(never_repeats=int(new.sum()), of_those_corners_differ=int((new & (spread > .01)).sum()),
                                        rests=int(rest.sum()), runs_away=int(away.sum()),
                                        repeats_or_too_close=int((~new & ~rest & ~away).sum()),
                                        largest_exponent=float(L[~away].max()) if (~away).any() else None)
    A, B, F = (got[MAIN, m][1] for m in ("late", "other_start", "finer")); o, R = out[MAIN], out["ring_no_center"]
    T = settings()["T"]; two = ("late", "other_start")
    out["both_starts"] = int((A & B).sum()); out["also_with_finer_step"] = int((A & F).sum())
    out["ring_both_starts"] = int((got["ring_no_center", "late"][1] & got["ring_no_center", "other_start"][1]).sum())
    out["by_delay"] = {f"{a}-{a+10}": f"{int(A[(T>=a)&(T<a+10)].sum())}/{int(((T>=a)&(T<a+10)).sum())}" for a in (0, 10, 20)}
    out["verdict"] = {
        "1_at_least_30_each_start": all(o[m]["never_repeats"] >= 30 for m in two),
        "2_half_shared": bool((A & B).sum() >= A.sum()/2),
        "3_alive_not_away": all(o[m]["runs_away"] == 0 and o[m]["rests"] < 30 for m in two),
        "4_stops_without_delay": o["no_delay"]["never_repeats"] == 0,
        "5_three_stay_three": all(o[m]["of_those_corners_differ"] >= o[m]["never_repeats"]/2 for m in two),
        "6_center_earns_its_place": all(o[m]["never_repeats"] >= R[m]["never_repeats"] + 20 for m in two)}
    (HERE/"triangle.json").write_text(json.dumps(out, indent=1) + "\n"); print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
