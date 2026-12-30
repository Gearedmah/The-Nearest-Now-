#!/usr/bin/env python3
"""Two rooms, a door, a hallway that is "ours", and a cheater. See ROOMS_PREDICTIONS.md.

    python3 rooms.py       # about two minutes on 4 cores; writes rooms.json
"""
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

HERE = Path(__file__).parent
N, DT, SETTLE, SPAN, TAKE, BUMP = 300, .02, 300, 700, .2, 1e-3


def settings(seed=4242):
    u = np.random.default_rng(seed).uniform
    return dict(T=u(2, 20, N), n=u(4, 10, N), g=u(.1, .5, (2, N)), k=u(.05, 1, N), w=u(.05, .3, N), E=u(2, 6, N),
                cheat=np.random.default_rng(seed + 1).uniform(.02, .2, N))


def pick(s, idx):
    return {k: (v[:, idx] if v.ndim == 2 else v[idx]) for k, v in s.items()}


def run(s, door, hall=False, cheat=None, bump=0., share=None, seed=0, settle=SETTLE, span=SPAN):
    """door: shut, open, pressure or random. Returns per-setting results."""
    r = np.random.default_rng(seed); E, k, w, n, g = s["E"], s["k"], s["w"], s["n"], s["g"]; m = len(E)
    x = np.stack([.2*E, .05*E]); p = np.stack([.6*E, .15*E]); h = np.zeros(m)        # room A holds 80%
    lag = np.round(s["T"]/DT).astype(int); L = lag.max() + 1; X = np.repeat(x[None], L, 0); ix = np.arange(m)
    M0, M = round(settle/DT), round((settle + span)/DT)
    D = np.zeros(m, bool); bad = np.zeros(m, bool); owed = np.zeros(m); opened = np.zeros(m); worst = 0.
    gap, lead, s1, s2 = np.zeros(m), np.zeros(m), np.zeros((2, m)), np.zeros((2, m)); tail = []
    press = lambda a, b: np.abs(a - b) > w*np.maximum(a + b, 1e-12)
    for i in range(M):
        if i == M0 and bump: x[0] += bump*E; p[0] -= bump*E
        X[i % L] = x; o = X[(i - lag) % L, :, ix].T; make = .5*p*o/(1 + o**n); back = g*x
        x, p = x + DT*(make - back), p + DT*(back - make)
        if hall:
            a = k*press(p[0], h)*(p[0] - h)/2*DT; b = k*press(h, p[1])*(h - p[1])/2*DT
            p[0] -= a; h = h + a - b; p[1] += b
        else:
            if door == "pressure": D = press(p[0], p[1])
            elif door == "open": D = np.ones(m, bool)
            elif door == "random": D = np.where(r.uniform(size=m) < DT/5, r.uniform(size=m) < share, D)
            q = k*D*(p[0] - p[1])/2*DT; p[0] -= q; p[1] += q; opened += D
        if cheat is not None:
            bad = np.where(bad, r.uniform(size=m) > DT/5, r.uniform(size=m) < DT*s["cheat"])
            t = bad*TAKE*p[0]*DT; p[0] -= t; p[1] += t; owed += t
            if cheat == "in_kind": t = np.minimum(owed, ~bad*TAKE*p[1]*DT); p[1] -= t; p[0] += t; owed -= t
        if i >= M0:
            A, B = x[0] + p[0], x[1] + p[1]; gap += np.abs(A - B)/E; lead += (B - A)/E; s1 += x; s2 += x*x
            if i >= M - round(100/DT) and i % 50 == 0: tail.append(x[1].copy())
        if i % 500 == 0: worst = max(worst, float(np.abs((x.sum(0) + p.sum(0) + h)/E - 1).max()))
    K = M - M0; sd = np.sqrt(np.maximum(s2/K - (s1/K)**2, 0)); moving = (sd > 1e-3*E).all(0); even = gap/K
    return dict(even=even, moving=moving, good=(even < .1) & moving, lead=lead/K, share=opened/M, worst=worst, tail=np.array(tail))


def job(how):
    s = settings()
    if how == "random": return how, run(s, "random", share=run(s, "pressure")["share"], seed=11)
    kw = {"shut": dict(door="shut"), "open": dict(door="open"), "pressure": dict(door="pressure"), "hallway": dict(door="pressure", hall=True),
          "pressure, bumped": dict(door="pressure", bump=BUMP), "hallway, bumped": dict(door="pressure", hall=True, bump=BUMP),
          "cheater, no answer": dict(door="pressure", cheat="none", seed=7), "cheater, answered in kind": dict(door="pressure", cheat="in_kind", seed=7)}[how]
    return how, run(s, **kw)


def main():
    names = ["random", "shut", "open", "pressure", "hallway", "pressure, bumped", "hallway, bumped", "cheater, no answer", "cheater, answered in kind"]
    with ProcessPoolExecutor(4) as ex: R = dict(ex.map(job, names))
    E = settings()["E"]; good = {k: int(v["good"].sum()) for k, v in R.items()}
    felt = {h: int((np.abs(R[h + ", bumped"]["tail"] - R[h]["tail"]).max(0) > 1e-4*E).sum()) for h in ("pressure", "hallway")}
    lead = {k: float(R[k]["lead"].mean()) for k in ("cheater, no answer", "cheater, answered in kind")}
    out = dict(good=good, moving={k: int(v["moving"].sum()) for k, v in R.items()}, even={k: int((v["even"] < .1).sum()) for k, v in R.items()},
               pressure_open_share=float(R["pressure"]["share"].mean()), random_open_share=float(R["random"]["share"].mean()),
               bump_felt_in_B=felt, cheater_B_lead=lead, worst_total_drift=max(v["worst"] for v in R.values()))
    P = good["pressure"]
    out["verdict"] = {"1_pressure_door_wins": all(P >= good[d] + 15 for d in ("shut", "open", "random")), "2_hallway_better": good["hallway"] >= P + 15,
                      "3_hallway_carries": felt["hallway"] >= felt["pressure"] + 15, "4_answer_in_kind_helps": good["cheater, answered in kind"] >= good["cheater, no answer"] + 15,
                      "5_cheating_pays_less": abs(lead["cheater, answered in kind"]) <= abs(lead["cheater, no answer"])/2}
    (HERE/"rooms.json").write_text(json.dumps(out, indent=1) + "\n")
    for k, v in out.items(): print(k, json.dumps(v))


if __name__ == "__main__":
    main()
