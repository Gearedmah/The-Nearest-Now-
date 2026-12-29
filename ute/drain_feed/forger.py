#!/usr/bin/env python3
"""A forger who only listens tries to copy every number of a key. See FORGER_PREDICTIONS.md.

    python3 forger.py       # writes forger.json
"""
import json
from concurrent.futures import ProcessPoolExecutor

import numpy as np

import key as K
from held_note import HERE

DT, SKIP = K.DT, 10
LOW, HIGH = np.log([.05, .05, .05, .5, 2, 5]), np.log([.5, .5, .5, 30, 10, 40])  # drains, delay, hump, total


def sing(s, time, settle=1500, noise=0., seed=3):
    """What the forger hears: one corner of the key, running by itself, long after it started."""
    m = len(s["T"]); ix = np.arange(m); lag = np.round(s["T"]/DT).astype(int); H = lag.max() + 2
    x = np.repeat(np.array([1.2, .6, .2])[:, None], m, 1); X = np.repeat(x[None], H, 0); M, M0 = round((settle + time)/DT), round(settle/DT); out = []
    def f(x, o): o = o[[2, 0, 1]]; return (1 - x.sum(0)/s["E"])*o/(1 + o**s["n"]) - s["g"]*x
    for i in range(M):
        X[i % H] = x; k = f(x, X[(i - lag) % H, :, ix].T); y = x + DT*k; x = x + DT/2*(k + f(y, X[(i + 1 - lag) % H, :, ix].T))
        if i >= M0: out.append(x[0])
    out = np.array(out); return out + noise*out.std(0)*np.random.default_rng(seed).normal(size=out.shape)


def predict(theta, who, heard, warm, span):
    """Copies with numbers exp(theta) (6, cols), each listening to column who of heard; what they expect to hear."""
    g, T, n, E = np.exp(theta[:3]), np.exp(theta[3]), np.exp(theta[4]), np.exp(theta[5]); m = len(T); ix = np.arange(m); L = T/DT; l0 = L.astype(int); fr = L - l0
    H = l0.max() + 3; p = np.stack([heard[0, who], np.full(m, .5), np.full(m, .5)]); X = np.repeat(p[None], H, 0); out = []
    def old(i): return (1 - fr)*X[(i - l0) % H, :, ix].T + fr*X[(i - l0 - 1) % H, :, ix].T
    def h(i): return heard[np.maximum(i - l0, 0), who]*(1 - fr) + heard[np.maximum(i - l0 - 1, 0), who]*fr
    def f(p, a, ha, o):
        q = np.stack([o[2], ha, o[1]]); return (1 - (a + p[1] + p[2])/E)*q/(1 + np.abs(q)**n) - g*p
    M, W = round((warm + span)/DT), round(warm/DT)
    for i in range(M):
        X[i % H] = p
        if i >= W and (i - W) % SKIP == 0: out.append(p[0].copy())
        k = f(p, heard[i, who], h(i), old(i)); y = p + DT*k; X[(i + 1) % H] = y
        p = np.clip(p + DT/2*(k + f(y, heard[i + 1, who], h(i + 1), old(i + 1))), 0, 50)
    return np.array(out)


def improve(theta, who, heard, warm, span, rounds, fixed=()):
    """Damped least squares on every guess at once. Returns the guesses and how wrong each stays (share of the swing)."""
    m = theta.shape[1]; W = round(warm/DT); goal = heard[W:W + round(span/DT):SKIP]; size = goal.std(0)[who]; free = [i for i in range(6) if i not in fixed]; F = len(free)
    lam = np.full(m, .1); best = np.full(m, np.inf); keep = theta.copy(); grad = hess = None; h = 1e-5
    for r in range(rounds + 1):
        reps = np.repeat(theta[:, None], F + 1, 1)
        for a, i in enumerate(free): reps[i, a + 1] += h
        out = predict(reps.reshape(6, -1), np.tile(who, F + 1), heard, warm, span).reshape(-1, F + 1, m)
        e = (out[:, 0] - goal[:len(out)][:, who])/size; J = (out[:, 1:] - out[:, :1])/h/size; now = np.sqrt((e**2).mean(0)); ok = now < best
        G, A = np.einsum("tim,tm->mi", J, e), np.einsum("tim,tjm->mij", J, J)
        if grad is None: grad, hess = G, A
        grad[ok], hess[ok] = G[ok], A[ok]; keep[:, ok] = theta[:, ok]; best = np.where(ok, now, best); lam = np.clip(np.where(ok, lam/4, lam*6), 1e-9, 1e6)
        D = np.einsum("mii->mi", hess); step = np.linalg.solve(hess + np.einsum("mi,ij->mij", lam[:, None]*D + 1e-9, np.eye(F)), -grad[..., None])[..., 0].T
        theta = keep.copy(); theta[free] += np.clip(step, -.5, .5); theta = np.clip(theta, LOW[:, None] - .7, HIGH[:, None] + .7)
    return keep, best


def forge(heard, guesses=16, seed=11, plan=((200, 150, 7, 5), (200, 150, 8, 2), (400, 200, 12, 1))):
    m = heard.shape[1]; who = np.tile(np.arange(m), guesses); u = np.random.default_rng(seed).uniform(size=(6, len(who))); th = LOW[:, None] + u*(HIGH - LOW)[:, None]
    for warm, span, rounds, left in plan:
        th, e = improve(th, who, heard, warm, span, rounds); order = np.concatenate([np.where(who == j)[0][np.argsort(e[who == j])[:left]] for j in range(m)]); th, who, e = th[:, order], who[order], e[order]
    th[3] = np.log(np.round(np.exp(th[3])/DT)*DT)   # time comes in whole steps here
    th, e = improve(th, who, heard, 400, 200, 8, fixed=(3,)); return th, e


def as_key(th): v = np.exp(th); return dict(g=v[:3], T=v[3], n=v[4], E=v[5])


def patient(heard, good, tries=3):
    """The forger can tell a bad copy (it cannot predict what it heard), so it tries again on those."""
    th, e = forge(heard)
    for t in range(1, tries):
        bad = np.where(e > good)[0]
        if not len(bad): break
        a, b = forge(heard[:, bad], seed=11 + t); better = b < e[bad]; th[:, bad[better]], e[bad[better]] = a[:, better], b[better]
    return th, e


def listen(lock, heard, warm=600, span=150):
    """How wrong a quiet lock made of `lock` stays about what it hears."""
    th = np.log(np.array([*lock["g"], np.round(lock["T"]/DT)*DT, lock["n"], lock["E"]])); m = th.shape[1]; W = round(warm/DT)
    out = predict(th, np.arange(m), heard, warm, span); goal = heard[W:W + round(span/DT):SKIP][:len(out)]; return np.sqrt(((out - goal)**2).mean(0))/goal.std(0)


def job(a):
    kind, x, ix = a; s = {q: K.B.settings()[q][..., ix] for q in K.MADE_OF}
    if kind == "forge":
        th, e = patient(sing(s, 650, noise=x), 1e-3 if x == 0 else 2*x)
        return e, K.meet(as_key(th), s, K.NUDGE)[0] if x == 0 else listen(s, sing(as_key(th), 800, noise=x, seed=8))
    return np.array([listen(s, sing(K.off(s, by), 800, noise=x, seed=5 + i)) for i, by in enumerate((0, .01, .05, .2))])


def main():
    with ProcessPoolExecutor(4) as ex:
        moves, new = (np.concatenate(v) for v in zip(*ex.map(K.moves_and_new, np.array_split(np.arange(K.B.N), 4)))); keys = np.where(moves & new)[0]
        jobs = [("forge", 0., ix) for ix in np.array_split(keys[:40], 4)] + [("forge", .01, ix) for ix in np.array_split(keys[:24], 4)] + [("noise", x, keys) for x in (.001, .01, .05)]
        got = list(ex.map(job, jobs))
    out = {"keys": len(keys), "noise": {}}; doors = {}
    for (_, x, _), r in zip(jobs[8:], got[8:]):
        doors[x] = float(np.quantile(r[0], .95)); out["noise"][str(x)] = {"door": doors[x], **{f"fakes in, {n} off": int((r[i] <= doors[x]).sum()) for i, n in ((1, "1%"), (2, "5%"), (3, "20%"))}}
    for name, part, door, trust in (("forger", got[:4], K.OPEN, 1e-3), ("forger, 1% noise", got[4:8], doors[.01], .02)):
        e, o = (np.concatenate([r[k] for r in part]) for k in (0, 1))
        out[name] = dict(tried=len(e), opens=int((o <= door).sum()), trusts=int((e < trust).sum()), trusted_and_opens=int(((e < trust) & (o <= door)).sum()))
    f, w, n = out["forger"], out["forger, 1% noise"], out["noise"]
    out["verdict"] = {"1_forger_breaks_it": f["opens"] >= 20, "2_knows_when": f["trusted_and_opens"] >= .95*max(1, f["trusts"]), "3_stands_1_percent": n["0.01"]["fakes in, 1% off"] <= .05*len(keys),
                      "4_stands_5_percent": n["0.05"]["fakes in, 1% off"] <= .05*len(keys), "5_noise_does_not_stop_forger": w["opens"] >= 12}
    (HERE/"forger.json").write_text(json.dumps(out, indent=1) + "\n"); print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
