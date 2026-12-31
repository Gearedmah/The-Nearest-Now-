#!/usr/bin/env python3
"""What makes a setting kick on its own, on fresh settings. See WHO_KICKS_PREDICTIONS.md.

    python3 who_kicks.py     # about a minute on 2 cores; writes who_kicks.json
"""
import json
from concurrent.futures import ProcessPoolExecutor

import numpy as np

import giving_hall as H
import rooms as R


def score(x, y):
    """How well x sorts y (0.5 = not at all, 1 = perfectly), whichever way round."""
    o = np.argsort(np.argsort(x)); p, q = y.sum(), (~y).sum(); a = (o[y].sum() - p*(p - 1)/2)/(p*q); return float(max(a, 1 - a))


def one(L):
    r = H.run(R.settings(4243), kick=.01, kick_len=L); return L, r


def main():
    with ProcessPoolExecutor(2) as ex: got = dict(ex.map(one, (5., 3.)))
    s = R.settings(4243); r = got[5.]; y = r["kicked"] >= .01; k = s["k"]
    def gaps(r):
        n, a, b = r["gaps"]; m = (r["kicked"] >= .01) & (n >= 3); mu = a[m]/n[m]; cv = np.sqrt(np.maximum(b[m]/n[m] - mu**2, 0))/mu; return mu, cv
    mu5, cv5 = gaps(r); mu3, _ = gaps(got[3.])
    out = dict(kicking=int(y.sum()), rule_right=float(((k < .35) == y).mean()), score_k=score(k, y), score_k_over_E=score(k/s["E"], y),
               steady_share=float((cv5 < .2).mean()), interval_len5=float(np.median(mu5)), interval_len3=float(np.median(mu3)),
               kick_share_median=float(np.median(r["kicked"][y])), good=int(r["good"].sum()))
    out["verdict"] = {"1_k_decides": out["rule_right"] >= .8, "2_pair_beats_k": out["score_k_over_E"] >= out["score_k"] + .03,
                      "3_steady": out["steady_share"] >= .5, "4_step_is_their_own": abs(out["interval_len3"]/out["interval_len5"] - 1) < .2}
    (R.HERE/"who_kicks.json").write_text(json.dumps(out, indent=1) + "\n"); print(json.dumps(out))


if __name__ == "__main__":
    main()
