#!/usr/bin/env python3
"""The held note: a feed that arrives late. See HELD_NOTE_PREDICTIONS.md.

    python3 held_note.py        # about a minute on 4 cores; writes held_note.json

The swing is written as one complex number z (its size and where it is in the
turn): away from the (1,1,1) axis the triad is exactly z' = i√3·z.
"""
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

HERE = Path(__file__).parent
W = np.sqrt(3); CUT = .003
np.seterr(over="ignore", invalid="ignore")


def run(rhs, x0, delay, dt, settle, T, seed=0, keep=0):
    """x' = rhs(x, x_late) for many settings at once, Heun steps, plus a tiny
    difference v carried along (rhs returns both). x0: (parts, n). History = x0."""
    n = x0.shape[1]; lag = np.maximum(np.round(delay/dt).astype(int), 0)
    B = lag.max() + 2; q = np.random.default_rng(seed); ix = np.arange(n)
    X = np.repeat(x0[None], B, 0).astype(complex); V = np.zeros_like(X)
    noise = q.normal(size=x0.shape) + (0 if np.isrealobj(x0) else 1j)*q.normal(size=x0.shape)
    V[:] = noise; x, v = X[0].copy(), V[0].copy()
    N0, N = round(settle/dt), round((settle + T)/dt)
    s = np.zeros(n); half = s.copy(); lo = np.full(n, np.inf); hi = np.zeros(n); tail = []
    for i in range(N):
        j0, j1 = (i - lag) % B, (i + 1 - lag) % B
        X[i % B], V[i % B] = x, v
        a, da = rhs(x, X[j0, :, ix].T, v, V[j0, :, ix].T)
        xp, vp = x + dt*a, v + dt*da
        now = lag == 0
        xl, vl = X[j1, :, ix].T, V[j1, :, ix].T
        if now.any(): xl = np.where(now, xp, xl); vl = np.where(now, vp, vl)
        b, db = rhs(xp, xl, vp, vl)
        x, v = x + dt/2*(a + b), v + dt/2*(da + db)
        if i % 200 == 199:
            L = np.sqrt((np.abs(v)**2).sum(0) + (np.abs(V[::10])**2).sum(1).mean(0))
            v = v/L; V /= L
            if i >= N0: s += np.log(L)
            if i < (N0 + N)//2: half = s.copy()
        if i >= N - round(300/dt) and i % 5 == 0:
            m = np.abs(x[0]); lo = np.minimum(lo, m); hi = np.maximum(hi, m)
        if keep and i >= N - round(keep/dt): tail.append(x.copy())
    return s/T, half*2/T, (s - half)*2/T, lo, hi, np.array(tail)


def echo(g, p, n):  # z' = (iW−g)z + p·z_late/(1+|z_late|^n)
    def rhs(x, xl, v, vl):
        z, y, dz, dy = x[0], xl[0], v[0], vl[0]; r = np.abs(y) + 1e-300; d = 1 + r**n
        dr = (y.conjugate()*dy).real/r
        return (((1j*W - g)*z + p*y/d)[None],
                ((1j*W - g)*dz + p*dy/d - p*y*n*r**(n-1)*dr/d**2)[None])
    return rhs


def late_return(g, k):  # u = log(size²), R = store; the drained energy arrives T later
    def rhs(x, xl, v, vl):
        u, R = x; E = np.exp(u); El = np.exp(xl[0])
        return (np.stack([2*(k*R - g), 2*g*El - 2*k*R*E]),
                np.stack([2*k*v[1], 2*g*El*vl[0] - 2*k*E*(v[1] + R*v[0])]))
    return rhs


def settings(case, n, seed):
    q = np.random.default_rng(seed)
    d = dict(g=q.uniform(.05, .5, n), T=q.uniform(.5, 30, n))
    if case == "A": return d | dict(k=q.uniform(.02, .5, n), E=q.uniform(.5, 5, n))
    return d | dict(p=d["g"]*q.uniform(1.5, 10, n), n=np.ones(n) if case == "B" else q.uniform(2, 10, n))


def job(a):
    case, mode, seed, n = a
    s = settings(case, n, seed); T = s["T"]*(mode != "no_delay"); start = 1.7 if mode == "other_start" else .6
    dt = .01 if (mode == "finer") != (case == "A") else .02
    if case == "A" and mode == "finer": dt = .005
    if case == "A":
        # E is the settled swing² the budget allows; the start is off it, budget the same
        g, k, E = s["g"], s["k"], s["E"]; e0 = E*start
        R0 = np.maximum(g/k + E*(1 + 2*g*T) - e0*(1 + 2*g*T), .01)
        rhs, x0 = late_return(g, k), np.stack([np.log(e0), R0])
    else:
        rhs, x0 = echo(s["g"], s["p"], s["n"]), np.full((1, n), start + 0j)
    span = (500, 1000) if mode in ("no_delay", "finer") else (500, 2000)
    L, h1, h2, lo, hi, _ = run(rhs, x0, T, dt, *span)
    if case == "A": lo = hi = None  # u is a log, handled below
    return case, mode, L, h1, h2, lo, hi


def sizes_A(seed, n):  # does the size settle or breathe?
    s = settings("A", n, seed); g, k, E, T = s["g"], s["k"], s["E"], s["T"]
    R0 = np.maximum(g/k + E*(1 + 2*g*T)*.4, .01)
    tail = run(late_return(g, k), np.stack([np.log(E*.6), R0]), T, .01, 1500, 100, keep=100)[-1]
    e = np.exp(tail[:, 0].real/2)
    return e.min(0), e.max(0)


def mackey_glass():
    def rhs(x, xl, v, vl):
        y, dy = xl[0], vl[0]; d = 1 + y**10
        return (.2*y/d - .1*x[0])[None], (.2*dy*(1 - 9*y**10)/d**2 - .1*v[0])[None]
    return float(run(rhs, np.full((1, 4), 1.2) + .05*np.arange(4), np.full(4, 17.), .05, 1000, 10000)[0].mean())


def main():
    n = 300; jobs = [(c, m, 7, n) for c in "CBA" for m in ("late", "other_start", "no_delay", "finer")]
    with ProcessPoolExecutor(4) as ex:
        mg, sa = ex.submit(mackey_glass), ex.submit(sizes_A, 7, n)
        got = {(c, m): r for c, m, *r in ex.map(job, jobs)}
        mg = mg.result(); lohiA = sa.result()
    new = {k: (r[1] > CUT) & (r[2] > CUT) for k, r in got.items()}
    out = {"settings_each": n, "mackey_glass_exponent": mg}
    for c in "ABC":
        L = got[c, "late"][0]; N = new[c, "late"]; T = settings(c, n, 7)["T"]
        lo, hi = lohiA if c == "A" else got[c, "late"][3:5]
        flat = hi < 1e-3; steady = ~flat & ((hi - lo) < .01*hi)
        out[c] = dict(never_repeats=int(N.sum()), other_start=int(new[c, "other_start"].sum()),
                      both_starts=int((N & new[c, "other_start"]).sum()),
                      no_delay=int(new[c, "no_delay"].sum()),
                      finer_step=int(new[c, "finer"].sum()), finer_agrees=int((N == new[c, "finer"]).sum()),
                      flat=int((flat & ~N).sum()), steady_loop=int((steady & ~N).sum()),
                      breathing=int((~flat & ~steady & ~N).sum()), bad=int((~np.isfinite(L)).sum()),
                      largest_exponent=float(np.nanmax(L)),
                      never_repeats_by_delay={f"{a}-{a+10}": f"{int(N[(T>=a)&(T<a+10)].sum())}/{int(((T>=a)&(T<a+10)).sum())}" for a in (0, 10, 20)})
    (HERE/"held_note.json").write_text(json.dumps(out, indent=1) + "\n"); print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
