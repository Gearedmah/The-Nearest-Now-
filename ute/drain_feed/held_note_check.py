#!/usr/bin/env python3
"""Follow-up after seeing held_note.json (exploratory): do the results last?
Also draws held_note.png."""
import json
from concurrent.futures import ProcessPoolExecutor

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from held_note import CUT, HERE, echo, job, late_return, run, settings


def confirm(part):  # the winners again: half the step, 1.5 times longer, later start
    idx = np.array(part); s = settings("C", 300, 7)
    L, a, b, *_ = run(echo(s["g"][idx], s["p"][idx], s["n"][idx]), np.full((1, len(idx)), .6 + 0j),
                      s["T"][idx], .01, 1500, 3000)
    return L, (a > CUT) & (b > CUT)


def breath(settle):  # case A: how much does the size still vary?
    s = settings("A", 300, 7); g, k, E, T = s["g"], s["k"], s["E"], s["T"]
    x0 = np.stack([np.log(E*.6), np.maximum(g/k + E*(1 + 2*g*T)*.4, .01)])
    e = np.exp(run(late_return(g, k), x0, T, .01, settle, 100, keep=100)[-1][:, 0].real/2)
    return (e.max(0) - e.min(0))/e.max(0)


if __name__ == "__main__":
    with ProcessPoolExecutor(4) as ex:
        first = ex.submit(job, ("C", "late", 7, 300)); br = [ex.submit(breath, t) for t in (700, 2200)]
        _, _, L, a, b, lo, hi = first.result(); N = (a > CUT) & (b > CUT); w = np.flatnonzero(N)
        c = list(ex.map(confirm, [p.tolist() for p in np.array_split(w, 4)]))
        b1, b2 = [f.result() for f in br]
    L2 = np.concatenate([x[0] for x in c]); ok = np.concatenate([x[1] for x in c])
    s = settings("C", 300, 7); push = s["p"]/s["g"]; best = w[ok][np.argmax(L2[ok])]
    tab = lambda v, e: {f"{x}-{y}": f"{int(N[(v>=x)&(v<y)].sum())}/{int(((v>=x)&(v<y)).sum())}" for x, y in zip(e, e[1:])}
    out = dict(winners=len(w), still_never_repeat=int(ok.sum()),
               exponents_of_those_that_dropped=[round(float(x), 5) for x in L2[~ok]],
               by_overload_sharpness=tab(s["n"], [2, 4, 6, 8, 10.01]), by_push_over_drain=tab(push, [1.5, 3, 5, 7, 10.01]),
               A_breathing_at_700=int((b1 > .01).sum()), A_breathing_at_2200=int((b2 > .01).sum()),
               A_median_swing_change_among_those=[float(np.median(b1[b1 > .01])), float(np.median(b2[b1 > .01]))],
               example={k: float(v[best]) for k, v in s.items()})
    (HERE/"held_note_check.json").write_text(json.dumps(out, indent=1) + "\n"); print(json.dumps(out, indent=1))

    g, p, n, T = (s[k][best:best+1] for k in "gpnT")
    three = [("Fed at once: one steady loop", echo(g, p, n), 0*T),
             ("Fed late, and a louder echo always feeds more: still one steady loop", echo(g, p, np.ones(1)), T),
             ("Fed late, and too loud loses its meaning: never the same twice", echo(g, p, n), T)]
    fig, axs = plt.subplots(3, 1, figsize=(9, 7), sharex=True, layout="constrained")
    for ax, (t, f, D) in zip(axs, three):
        y = run(f, np.full((1, 1), .6 + 0j), D, .01, 600, 250, keep=250)[-1][:, 0, 0].real
        ax.axhline(0, color="#999", lw=1); ax.plot(np.arange(len(y))*.01, y, color="#1b4fb0", lw=1.3)
        ax.set_title(t, loc="left", fontsize=12); ax.set_yticks([]); ax.set_ylim(-1.15*abs(y).max(), 1.15*abs(y).max())
        for q in ("top", "right", "left"): ax.spines[q].set_visible(False)
    axs[-1].set_xlabel("time"); fig.savefig(HERE/"held_note.png", dpi=150)
