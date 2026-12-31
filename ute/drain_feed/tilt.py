#!/usr/bin/env python3
"""The giving hallway with a small steady unfairness. See TILT_PREDICTIONS.md.

    python3 tilt.py     # about a minute on 4 cores; writes tilt.json
"""
import json
from concurrent.futures import ProcessPoolExecutor

import numpy as np

import giving_hall as H
import rooms as R

TILTS = [.001, .003, .01, .03, .1]


def one(t):
    r = H.run(R.settings(), tilt=t); return t, dict(even=int(r["even"].sum()), moving=int(r["moving"].sum()), good=int(r["good"].sum()))


def main():
    with ProcessPoolExecutor(4) as ex: got = dict(ex.map(one, TILTS))
    stir = [t for t in TILTS if got[t]["moving"] >= 141]; best = max(TILTS, key=lambda t: got[t]["good"])
    out = dict(by_tilt={str(t): v for t, v in got.items()}, best_tilt=best)
    out["verdict"] = {"1_stirs": bool(stir), "2_stays_even": any(got[t]["even"] >= 250 for t in stir), "3_good_rises": got[best]["good"] >= 141, "4_too_much_breaks": got[.1]["even"] < 150}
    (R.HERE/"tilt.json").write_text(json.dumps(out, indent=1) + "\n"); print(json.dumps(out))


if __name__ == "__main__":
    main()
