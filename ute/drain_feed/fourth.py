#!/usr/bin/env python3
"""Is I a fourth emerging state? Two tests. See FOURTH_PREDICTIONS.md.

    python3 fourth.py       # a few minutes on 4 cores; writes fourth.json
"""
import json
from concurrent.futures import ProcessPoolExecutor
from itertools import combinations_with_replacement

import numpy as np
from scipy.spatial import cKDTree

import triangle as t

STEP, SETTLE, SPAN, DT = .5, 500, 2000, .02


def left_over(X, y):
    """Share of y's variance not explained by X, on the unseen last third."""
    cut = len(X)*2//3; m, s = X[:cut].mean(0), X[:cut].std(0) + 1e-12; X = (X - m)/s
    var = y[cut:].var(0).mean() + 1e-300; best = np.inf
    deg = 3 if X.shape[1] <= 4 else 2
    P = np.column_stack([np.ones(len(X))] + [X[:, c].prod(1) for d in range(1, deg + 1)
                        for c in map(list, combinations_with_replacement(range(X.shape[1]), d))])
    A = P[:cut]; w = np.linalg.solve(A.T@A + 1e-6*cut*np.eye(P.shape[1]), A.T@y[:cut])
    lo, hi = y[:cut].min(0), y[:cut].max(0)
    for guess in (np.clip(P[cut:]@w, lo, hi), y[:cut][cKDTree(X[:cut]).query(X[cut:], 10)[1]].mean(1)):
        best = min(best, float(((guess - y[cut:])**2).mean()/var))
    return best


def slid(c, q):
    k = len(c); return np.column_stack([c[:, 0]] + [np.roll(c[:, j], q.integers(k//20, k - k//20)) for j in (1, 2)])


def own_past(x, T):
    lags = np.unique(np.round(np.linspace(0, 3.5*T, 15)/STEP).astype(int)); h = max(1, round(T/2/STEP)); a = lags[-1]
    return left_over(np.column_stack([x[a-l:len(x)-h-l] for l in lags]), x[a+h:, None])


def test1(x, T):
    q = np.random.default_rng(5); c = x[:, :3]; mean = c.mean(1)
    ratio = mean.var()/np.median([slid(c, q).mean(1).var() for _ in range(200)])
    whole, parts = own_past(mean, T), [own_past(c[:, j], T) for j in range(3)]
    def match(a, b, l): return np.corrcoef(a[:len(a)-l], b[l:])[0, 1]
    turn = np.mean([max(match(c[:, j], c[:, (j+1) % 3], l) for l in range(0, round(1.5*T/STEP) + 1)) for j in range(3)])
    return dict(m1=bool(ratio >= 1.5), m2=bool(whole < min(parts)), ratio=float(ratio), average_left=whole,
                best_corner_left=min(parts), match_unslid=float(np.mean([match(c[:, j], c[:, (j+1) % 3], 0) for j in range(3)])),
                match_when_slid=float(turn))


def test2(x, T):
    c, I = x[:, :3], x[:, 3:]; h = max(1, round(T/STEP)); b = max(1, round(t.SPOKE*T/STEP))
    unexplained = left_over(c, I); now, then, old = c[b:-h], c[b+h:], c.mean(1)[:-h-b, None]; y = then/then.std(0)
    e3, e4, em = (np.sqrt(left_over(X, y)) for X in (now, np.column_stack([now, I[b:-h]]), np.column_stack([now, old])))
    worst = np.corrcoef(c.T)[np.triu_indices(3, 1)].min()
    spread = np.ptp(c, axis=1).sum()/np.abs(c).max(1).sum()
    corner = np.mean([left_over(np.delete(x, j, 1), x[:, j:j+1]) for j in range(3)])
    return dict(m1=bool(unexplained >= .25), m2=bool(e4 <= .9*e3), m3=bool(worst >= .8 and spread > .01 and np.ptp(c[-600:], axis=0).max() > 1e-3),
                I_unexplained=unexplained, gain_from_I=float(1 - e4/e3), gain_from_old_average=float(1 - em/e3),
                worst_match=float(worst), spread=float(spread), corner_unexplained=float(corner))


def recorded(f, keep):
    """Same rule; also notes down x every STEP. run() asks twice a step; the first is the true x."""
    n = [0]; every, start = round(STEP/DT), round(SETTLE/DT)
    def g(x, *rest):
        i, second = divmod(n[0], 2); n[0] += 1
        if not second and i >= start and i % every == 0: keep.append(x.copy())
        return f(x, *rest)
    return g


def job(a):
    test, mode = a; s = t.settings(); g = s["g"]; version = t.MAIN
    if test == "2_center_corners_differ": g = np.random.default_rng(4).uniform(.05, .5, (3, t.N))
    if test == "1_no_center": version = "ring_no_center"
    f = base = t.rule(version, g, s["n"], s["r"])
    if test == "1_no_center_half_strength":
        def f(x, a, b, v, da, db):
            b, db = b.copy(), db.copy(); b[3] = db[3] = 0
            return base(x, a, b, v, da, db)
    x0 = np.repeat(np.array(t.STARTS.get(mode, (.6, .3, 0, 0)), float)[:, None], t.N, 1); keep = []
    L, h1, h2, moves, big, _ = t.run(recorded(f, keep), x0, s["T"], DT, SETTLE, SPAN)
    X = np.array(keep); new = np.isfinite(L) & (h1 > t.CUT) & (h2 > t.CUT) & (big < 1e3)
    rows = [(test2 if test[0] == "2" else test1)(X[:, :, k], s["T"][k]) for k in np.flatnonzero(new)]
    out = dict(never_repeats=int(new.sum()), rests=int((~new & (moves < 1e-3)).sum()), runs_away=int((~(big < 1e3)).sum()))
    marks = [m for m in ("m1", "m2", "m3") if rows and m in rows[0]]
    out.update({m: sum(r[m] for r in rows) for m in marks}); out["all_marks"] = sum(all(r[m] for m in marks) for r in rows)
    if rows: out["middle_and_quarters"] = {k: np.round(np.percentile([r[k] for r in rows], [50, 25, 75]), 3).tolist() for k in rows[0] if k not in marks}
    return test, mode, out


def main():
    jobs = [(a, m) for a in ("1_no_center", "2_center_corners_differ") for m in ("late", "other_start")] + [("1_no_center_half_strength", "late")]
    out = {}
    with ProcessPoolExecutor(4) as ex:
        for a, m, r in ex.map(job, jobs): out.setdefault(a, {})[m] = r
    out["verdict"] = {k: all(r["never_repeats"] >= 20 and r["all_marks"] >= r["never_repeats"]/2 for r in out[k].values())
                      for k in ("1_no_center", "2_center_corners_differ")}
    (t.HERE/"fourth.json").write_text(json.dumps(out, indent=1) + "\n"); print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
