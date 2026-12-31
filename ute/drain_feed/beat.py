#!/usr/bin/env python3
"""The bursts of burst.py on a regular beat. See BEAT_PREDICTIONS.md.

    python3 beat.py     # under a minute on 2 cores; writes beat.json
"""
import json
from concurrent.futures import ProcessPoolExecutor

import giving_hall as H
import rooms as R

RANDOM = {.05: dict(moving=228, good=224), .15: dict(moving=240, good=225)}


def one(f):
    r = H.run(R.settings(), burst=f, beat=True); return f, dict(even=int(r["even"].sum()), moving=int(r["moving"].sum()), good=int(r["good"].sum()))


def main():
    with ProcessPoolExecutor(2) as ex: got = dict(ex.map(one, RANDOM))
    out = dict(by_share_on={str(f): v for f, v in got.items()}, random=RANDOM)
    out["verdict"] = {"1_beat_stirs_as_well": all(got[f]["moving"] >= RANDOM[f]["moving"] - 15 for f in RANDOM),
                      "2_beat_does_better": any(got[f]["good"] >= RANDOM[f]["good"] + 15 for f in RANDOM), "3_still_even": got[.05]["even"] >= 250}
    (R.HERE/"beat.json").write_text(json.dumps(out, indent=1) + "\n"); print(json.dumps(out))


if __name__ == "__main__":
    main()
