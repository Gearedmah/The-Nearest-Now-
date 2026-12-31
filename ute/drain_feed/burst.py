#!/usr/bin/env python3
"""The same unfairness as tilt.py, taken in bursts. See BURST_PREDICTIONS.md.

    python3 burst.py     # under a minute on 2 cores; writes burst.json
"""
import json
from concurrent.futures import ProcessPoolExecutor

import giving_hall as H
import rooms as R

STEADY = {.05: dict(moving=120, good=116), .15: dict(moving=123, good=115)}


def one(f):
    r = H.run(R.settings(), burst=f); return f, dict(even=int(r["even"].sum()), moving=int(r["moving"].sum()), good=int(r["good"].sum()))


def main():
    with ProcessPoolExecutor(2) as ex: got = dict(ex.map(one, STEADY))
    out = dict(by_share_on={str(f): v for f, v in got.items()}, steady=STEADY)
    out["verdict"] = {"1_bursts_stir": all(got[f]["moving"] >= STEADY[f]["moving"] + 15 for f in STEADY),
                      "2_good_rises": any(got[f]["good"] >= STEADY[f]["good"] + 15 for f in STEADY), "3_still_even": got[.05]["even"] >= 250}
    (R.HERE/"burst.json").write_text(json.dumps(out, indent=1) + "\n"); print(json.dumps(out))


if __name__ == "__main__":
    main()
