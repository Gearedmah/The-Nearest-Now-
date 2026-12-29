#!/usr/bin/env python3
"""Call each setting before running it, then run it. See FORETELL_PREDICTIONS.md.

    python3 foretell.py       # about a minute on 4 cores; writes foretell.json
"""
import json
from concurrent.futures import ProcessPoolExecutor

import numpy as np

import together as G
import triangle as T
from held_note import CUT, HERE
from turn_back import balance, turn_back

N, CUTOFF = 300, 1.5


def settings(where):
    if where == "fresh":
        u = np.random.default_rng(7001).uniform
        return dict(g=u(.05, .5, (3, N)), T=u(.5, 30, N), n=u(2, 10, N), m=u(2, 10, N), E=np.exp(u(np.log(5), np.log(40), N)), w=u(2, 4, N))
    u = np.random.default_rng(7002).uniform
    return dict(g=u(.02, .8, (3, N)), T=u(30, 60, N), n=u(10, 16, N), m=u(2, 16, N), E=np.exp(u(np.log(3), np.log(100), N)), w=u(1.2, 6, N))


def number(s, c=None):
    late = s["T"]*np.exp(np.log(s["g"]).mean(0)); return np.abs(turn_back(s, c)[0])*late/(1 + late)


def part(a):
    where, ix = a; s = {k: v[..., ix] for k, v in settings(where).items()}; x = number(s, balance(s))
    c = np.repeat(np.array(G.STARTS["first"])[:, None], len(ix), 1)
    _, h1, h2, moves, big, _ = T.run(G.rule(s), np.concatenate([c, (s["E"] - c.sum(0))[None]]), s["T"], .02)
    return x, (h1 > CUT) & (h2 > CUT) & (big < 1e3), moves > 1e-3


def sorts(x, new):
    ok = np.isfinite(x); a, b = x[ok & new], x[ok & ~new]
    return float((a[:, None] > b).mean() + .5*(a[:, None] == b).mean())


def main():
    jobs = [(w, ix) for w in ("fresh", "outside") for ix in np.array_split(np.arange(N), 4)]
    with ProcessPoolExecutor(4) as ex: got = list(ex.map(part, jobs))
    out = {}
    for i, w in enumerate(("fresh", "outside")):
        x, new, moves = (np.concatenate([r[k] for r in got[4*i:4*i + 4]]) for k in range(3)); call = x > CUTOFF; ok = np.isfinite(x)
        bands = [(0, .5), (.5, 1), (1, 1.5), (1.5, 2), (2, 2.5), (2.5, 3), (3, 99)]
        out[w] = dict(no_balance_found=int((~ok).sum()), never_repeats=int(new.sum()), still_moves=int(moves.sum()), right=int(((call == new) & ok).sum()),
                      called_new=int(call.sum()), called_new_and_was=int((call & new).sum()), sorts=sorts(x, new), n_alone_sorts=sorts(settings(w)["n"], new),
                      under_1=int((x <= 1).sum()), under_1_never_repeats=int(((x <= 1) & new).sum()), sorts_moving_from_still=sorts(x, moves),
                      by_number={f"{a}-{b}": f"{int((new & (x > a) & (x <= b)).sum())}/{int(((x > a) & (x <= b)).sum())}" for a, b in bands})
    f, o = out["fresh"], out["outside"]
    out["verdict"] = {"1_right_80_percent": f["right"] >= .8*N, "2_sorts": f["sorts"] >= .85, "3_beats_n": f["sorts"] >= f["n_alone_sorts"] + .05,
                      "4_quiet_under_1": f["under_1_never_repeats"] <= .05*f["under_1"], "5_holds_outside": o["sorts"] >= .75}
    (HERE/"foretell.json").write_text(json.dumps(out, indent=1) + "\n"); print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
