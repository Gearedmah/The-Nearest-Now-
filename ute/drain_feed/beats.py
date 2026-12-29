#!/usr/bin/env python3
"""How many beats can it play at once, and does that decide? See BEATS_PREDICTIONS.md.

    python3 beats.py       # about two minutes on 4 cores; writes beats.json
"""
import json
from concurrent.futures import ProcessPoolExecutor

import numpy as np

import codes as C
import together as G
import triangle as T
from held_note import CUT, HERE
from turn_back import balance

N, WAYS = 300, ("as_is", "delay_halved", "delay_doubled", "alike")


def settings(way="as_is", seed=5150):
    s = C.settings(seed)
    if way == "delay_halved": s["T"] = s["T"]/2
    if way == "delay_doubled": s["T"] = s["T"]*2
    if way == "alike": s["g"] = np.repeat(np.exp(np.log(s["g"]).mean(0))[None], 3, 0)
    return s


def wobbles(g, n, E, delay, c, M=64):
    """Every small wobble about the balance point c, as growth + i*speed (the store follows from the total)."""
    p = c[[2, 0, 1]]; P = 1 - c.sum()/E; q = p**n
    A = -np.diag(g) - (p/(1 + q))[:, None]/E; B = np.zeros((3, 3)); B[range(3), [2, 0, 1]] = P*(1 + (1 - n)*q)/(1 + q)**2
    k = np.arange(M + 1); X = np.cos(np.pi*k/M); w = np.r_[2, np.ones(M - 1), 2]*(-1.)**k
    D = np.outer(w, 1/w)/(X[:, None] - X + np.eye(M + 1)); D = (D - np.diag(D.sum(1)))*2/delay
    L = np.kron(D, np.eye(3)); L[:3] = 0; L[:3, :3] = A; L[:3, -3:] = B
    return np.linalg.eigvals(L)


def beats(s, c, M=64):
    """How many separate wobbles grow (-1 where no balance point was found)."""
    out = []
    for j in range(len(s["T"])):
        if not np.isfinite(c[0, j]): out.append(-1); continue
        w = wobbles(s["g"][:, j], s["n"][j], s["E"][j], s["T"][j], c[:, j], M); out.append(int(((w.real > 0) & (w.imag > 1e-6)).sum()))
    return np.array(out)


def part(a):
    way, ix = a; s = {k: v[..., ix] for k, v in settings(way).items()}; keep, calls = [], [0]; f = G.rule(s, "gate")
    def rule(x, *r):
        if way == "as_is" and calls[0] % 40 == 0: keep.append(x[:3].copy())  # every 0.4
        calls[0] += 1; return f(x, *r)
    c = np.repeat(np.array(G.STARTS["first"])[:, None], len(ix), 1)
    _, h1, h2, moves, big, _ = T.run(rule, np.concatenate([c, (s["E"] - c.sum(0))[None]]), s["T"], .02)
    misfit = np.full(len(ix), np.nan)
    if keep:
        X = np.array(keep[-5000:]); F = (np.abs(np.fft.rfft((X - X.mean(0))*np.hanning(len(X))[:, None, None], axis=0))**2).sum(1); F[:3] = 0
        r = 3*s["T"]*np.fft.rfftfreq(len(X), .4)[F.argmax(0)]; misfit = np.abs(r - np.round(r))
    return moves > 1e-3, (h1 > CUT) & (h2 > CUT) & (big < 1e3), beats(s, balance(s, 12)), misfit


def sorts(x, new):
    a, b = x[new], x[~new]; return float((a[:, None] > b).mean() + .5*(a[:, None] == b).mean())


def main():
    Q = np.array_split(np.arange(N), 4); jobs = [(w, ix) for w in ("delay_doubled", "as_is", "alike", "delay_halved") for ix in Q]
    with ProcessPoolExecutor(4) as ex: got = dict(zip([(w, ix[0]) for w, ix in jobs], ex.map(part, jobs)))
    R = {w: [np.concatenate([got[w, ix[0]][k] for ix in Q]) for k in range(4)] for w in WAYS}; out = {}
    bands = [(0, 1), (2, 3), (4, 5), (6, 7), (8, 999)]
    for w, (m, new, b, _) in R.items():
        v = m & (b >= 0)
        out[w] = dict(moves=int(m.sum()), never_repeats=int((m & new).sum()), no_balance_found=int((b < 0).sum()), middle_beats=float(np.median(b[v])), beats_sort=sorts(b[v], new[v]),
                      by_beats={f"{lo}-{hi}": f"{int((new & v & (b >= lo) & (b <= hi)).sum())}/{int((v & (b >= lo) & (b <= hi)).sum())}" for lo, hi in bands})
    m, new, b, fit = R["as_is"]; v = m & (b >= 0); out["misfit_sorts"] = sorts(fit[m], new[m])
    def pair(x, y):
        both = R[x][0] & R[y][0]; p, q = R[x][1][both], R[y][1][both]
        return {"move_both_ways": int(both.sum()), x: int(p.sum()), y: int(q.sum()), "became_new": int((q & ~p).sum()), "stopped_being_new": int((p & ~q).sum())}
    out["delay"], out["corners"] = pair("delay_halved", "delay_doubled"), pair("as_is", "alike")
    few, many = v & (b <= 1), v & (b >= 8)
    out["verdict"] = {"1_my_timing_guess": out["misfit_sorts"] >= .65, "2_beats_sort": out["as_is"]["beats_sort"] >= .72,
                      "3_few_and_many": bool(new[few].mean() <= .25 and new[many].mean() >= .65),
                      "4_time_is_a_cause": out["delay"]["delay_doubled"] >= out["delay"]["delay_halved"] + 20,
                      "5_alike_is_a_cause": out["corners"]["alike"] >= out["corners"]["as_is"] + 15}
    (HERE/"beats.json").write_text(json.dumps(out, indent=1) + "\n")
    for k, x in out.items(): print(k, json.dumps(x))


if __name__ == "__main__":
    main()
