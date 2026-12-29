#!/usr/bin/env python3
"""WAS is simply what IS used to be. See WAS_IS_PREDICTIONS.md.

    python3 was_is.py       # a minute or two on 4 cores; writes was_is.json
"""
import json
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from held_note import CUT, HERE, run

N = 300


def settings():
    q = np.random.default_rng(29)
    return dict(g=q.uniform(.05, .5, N), T=q.uniform(.5, 30, N), n=q.uniform(2, 10, N))


def triad(g, n, will_be=1.0):
    """x = (IS, WILL_BE); xl = the same, T ago, so xl[0] is WAS. n = 0 means plain."""
    def rhs(x, xl, v, vl):
        h, b = x; a = xl[0]; r = np.abs(a) + 1e-300; d = np.where(n > 0, 1 + r**n, 1)
        s, ds = a/d, np.where(n > 0, (1 + (1 - n)*r**n)/d**2, 1)*vl[0]
        return (np.stack([s - will_be*b - g*h, will_be*(h - s)]),
                np.stack([ds - will_be*v[1] - g*v[0], will_be*(v[0] - ds)]))
    return rhs


def job(a):
    version, mode = a; s = settings()
    n = {"plain": 0*s["n"], "levels_off": 0*s["n"] + 1}.get(version, s["n"])
    x0 = np.zeros((2, N)); x0[0] = 1.7 if mode == "other_start" else .6
    L, h1, h2, lo, hi, _ = run(triad(s["g"], n, version != "overload_no_will_be"), x0,
                               s["T"]*(mode != "no_delay"), .01 if mode == "finer" else .02, 500, 2000)
    away = ~np.isfinite(L) | ~(hi < 1e3) | ((version == "plain") & (L > CUT))
    new = ~away & (h1 > CUT) & (h2 > CUT); rest = ~away & ~new & (hi - lo < 1e-3)
    return version, mode, L, new, rest, away


def main():
    jobs = [("overload", m) for m in ("finer", "late", "other_start", "no_delay")] + \
           [(v, m) for v in ("overload_no_will_be", "levels_off", "plain") for m in ("late", "other_start", "no_delay")]
    with ProcessPoolExecutor(4) as ex:
        got = {(v, m): r for v, m, *r in ex.map(job, jobs)}
    out = {}
    for (v, m), (L, new, rest, away) in got.items():
        out.setdefault(v, {})[m] = dict(never_repeats=int(new.sum()), rests=int(rest.sum()), runs_away=int(away.sum()),
                                        repeats_or_too_close=int((~new & ~rest & ~away).sum()),
                                        largest_exponent=float(L[~away].max()) if (~away).any() else None)
    A, B, F = (got["overload", m][1] for m in ("late", "other_start", "finer"))
    o = out["overload"]; T = settings()["T"]
    out["overload_both_starts"] = int((A & B).sum()); out["overload_late_and_finer"] = int((A & F).sum())
    out["overload_by_delay"] = {f"{a}-{a+10}": f"{int(A[(T>=a)&(T<a+10)].sum())}/{int(((T>=a)&(T<a+10)).sum())}" for a in (0, 10, 20)}
    late = [o["late"], o["other_start"]]
    out["verdict"] = {
        "1_at_least_30": o["late"]["never_repeats"] >= 30,
        "2_both_starts": min(r["never_repeats"] for r in late) >= 30 and int((A & B).sum()) >= A.sum()/2,
        "3_alive_not_away": all(r["runs_away"] == 0 and r["rests"] < 30 for r in late),
        "4_stops_without_delay": o["no_delay"]["never_repeats"] == 0}
    (HERE/"was_is.json").write_text(json.dumps(out, indent=1, default=bool) + "\n"); print(json.dumps(out, indent=1, default=bool))


if __name__ == "__main__":
    main()
