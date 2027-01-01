#!/usr/bin/env python3
"""A hallway that hands back what it takes, to the room with less. See GIVING_HALL_PREDICTIONS.md.

    python3 giving_hall.py     # under a minute; writes giving_hall.json
"""
import json

import numpy as np

import rooms as R


def run(s, bump=0., tilt=0., burst=0., beat=False, kick=0., kick_len=5., over=0., rate=R.TAKE, settle=R.SETTLE, span=R.SPAN, seed=7):
    """over: with kick, a kick has no set length: it runs until the grabbing room is ahead by over*kick of the
    total (past even), then stops; the next starts when the gap passes kick again. rate: how fast a kick takes.
    kick: the rooms time their own bursts: when the rooms' totals differ by more than this share of the
    total, the poorer room takes from the richer at rate R.TAKE for 5 time units (added later; default unchanged).
    beat: with burst, the bursts come on a regular beat (5 time units on, every 5/burst) instead of at random.
    burst: tilt, but taken in bursts of rate R.TAKE lasting about 5 time units, on this share of the time (added later; default unchanged).
    tilt: room B always takes this share of A's store per time unit (0 = fair; added after the scored run, default unchanged)."""
    E, k, w, n, g = s["E"], s["k"], s["w"], s["n"], s["g"]; m = len(E)
    x = np.stack([.2*E, .05*E]); p = np.stack([.6*E, .15*E]); h = np.zeros(m)
    lag = np.round(s["T"]/R.DT).astype(int); L = lag.max() + 1; X = np.repeat(x[None], L, 0); ix = np.arange(m)
    rng = np.random.default_rng(seed); on = np.zeros(m, bool); left = np.zeros(m); grab = np.zeros(m, int); kicked = np.zeros(m); last = np.full(m, -1.); n_i, s_i, s2_i = np.zeros(m), np.zeros(m), np.zeros(m)
    M0, M = round(settle/R.DT), round((settle + span)/R.DT); worst = 0.
    gap, s1, s2 = np.zeros(m), np.zeros((2, m)), np.zeros((2, m)); tail = []
    press = lambda a, b: np.abs(a - b) > w*np.maximum(a + b, 1e-12)
    for i in range(M):
        if i == M0 and bump: x[0] += bump*E; p[0] -= bump*E
        X[i % L] = x; o = X[(i - lag) % L, :, ix].T; make = .5*p*o/(1 + o**n); back = g*x
        x, p = x + R.DT*(make - back), p + R.DT*(back - make)
        for j in (0, 1):                                   # in through the pressure doors, only from a room with more
            a = k*press(p[j], h)*np.maximum(p[j] - h, 0)/2*R.DT; p[j] -= a; h = h + a
        t = tilt*p[0]*R.DT; p[0] -= t; p[1] += t
        if burst:
            if beat: on = np.full(m, (i*R.DT) % (5/burst) < 5)
            else: on = np.where(on, rng.uniform(size=m) > R.DT/5, rng.uniform(size=m) < R.DT*burst/(5*(1 - burst)))
            t = on*R.TAKE*p[0]*R.DT; p[0] -= t; p[1] += t
        if kick:
            A, B = x[0] + p[0], x[1] + p[1]; start = (left <= 0) & (np.abs(A - B) > kick*E); grab = np.where(start, np.where(A < B, 0, 1), grab)
            gapt = i*R.DT - last; ok = start & (last >= 0); n_i += ok; s_i += ok*gapt; s2_i += ok*gapt**2; last = np.where(start, i*R.DT, last)
            if over:
                ahead = np.where(grab == 0, A - B, B - A); left = np.where(start, 1., np.where(ahead > over*kick*E, 0., left))
            else: left = np.where(start, kick_len, left - R.DT)
            live = left > 0; kicked += live
            t = live*rate*p[1 - grab, ix]*R.DT; p[1 - grab, ix] -= t; p[grab, ix] += t
        give = k*h*R.DT; poor = (x[0] + p[0] > x[1] + p[1]).astype(int); p[poor, ix] += give; h = h - give
        if i >= M0:
            gap += np.abs(x[0] + p[0] - x[1] - p[1])/E; s1 += x; s2 += x*x
            if i >= M - round(100/R.DT) and i % 50 == 0: tail.append(x[1].copy())
        if i % 500 == 0: worst = max(worst, float(np.abs((x.sum(0) + p.sum(0) + h)/E - 1).max()))
    K = M - M0; moving = (np.sqrt(np.maximum(s2/K - (s1/K)**2, 0)) > 1e-3*E).all(0); even = gap/K
    return dict(good=(even < .1) & moving, moving=moving, even=even < .1, held=h/E, kicked=kicked/M, gaps=(n_i, s_i, s2_i), worst=worst, tail=np.array(tail))


def main():
    s = R.settings(); a, b = run(s), run(s, bump=R.BUMP)
    felt = int((np.abs(b["tail"] - a["tail"]).max(0) > 1e-4*s["E"]).sum())
    out = dict(good=int(a["good"].sum()), moving=int(a["moving"].sum()), even=int(a["even"].sum()), bump_felt_in_B=felt,
               hallway_holds_median=float(np.median(a["held"])), worst_total_drift=max(a["worst"], b["worst"]))
    out["verdict"] = {"1_good": out["good"] >= 108, "2_moving": out["moving"] >= 141, "3_bump": felt >= 98,
                      "4_beats_still_hallway": out["good"] >= 48 and out["moving"] >= 62 and felt >= 31}
    (R.HERE/"giving_hall.json").write_text(json.dumps(out, indent=1) + "\n"); print(json.dumps(out))


if __name__ == "__main__":
    main()
