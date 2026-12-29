"""Added after seeing the results (exploratory, no mark): in every setting that keeps
moving, repeating or not, does I bring the three into one line?  python3 fourth_one_line.py"""
import json
from concurrent.futures import ProcessPoolExecutor

import numpy as np

import fourth as F
from triangle import HERE, MAIN, N, rule, run, settings, STARTS


def job(a):
    corners, mode = a; s = settings(); keep = []
    g = np.random.default_rng(4).uniform(.05, .5, (3, N)) if corners == "differ" else s["g"]
    x0 = np.repeat(np.array(STARTS.get(mode, (.6, .3, 0, 0)), float)[:, None], N, 1)
    moves = run(F.recorded(rule(MAIN, g, s["n"], s["r"]), keep), x0, s["T"], F.DT, F.SETTLE, F.SPAN)[3]
    X = np.array(keep); k = np.flatnonzero(moves > 1e-3)
    m = np.array([np.corrcoef(X[:, :3, j].T)[np.triu_indices(3, 1)].min() for j in k])
    return f"{corners}, {mode}", dict(keep_moving=len(k), all_pairs_match_08=int((m >= .8).sum()), all_pairs_match_099=int((m >= .99).sum()),
                                     middle_and_quarters=np.round(np.percentile(m, [50, 25, 75]), 2).tolist())


if __name__ == "__main__":
    with ProcessPoolExecutor(4) as ex: out = dict(ex.map(job, [(c, m) for c in ("alike", "differ") for m in ("late", "other_start")]))
    (HERE/"fourth_one_line.json").write_text(json.dumps(out, indent=1) + "\n"); print(json.dumps(out, indent=1))
