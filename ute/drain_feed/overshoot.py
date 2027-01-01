#!/usr/bin/env python3
"""Kicks that overshoot past even and then go quiet. See OVERSHOOT_PREDICTIONS.md.

    python3 overshoot.py     # about a minute on 2 cores; writes overshoot.json
"""
import json
from concurrent.futures import ProcessPoolExecutor

import numpy as np

import giving_hall as H
import rooms as R


def one(rate):
    return rate, H.run(R.settings(), kick=.01, over=.5, rate=rate)


def main():
    with ProcessPoolExecutor(2) as ex: got = dict(ex.map(one, (.2, .1)))
    def gaps(r):
        n, a, b = r["gaps"]; m = (r["kicked"] >= .01) & (n >= 3); mu = a[m]/n[m]; cv = np.sqrt(np.maximum(b[m]/n[m] - mu**2, 0))/mu; return mu, cv
    r = got[.2]; y = r["kicked"] >= .01; mu, cv = gaps(r); mu_half, _ = gaps(got[.1])
    out = dict(kicking=int(y.sum()), kick_share_median=float(np.median(r["kicked"][y])), interval=float(np.median(mu)), interval_half_rate=float(np.median(mu_half)),
               steady_share=float((cv < .2).mean()), interval_spread=[float(np.percentile(mu, q)) for q in (10, 50, 90)],
               even=int(r["even"].sum()), moving=int(r["moving"].sum()), good=int(r["good"].sum()), good_half_rate=int(got[.1]["good"].sum()))
    out["verdict"] = {"1_kicks_happen": out["kicking"] >= 50, "2_quiet_spells": out["kick_share_median"] < .5,
                      "3_step_of_its_own": abs(out["interval_half_rate"]/out["interval"] - 1) < .2, "4_steady": out["steady_share"] >= .5, "5_helps": out["good"] >= 131}
    (R.HERE/"overshoot.json").write_text(json.dumps(out, indent=1) + "\n"); print(json.dumps(out))


if __name__ == "__main__":
    main()
