#!/usr/bin/env python3
"""Two bits of light trading places through a mirror. See SWAP_PREDICTIONS.md.

    python3 swap.py       # under a minute; writes swap.json
"""
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

N, CAP, SMALL = 300, 20000, .01


def settings():
    q = np.random.default_rng(1229)
    return [dict(c=float(np.exp(q.uniform(np.log(1/137), np.log(.5)))), tug=(1., float(q.uniform(.3, 3))),
                 share=float(q.uniform(.2, .8)), at=q.uniform(0, 1, 2).tolist()) for _ in range(N)]


def life(c, tug, share, at, swap=True, passed=True, cap=CAP):
    """left[i] = flight still to go before bit i hits (a full flight is 2e). Exact, crossing by crossing."""
    e = [share, 1 - share]; left = [2*e[i]*(1 - at[i]) for i in (0, 1)]; side = [0, 1]; toll = 0.; time = 0.; order = []; worst = 0.
    while len(order) < cap:
        wait = [left[i]/tug[side[i]] for i in (0, 1)]; i = int(wait[1] < wait[0]); j = 1 - i; dt = wait[i]
        left[j] = max(0., left[j] - dt*tug[side[j]]); time += dt; pay = c*e[i]; e[i] -= pay
        if passed:
            if left[j] > e[j]: left[j] += 2*pay   # still on the way out, so it now goes further
            e[j] += pay
        else: toll += pay
        left[i] = 2*e[i]
        if swap: side = [1 - side[0], 1 - side[1]]
        order.append(i); worst = max(worst, abs(1 - e[0] - e[1] - toll))
        if min(e) < SMALL: break
    return len(order), order, worst, time


def repeats(order, longest=1000):
    o = np.array(order); return next((p for p in range(1, longest + 1) if (o[p:] == o[:-p]).all()), 0)


def job(s):
    r = {}
    for how in ("lost", "passed"):
        for kind in ("swap", "mirror"):
            n, order, worst, time = life(**s, swap=kind == "swap", passed=how == "passed")
            r[how, kind] = n, worst, time, repeats(order[5000:10000]) if n >= 10000 else None
    return r


def main():
    S = settings()
    with ProcessPoolExecutor(4) as ex: R = list(ex.map(job, S, chunksize=10))
    L = {k: np.array([r[k][0] for r in R]) for k in R[0]}; worst = max(r[k][1] for r in R for k in r); out = {}
    for k in L:
        p = [r[k][3] for r in R if r[k][3] is not None]
        out[", ".join(k)] = dict(life_middle_and_quarters=np.percentile(L[k], [50, 25, 75]).tolist(), past_5000=int((L[k] > 5000).sum()),
                                 still_going_at_cap=int((L[k] >= CAP).sum()), settle_into_a_pattern=sum(x > 0 for x in p), no_pattern_found=sum(x == 0 for x in p),
                                 pattern_lengths_middle=float(np.median([x for x in p if x])) if any(p) else None)
    longer = {h: int((L[h, "swap"] >= 1.1*L[h, "mirror"]).sum()) for h in ("lost", "passed")}
    shorter = {h: int((L[h, "mirror"] >= 1.1*L[h, "swap"]).sum()) for h in ("lost", "passed")}
    out |= dict(worst_ledger_error=worst, swap_lives_longer=longer, mirror_lives_longer=shorter, exact_tolls={})
    for name, c in (("1/2", .5), ("1/137", 1/137)):
        out["exact_tolls"][name] = {f"{h}, {k}": float(np.median([life(**(s | dict(c=c)), swap=k == "swap", passed=h == "passed")[0] for s in S[:60]]))
                                    for h in ("lost", "passed") for k in ("swap", "mirror")}
    P = out["passed, swap"]
    out["verdict"] = {"1_totals_to_zero": worst < 1e-9, "2_not_a_reflection": {h: longer[h] >= N/2 for h in longer},
                      "3_keeps_going": P["past_5000"] >= N/2, "4_something_new": P["no_pattern_found"] >= 30}
    (Path(__file__).parent/"swap.json").write_text(json.dumps(out, indent=1) + "\n"); print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
