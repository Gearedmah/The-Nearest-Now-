#!/usr/bin/env python3
"""A lock that tests what a key is made of. See KEY_PREDICTIONS.md.

    python3 key.py       # about a minute on 4 cores; writes key.json
"""
import json
from concurrent.futures import ProcessPoolExecutor

import numpy as np

import beats as B
import codes as C
import together as G
from held_note import HERE

DT, WARM, SPAN = .04, 1500, 500
MADE_OF = "gTnE"


def pushes(steps, m, size, seed):
    """The lock's own secret nudges: a new random size every 5 time units."""
    k = round(5/DT); return np.repeat(np.random.default_rng(seed).normal(0, size, (steps//k + 2, m)), k, 0)


def meet(key, lock, push=0., replay=False, learn=0., dt=DT, warm=WARM, span=SPAN):
    """The lock is a copy made of `lock`. It hears ONE corner of the key and predicts it. Returns how wrong it
    stays (share of that corner's swing) and the drain it ends up believing. push: the lock nudges the key and
    itself alike; a replay cannot feel the nudge. learn: how fast the lock moulds its first drain to the key."""
    m = len(key["T"]); ix = np.arange(m); lk, ll = (np.round(s["T"]/dt).astype(int) for s in (key, lock)); H = max(lk.max(), ll.max()) + 2
    x = np.repeat(np.array([1.2, .6, .2, .3, .3, 2.])[:, None], m, 1); X = np.repeat(x[None], H, 0); M = round((warm + span)/dt); u = pushes(M, m, push, 1)
    d = lock["g"][0].copy(); e2, a1, a2 = np.zeros((3, m)); hump = lambda z, n: z/(1 + np.abs(z)**n)
    def f(x, old_k, old_l, d, now):
        a, p, q = x[:3], x[3:], old_l[3:]; heard = x[0]
        s = 1 - a.sum(0)/key["E"]; dk = s*hump(old_k[[2, 0, 1]], key["n"]) - key["g"]*a
        s = 1 - (heard + p[1] + p[2])/lock["E"]; dl = s*hump(np.array([q[2], old_l[0], q[1]]), lock["n"]) - np.array([d, *lock["g"][1:]])*p
        nudge = now*np.abs(heard); dk[0] += 0 if replay else nudge; dl[0] += nudge
        return np.concatenate([dk, dl])
    for i in range(M):
        X[i % H] = x; o = lambda j, l: X[(j - l) % H, :, ix].T
        k1 = f(x, o(i, lk)[:3], o(i, ll), d, u[i]); y = x + dt*k1; k2 = f(y, o(i + 1, lk)[:3], o(i + 1, ll), d, u[i]); x = x + dt/2*(k1 + k2)
        e = x[3] - x[0]
        if learn: d = np.clip(d + dt*learn*e*x[3]/(1 + x[3]**2), .01, 1)
        if i*dt >= warm: e2 += e*e; a1 += x[0]; a2 += x[0]**2
    k = M - round(warm/dt); return np.sqrt(e2/k)/np.sqrt(np.maximum(a2/k - (a1/k)**2, 1e-12)), d


def off(s, by, seed=2):
    """A careful fake: the same key with each drain wrong by exactly `by`, up or down."""
    return dict(s, g=s["g"]*(1 + by*np.random.default_rng(seed).choice([-1, 1], s["g"].shape)))


OPEN, NUDGE = 1e-3, .02


def moves_and_new(ix): return B.part(("as_is", ix))[:2]


def test(a):
    name, s = a; other = {k: np.roll(v, 1, -1) for k, v in s.items()}; soft = dict(s, g=s["g"]*np.array([1.2, 1, 1])[:, None])
    e, d = {"true key": lambda: meet(s, s, NUDGE), "someone else's key": lambda: meet(other, s, NUDGE), "fake, 1% off": lambda: meet(off(s, .01), s, NUDGE),
            "fake, 0.1% off": lambda: meet(off(s, .001), s, NUDGE), "recording, nudged": lambda: meet(s, s, NUDGE, True), "recording, no nudge": lambda: meet(s, s, 0., True),
            "molding lock": lambda: meet(s, soft, 0., learn=.1)}[name]()
    opens = e < OPEN
    if name == "molding lock": opens &= np.abs(d/s["g"][0] - 1) < 1e-3
    return dict(keys=len(e), opens=int(opens.sum()), how_wrong_middle=float(np.median(e)), how_wrong_least=float(e.min()), how_wrong_most=float(e.max()))


def main():
    names = ["true key", "someone else's key", "fake, 1% off", "fake, 0.1% off", "recording, nudged", "recording, no nudge", "molding lock"]; S = B.settings()
    with ProcessPoolExecutor(4) as ex:
        moves, new = (np.concatenate(v) for v in zip(*ex.map(moves_and_new, np.array_split(np.arange(B.N), 4))))
        sets = {"never repeats": np.where(moves & new)[0], "rhythm": np.where(moves & ~new)[0]}
        jobs = [(k, n) for k in sets for n in names]
        got = dict(zip(jobs, ex.map(test, [(n, {q: S[q][..., sets[k]] for q in MADE_OF}) for k, n in jobs])))
    out = {k: {n: got[k, n] for n in names} for k in sets}; r = {n: v["opens"]/v["keys"] for n, v in out["never repeats"].items()}
    out["verdict"] = {"1_true_key_opens": r["true key"] >= .95, "2_others_shut": r["someone else's key"] <= .01,
                      "3_fakes_shut": r["fake, 1% off"] <= .05 and r["fake, 0.1% off"] <= .1, "4_nudged_recording_shut": r["recording, nudged"] <= .05,
                      "5_molds": r["molding lock"] >= .9}
    (HERE/"key.json").write_text(json.dumps(out, indent=1) + "\n")
    for k in sets:
        for n in names: print(k, "|", n, json.dumps(out[k][n]))
    print(json.dumps(out["verdict"]))


if __name__ == "__main__":
    main()
