"""Added after seeing the results (exploratory, no pass mark): the ring with its
sides at half strength and nothing in place of I. Was it I that calmed the
triangle, or only the weaker sides?   python3 triangle_half_ring.py"""
import json
from concurrent.futures import ProcessPoolExecutor

import numpy as np

import triangle as t


def job(mode):
    s = t.settings(); base = t.rule(t.MAIN, s["g"], s["n"], s["r"])
    def f(x, a, b, v, da, db):          # same rule, but what arrives from I is nothing
        b, db = b.copy(), db.copy(); b[3] = db[3] = 0
        return base(x, a, b, v, da, db)
    x0 = np.repeat(np.array(t.STARTS.get(mode, (.6, .3, 0, 0)), float)[:, None], t.N, 1)
    L, h1, h2, moves, big, spread = t.run(f, x0, s["T"], .02)
    new = np.isfinite(L) & (h1 > t.CUT) & (h2 > t.CUT)
    return mode, dict(never_repeats=int(new.sum()), of_those_corners_differ=int((new & (spread > .01)).sum()),
                      rests=int((~new & (moves < 1e-3)).sum()), runs_away=int((big > 1e3).sum()))


if __name__ == "__main__":
    with ProcessPoolExecutor(2) as ex: out = dict(ex.map(job, ("late", "other_start")))
    (t.HERE/"triangle_half_ring.json").write_text(json.dumps(out, indent=1) + "\n"); print(out)
