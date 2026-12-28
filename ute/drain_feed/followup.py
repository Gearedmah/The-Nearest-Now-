#!/usr/bin/env python3
"""Follow-up, planned AFTER seeing run.py's results (so: exploratory).
1. Is the one never-repeating setting real? Four times longer, and with parts removed.
2. What did the others do: rest or loop?   3. Does a stronger feed change it?
"""
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from run import CUT, draw, lyap

HERE = Path(__file__).parent


def kinds(L, H):
    ok = np.isfinite(L); new = ok & (L > CUT) & (H > CUT); rest = ok & (L < -.005)
    return dict(settings=len(L), never_repeats=int(new.sum()), rests=int(rest.sum()),
                loops_or_too_close_to_call=int((ok & ~new & ~rest).sum()), ran_away=int((~ok).sum()),
                largest_exponent=float(L[ok].max()))


def scan(a):
    push, even, seed = a
    p = draw(300, seed)
    L, H, _ = lyap(p["M"], p["g"] if even else p["gu"], p["F"]*push, p["x0"],
                   dt=.005/max(1, push/2), settle=80, T=160 if push > 2 else 300)
    return f"push_x{push}_{'even' if even else 'uneven'}_drain", kinds(L, H)


def find(_):
    p = draw(400, 1); L, H, _ = lyap(p["M"], p["gu"], p["F"], p["x0"])
    i = int(np.argmax(L)); q = {k: v[i:i+1] for k, v in p.items()}
    # rows: whole, whole from another start, even drain, no feed, no steering, no drain
    M = np.repeat(q["M"], 6, 0); g = np.repeat(q["gu"], 6, 0); F = np.repeat(q["F"], 6, 0)
    x = np.repeat(q["x0"], 6, 0); x[1] += .5
    g[2] = q["g"][0]; F[3] = 0; M[4] = 0; g[5] = 0
    l, _, z = lyap(M, g, F, x, T=1200)
    names = ["whole", "other_start", "even_drain", "no_feed", "no_steering", "no_drain"]
    return kinds(L, H), dict(index=i, exponents_x4_longer={n: (float(v) if np.isfinite(v) else "ran away") for n, v in zip(names, l)},
                             M=q["M"][0].tolist(), drain=q["gu"][0].tolist(), feed=q["F"][0].tolist(), start=q["x0"][0].tolist())


if __name__ == "__main__":
    with ProcessPoolExecutor(4) as ex:
        a = ex.submit(find, 0)
        s = dict(ex.map(scan, [(4, False, 2), (4, True, 2), (1, False, 3)]))
        base, one = a.result()
    out = {"first_400_sorted": base, "the_one": one, **s}
    (HERE/"followup.json").write_text(json.dumps(out, indent=1) + "\n"); print(json.dumps(out, indent=1))
