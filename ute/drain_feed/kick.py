#!/usr/bin/env python3
"""Rooms that time their own kicks, on the giving hallway. See KICK_PREDICTIONS.md.

    python3 kick.py     # under a minute on 2 cores; writes kick.json
"""
import json
from concurrent.futures import ProcessPoolExecutor

import giving_hall as H
import rooms as R

D = [.01, .03]


def one(d):
    r = H.run(R.settings(), kick=d)
    return d, dict(even=int(r["even"].sum()), moving=int(r["moving"].sum()), good=int(r["good"].sum()), kicking=int((r["kicked"] >= .01).sum()), kick_share_mean=float(r["kicked"].mean()))


def main():
    with ProcessPoolExecutor(2) as ex: got = dict(ex.map(one, D))
    out = dict(by_d={str(d): v for d, v in got.items()}, fair_good=116, random_burst_good=224)
    out["verdict"] = {"1_kicks_happen": any(got[d]["kicking"] >= 50 for d in D), "2_inside_helps": any(got[d]["good"] >= 131 for d in D), "3_as_well_as_outside": any(got[d]["good"] >= 209 for d in D)}
    (R.HERE/"kick.json").write_text(json.dumps(out, indent=1) + "\n"); print(json.dumps(out))


if __name__ == "__main__":
    main()
