#!/usr/bin/env python3
"""A key that only answers fresh questions, and a forger who overhears. See QUIET_PREDICTIONS.md.

    python3 quiet.py       # several minutes on 4 cores, needs gcc; writes quiet.json
"""
import ctypes
import json
import subprocess
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

import key as K
from forger import HIGH, LOW
from held_note import HERE

SHORT, LONG, STEP, DOOR = 50, 200, .1, .01
_dir = tempfile.TemporaryDirectory(); _so = Path(_dir.name)/"quiet.so"
subprocess.run(["gcc", "-O3", "-ffast-math", "-shared", "-fPIC", str(HERE/"quiet.c"), "-o", str(_so), "-lm"], check=True)
_lib = ctypes.CDLL(str(_so)); _p = ctypes.POINTER(ctypes.c_double)


def answer(v, ask, time):
    """v (6,) or (m, 6): three drains, delay, hump, total. ask (m, 3): where to start. Returns the first corner after `time`."""
    ask = np.ascontiguousarray(ask, float); v = np.ascontiguousarray(np.broadcast_to(v, (len(ask), 6)), float); out = np.empty(len(ask))
    _lib.answers(ctypes.c_long(len(ask)), v.ctypes.data_as(_p), ask.ctypes.data_as(_p), ctypes.c_long(round(time/STEP)), ctypes.c_double(STEP), out.ctypes.data_as(_p)); return out


def questions(n, seed): return np.random.default_rng(seed).uniform(0, 2, (n, 3))


def opens(copy, true, time, seed):
    """20 new questions; every answer must be right."""
    q = questions(20, seed); return bool((np.abs(answer(copy, q, time) - answer(true, q, time)) < DOOR*answer(true, questions(300, 1), time).std()).all())


def forge(ask, heard, time, start, rounds=25):
    """Improve every guess (log numbers, one a row) at once until one gives the answers heard."""
    n = len(ask); th = keep = start.copy(); g = len(th); swing = max(heard.std(), 1e-9); lam, best = np.full(g, .1), np.full(g, np.inf); G, H = np.zeros((g, 6)), np.zeros((g, 6, 6)); h = 1e-6
    for r in range(rounds + 1):
        rep = np.repeat(th[:, None], 7, 1); rep[:, np.arange(1, 7), np.arange(6)] += h
        o = answer(np.repeat(np.exp(rep.reshape(-1, 6)), n, 0), np.tile(ask, (7*len(th), 1)), time).reshape(len(th), 7, n)/swing
        e = o[:, 0] - heard/swing; J = (o[:, 1:] - o[:, :1])/h; now = np.sqrt((e**2).mean(1)); ok = now < best
        G[ok], H[ok] = np.einsum("gpn,gn->gp", J, e)[ok], np.einsum("gpn,gqn->gpq", J, J)[ok]; keep = np.where(ok[:, None], th, keep); best = np.where(ok, now, best)
        if best.min() < 1e-7: break
        lam = np.clip(np.where(ok, lam/4, lam*5), 1e-10, 1e8)
        if r in (8, 14) and len(th) > 4: k = np.argsort(best)[:len(th)//2]; keep, lam, best, G, H = keep[k], lam[k], best[k], G[k], H[k]
        D = np.einsum("gpp->gp", H) + 1e-12; A = H + np.einsum("g,gp,pq->gpq", lam, D, np.eye(6)) + 1e-12*np.eye(6)
        th = np.clip(keep + np.clip(np.linalg.solve(A, -G[..., None])[..., 0], -.5, .5), LOW - .5, HIGH + .5)
    return np.exp(keep[np.argmin(best)])


def job(a):
    how, time, n, j, v = a; seed = 1000 + j; q = questions(n, seed); q_rng = np.random.default_rng(seed + 1); any_ = lambda m: LOW + q_rng.uniform(size=(m, 6))*(HIGH - LOW)
    if how == "true": copy = v
    elif how.startswith("worn"): copy = v*(1 + float(how[5:])*q_rng.choice([-1, 1], 6))
    else:
        heard = answer(v, q, time)
        if how == "listens": start = any_(24)
        elif how == "picks":
            start = any_(10000); o = answer(np.repeat(np.exp(start), 8, 0), np.tile(q[:8], (len(start), 1)), time).reshape(-1, 8); start = start[np.argsort(((o - heard[:8])**2).sum(1))[:24]]
        else: start = np.log(v)[None] + np.log1p(float(how[5:])*q_rng.choice([-1, 1], (1, 6)))
        copy = forge(q, heard, time, start)
    return (how, time, n), opens(copy, v, time, seed + 2)


def main():
    S = K.B.settings()
    with ProcessPoolExecutor(4) as ex:
        moves, new = (np.concatenate(v) for v in zip(*ex.map(K.moves_and_new, np.array_split(np.arange(K.B.N), 4)))); keys = np.where(moves & new)[0][:24]
        V = [np.array([*S["g"][:, i], S["T"][i], S["n"][i], S["E"][i]]) for i in keys]
        plan = [("listens", LONG, 128, 8), ("picks", LONG, 32, 16), ("listens", LONG, 32, 16)] + [("listens", SHORT, n, 24) for n in (8, 16, 32)] + \
               [(f"near {x}", LONG, 32, 24) for x in (.003, .01, .03, .1)] + [(h, t, 20, 24) for t in (SHORT, LONG) for h in ("true", "worn 0.0001", "worn 0.00001")]
        got = list(ex.map(job, [(h, t, n, j, V[j]) for h, t, n, m in plan for j in range(m)]))
    out = {f"{h}, run {t}, {n} answers": f"{sum(o for k, o in got if k == (h, t, n))}/{m}" for h, t, n, m in plan}
    c = {(h, t, n): sum(o for k, o in got if k == (h, t, n)) for h, t, n, _ in plan}
    out["verdict"] = {"1_true_opens": c["true", SHORT, 20] == c["true", LONG, 20] == 24, "2_short_broken": c["listens", SHORT, 32] >= 12,
                      "3_long_stands": max(c["listens", LONG, 32], c["picks", LONG, 32], c["listens", LONG, 128]) <= 1,
                      "4_wears_well": c["worn 0.0001", LONG, 20] >= .9*24, "5_only_the_search": c["near 0.03", LONG, 32] >= 12}
    (HERE/"quiet.json").write_text(json.dumps(out, indent=1) + "\n"); print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
