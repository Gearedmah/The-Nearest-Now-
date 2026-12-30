#!/usr/bin/env python3
"""A hallway that moves, between the two rooms of rooms.py. See MOVING_HALL_PREDICTIONS.md.

    python3 moving_hall.py     # under a minute; writes moving_hall.json
"""
import json

import numpy as np

import rooms as R


def run(s, bump=0., settle=R.SETTLE, span=R.SPAN):
    E, k, w, n = s["E"], s["k"], s["w"], s["n"]; g = np.vstack([s["g"], s["g"].mean(0)]); m = len(E)
    x = np.stack([.2*E, .05*E, .01*E]); p = np.stack([.59*E, .15*E, 0*E])          # A gives the hallway its start
    lag = np.round(s["T"]/R.DT).astype(int); L = lag.max() + 1; X = np.repeat(x[None], L, 0); ix = np.arange(m)
    M0, M = round(settle/R.DT), round((settle + span)/R.DT); worst = 0.
    gap, s1, s2 = np.zeros(m), np.zeros((2, m)), np.zeros((2, m)); tail = []
    press = lambda a, b: np.abs(a - b) > w*np.maximum(a + b, 1e-12)
    for i in range(M):
        if i == M0 and bump: x[0] += bump*E; p[0] -= bump*E
        X[i % L] = x; o = X[(i - lag) % L, :, ix].T; make = .5*p*o/(1 + o**n); back = g*x
        x, p = x + R.DT*(make - back), p + R.DT*(back - make)
        a = k*press(p[0], p[2])*(p[0] - p[2])/2*R.DT; b = k*press(p[2], p[1])*(p[2] - p[1])/2*R.DT; p[0] -= a; p[2] += a - b; p[1] += b
        if i >= M0:
            gap += np.abs(x[0] + p[0] - x[1] - p[1])/E; s1 += x[:2]; s2 += x[:2]**2
            if i >= M - round(100/R.DT) and i % 50 == 0: tail.append(x[1].copy())
        if i % 500 == 0: worst = max(worst, float(np.abs((x.sum(0) + p.sum(0))/E - 1).max()))
    K = M - M0; moving = (np.sqrt(np.maximum(s2/K - (s1/K)**2, 0)) > 1e-3*E).all(0); even = gap/K
    return dict(good=(even < .1) & moving, moving=moving, even=even < .1, worst=worst, tail=np.array(tail))


def main():
    s = R.settings(); a, b = run(s), run(s, bump=R.BUMP)
    felt = int((np.abs(b["tail"] - a["tail"]).max(0) > 1e-4*s["E"]).sum())
    out = dict(good=int(a["good"].sum()), moving=int(a["moving"].sum()), even=int(a["even"].sum()), bump_felt_in_B=felt, worst_total_drift=max(a["worst"], b["worst"]))
    out["verdict"] = {"1_good": out["good"] >= 108, "2_moving": out["moving"] >= 141, "3_bump": felt >= 98,
                      "4_beats_still_hallway": out["good"] >= 48 and out["moving"] >= 62 and felt >= 31}
    (R.HERE/"moving_hall.json").write_text(json.dumps(out, indent=1) + "\n"); print(json.dumps(out))


if __name__ == "__main__":
    main()
