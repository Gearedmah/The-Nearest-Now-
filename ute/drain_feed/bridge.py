#!/usr/bin/env python3
"""Energy goes forward, only news comes back, and the news sets the gate. See BRIDGE_PREDICTIONS.md.

    python3 bridge.py       # about a minute on 4 cores; writes bridge.json
"""
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

N, DT, CUT = 300, .02, .003
STARTS = {"first": (.6, .3, .1), "second": (.05, .15, .8)}


def settings():
    q = np.random.default_rng(3535); u = q.uniform
    return dict(T=u(.5, 30, N), n=u(2, 20, N), w=u(.1, .6, N), k=u(.05, .5, (3, N)))


def sent(x, news, v, dnews, k, w, n):
    """What each corner sends forward, and its small change. news[i] = what the next one holds."""
    y = np.maximum(news, 0)/w; p = y**n; g = 1/(1 + p)
    return k*x*g, k*(v*g - x*g*g*n*p/np.maximum(y, 1e-12)*dnews/w)


def run(x0, T, slow, n, w, k, settle=500, span=2000, dt=DT):
    """What leaves in a step arrives, unchanged, T later: so the total can only be kept."""
    m = len(T); ix = np.arange(m); lag = np.round(T/dt).astype(int); lat = lag if slow else 0*lag; B = lag.max() + 2
    x = np.repeat(np.array(x0, float)[:, None], m, 1); r = np.random.default_rng(0); v = r.normal(size=x.shape)
    X, V = np.repeat(x[None], B, 0), np.repeat(v[None], B, 0); nxt, prv = [1, 2, 0], [2, 0, 1]
    f, _ = sent(x, x[nxt], v, v[nxt], k, w, n); Q, D = np.repeat(dt*f[None], B, 0), np.zeros((B, 3, m))
    start = x.sum(0) + lag*dt*f.sum(0); s = np.zeros(m); N0, M = round(settle/dt), round((settle + span)/dt); half = s; keep = []; worst = 0.
    here = lat == 0
    for i in range(M):
        X[i % B], V[i % B] = x, v
        if i >= N0 and i % 25 == 0: keep.append(x.copy())
        a, da = X[(i - lat) % B, :, ix].T, V[(i - lat) % B, :, ix].T
        f, df = sent(x, a[nxt], v, da[nxt], k, w, n)
        arr, darr = Q[(i - lag) % B, :, ix].T, D[(i - lag) % B, :, ix].T     # lag >= 1, or replaced below
        z = lag == 0
        arr, darr = np.where(z, dt*f, arr), np.where(z, dt*df, darr)
        xp, vp = x + arr[prv] - dt*f, v + darr[prv] - dt*df
        b, db = X[(i + 1 - lat) % B, :, ix].T, V[(i + 1 - lat) % B, :, ix].T
        b, db = np.where(here, xp, b), np.where(here, vp, db)
        f2, df2 = sent(xp, b[nxt], vp, db[nxt], k, w, n); q, dq = dt/2*(f + f2), dt/2*(df + df2)
        arr, darr = np.where(z, q, arr), np.where(z, dq, darr)
        x, v = x + arr[prv] - q, v + darr[prv] - dq; Q[i % B], D[i % B] = q, dq
        if i % 200 == 199:
            L = np.sqrt((v**2).sum(0) + (V[::10]**2).sum(1).mean(0)); v = v/L; V /= L; D /= L
            if i >= N0: s = s + np.log(L)
            if i < (N0 + M)//2: half = s
        if i % 5000 == 4999:
            way = np.array([Q[(i - np.arange(l)) % B, :, j].sum() for j, l in enumerate(lag)]); worst = max(worst, np.abs(1 - (x.sum(0) + way)/start).max())
    return np.array(keep), half*2/span, (s - half)*2/span, worst


def job(a):
    kind, start = a; s = settings()
    X, h1, h2, worst = run(STARTS[start], s["T"]*(kind != "no_delay"), kind == "slow_news", s["n"], s["w"], s["k"])
    move = np.ptp(X[-600:], axis=0).max(0) > 1e-3; new = move & (h1 > CUT) & (h2 > CUT)
    apart = np.array([m and np.corrcoef(X[:, :, j].T)[np.triu_indices(3, 1)].min() < .9 for j, m in enumerate(move)])
    return a, dict(worst_ledger_error=float(worst), keeps_moving=int(move.sum()), three_stay_three=int(apart.sum()), never_repeats=int(new.sum()),
                   largest_exponent=float(np.minimum(h1, h2).max()), lowest_held=float(X.min()))


def main():
    jobs = [(k, s) for k in ("bridge", "slow_news") for s in STARTS] + [("no_delay", "first")]
    with ProcessPoolExecutor(4) as ex: got = dict(ex.map(job, jobs))
    B, S = ([got[k, s] for s in STARTS] for k in ("bridge", "slow_news")); out = {", ".join(k): r for k, r in got.items()}
    out["verdict"] = {"1_totals_to_zero": all(b["worst_ledger_error"] < 1e-9 for b in B), "2_keeps_moving": all(b["keeps_moving"] >= 150 for b in B),
                      "3_three_stay_three": all(b["three_stay_three"] >= max(1, b["keeps_moving"]/2) for b in B),
                      "4_something_new": all(b["never_repeats"] >= 30 for b in B),
                      "5_bridge_earns_it": all(b["never_repeats"] >= c["never_repeats"] + 15 for b, c in zip(B, S))}
    (Path(__file__).parent/"bridge.json").write_text(json.dumps(out, indent=1) + "\n")
    for k, v in out.items(): print(k, json.dumps(v))


if __name__ == "__main__":
    main()
