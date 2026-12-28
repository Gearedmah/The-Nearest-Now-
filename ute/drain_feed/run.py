#!/usr/bin/env python3
"""Add a drain, then a feed, to the UTE triad. See PREDICTIONS.md and README.md.

    python3 ute/drain_feed/run.py      # about a minute; writes results.json, figure.png
"""
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

np.seterr(over="ignore", invalid="ignore")  # runaways are caught and counted

HERE = Path(__file__).parent
AX = np.ones(3)  # the triad turns about (1,1,1): da=ω(b−h), dh=ω(a−b), db=ω(h−a)


def rk4(f, x, t, dt):
    k1 = f(x, t); k2 = f(x + dt/2*k1, t + dt/2)
    k3 = f(x + dt/2*k2, t + dt/2); k4 = f(x + dt*k3, t + dt)
    return x + dt/6*(k1 + 2*k2 + 2*k3 + k4)


def path(f, x, T, dt=0.005):
    n = round(T/dt); out = np.empty((n + 1, len(x))); out[0] = x
    for i in range(n):
        out[i + 1] = rk4(f, out[i], i*dt, dt)
    return out


def swing(x):  # size of the part that swings, away from the (1,1,1) axis
    y = x[..., :3]
    return np.linalg.norm(y - y.mean(-1, keepdims=True), axis=-1)


# ---------- cases 1 to 6: one run each ----------
def simple_cases():
    g, w, dt = 0.2, 1.0, 0.005
    turn = lambda x: w*np.cross(AX, x[:3])
    P = 2*np.pi/np.sqrt(3)/w
    x0, x1 = np.array([1., 0, -1]), np.array([3., -2, -1])
    r = {}
    p = path(lambda x, t: turn(x), x0, P, P/2000)
    r["1_no_drain_return_error"] = float(np.linalg.norm(p[-1] - p[0]))
    p = path(lambda x, t: turn(x) - g*x, x0, 60)
    r["2_drain_only_swing_end"] = float(swing(p[-1]))
    r["2_expected"] = float(swing(x0)*np.exp(-g*60))
    f3 = np.array([1., 0, 0])
    p = path(lambda x, t: turn(x) - g*x + f3, x0, 120)
    r["3_steady_feed_speed_end"] = float(np.linalg.norm(p[-1] - p[-2])/dt)
    r["3_rest_point_size"] = float(np.linalg.norm(p[-1]))

    def fed(x, t):  # feed grows the swing, less so the bigger it is
        y = x - x.mean()
        return turn(x) - g*x + 0.5*y/(1 + y@y)
    ps = [path(fed, s, 200) for s in (x0, x1)]
    r["4_loop_sizes_two_starts"] = [float(swing(p[-1])) for p in ps]
    k = round(P/dt); tail = ps[0][-1001:]
    r["4_repeat_error"] = float(np.linalg.norm(path(fed, tail[-1], P, P/2000)[-1] - tail[-1]))

    def cycle(z, t):  # z = (a,h,b,store); the store gets the drained energy, feeds it back
        x, R = z[:3], z[3]; y = x - x.mean(); gain = 0.1*R
        return np.append(turn(x) - g*y + gain*y, 2*(g - gain)*(y@y))
    z = path(cycle, np.append(x0, 6.0), 200)
    tot = swing(z)**2 + z[:, 3]
    r["5_total_drift"] = float(np.ptp(tot)); r["5_swing_end"] = float(swing(z[-1]))
    r["5_repeat_error"] = float(np.linalg.norm(path(cycle, z[-1], P, P/2000)[-1] - z[-1]))

    beat = 2.3  # not the triad's own period (3.63)
    def band(x, t):
        return turn(x) - g*x + np.array([1., -1, 0])*np.cos(2*np.pi*t/beat)
    d = beat/500
    ps = [path(band, s, 60*beat, d) for s in (x0, x1)]
    r["6_repeats_with_beat_error"] = float(np.linalg.norm(ps[0][-1] - ps[0][-501]))
    r["6_two_starts_apart_at_end"] = float(np.linalg.norm(ps[0][-1] - ps[1][-1]))
    return r


# ---------- cases 7 to 10: many random settings ----------
def draw(n, seed):
    q = np.random.default_rng(seed)
    A = q.normal(size=(n, 3, 3)); M = (A + A.transpose(0, 2, 1))/2
    g = q.uniform(.05, .5, n); R = q.uniform(1, 10, n)
    d = q.normal(size=(n, 3)); d /= np.linalg.norm(d, axis=1, keepdims=True)
    # drains differ a little between a, h and b ("uneven"), same average as "even"
    u = q.uniform(.3, 1.7, (n, 3)); u /= u.mean(1, keepdims=True)
    return dict(M=M, g=g[:, None]*np.ones((1, 3)), gu=g[:, None]*u,
                F=(R*g)[:, None]*d, x0=q.normal(size=(n, 3)))


def lyap(M, g, F, x, w=1.0, dt=.005, settle=150, T=300, seed=0):
    """Largest Lyapunov exponent per setting. Runaways (|x|>200) give inf."""
    v = np.random.default_rng(seed).normal(size=x.shape)
    v /= np.linalg.norm(v, axis=1, keepdims=True)
    cr = lambda p, q: np.stack([p[:, 1]*q[:, 2]-p[:, 2]*q[:, 1], p[:, 2]*q[:, 0]-p[:, 0]*q[:, 2],
                                p[:, 0]*q[:, 1]-p[:, 1]*q[:, 0]], 1)
    mv = lambda y: np.einsum("nij,nj->ni", M, y)
    n = len(x); s = np.zeros(n); out = np.zeros(n, bool)

    def f(z, t):
        y, u = z[:n], z[n:]; W = w*AX + mv(y)
        return np.concatenate([cr(W, y) - g*y + F, cr(mv(u), y) + cr(W, u) - g*u])
    z = np.concatenate([x, v]); half = np.zeros(n)
    N0, N = round(settle/dt), round((settle + T)/dt)
    for i in range(N):
        z = rk4(f, z, 0, dt)
        if i % 10 == 9:
            L = np.linalg.norm(z[n:], axis=1); z[n:] /= L[:, None]
            if i >= N0:
                s += np.log(L)
            if i == (N0 + N)//2 // 10*10 + 9:
                half = s.copy()
            bad = ~(np.linalg.norm(z[:n], axis=1) < 200); out |= bad
            z[:n][out] = 0; z[n:][out] = 1
    s[out] = np.inf; half[out] = np.inf
    return s/T, half/(T/2), np.linalg.norm(z[:n], axis=1)


def job(a):
    name, seed, n = a
    p = draw(n, seed); zero = np.zeros_like(p["M"])
    M, g, F, kw = p["M"], p["gu"], p["F"], {}
    if name == "7_even_drain": g = p["g"]
    if name == "8_no_feed": F = 0*F
    if name == "9_no_steering": M = zero
    if name == "10_no_drain": g = 0*g
    if name == "7_finer_step": kw = dict(dt=.0025, settle=100, T=200)
    L, H, size = lyap(M, g, F, p["x0"], **kw)
    return name, L, H, size


def lorenz_control():
    """The exponent code on a system with a known answer (Lorenz 1963: about 0.906).
    In this form Lorenz is itself: a turn + steering + uneven drain + steady feed."""
    s, r, b = 10., 28., 8/3; dt = .002
    f = lambda z, t: np.array([s*(z[1]-z[0]), z[0]*(r-z[2])-z[1], z[0]*z[1]-b*z[2],
                               s*(z[4]-z[3]), z[3]*(r-z[2])-z[0]*z[5]-z[4], z[3]*z[1]+z[0]*z[4]-b*z[5]])
    z = np.array([1., 1, 20, 1, 0, 0]); S = 0; N0, N = 5000, 105000
    for i in range(N):
        z = rk4(f, z, 0, dt); L = np.linalg.norm(z[3:]); z[3:] /= L
        if i >= N0: S += np.log(L)
    return "lorenz", S/((N-N0)*dt)


CUT = 0.02


def main():
    names = ["7_all_three", "7_even_drain", "8_no_feed", "9_no_steering", "10_no_drain", "7_finer_step"]
    with ProcessPoolExecutor() as ex:
        lz = ex.submit(lorenz_control); sc = ex.submit(simple_cases)
        got = {n: (L, H, z) for n, L, H, z in ex.map(job, [(n, 1, 400) for n in names])}
        res = {"simple": sc.result(), "lorenz_exponent": lz.result()[1]}
    new = {n: (L > CUT) & (H > CUT) & np.isfinite(L) for n, (L, H, z) in got.items()}
    for n, (L, H, z) in got.items():
        ok = np.isfinite(L)
        res[n] = dict(settings=len(L), never_repeats=int(new[n].sum()), ran_away=int((~ok).sum()),
                      largest_exponent=float(L[ok].max()) if ok.any() else None,
                      median_end_size=float(np.median(z[ok])) if ok.any() else None,
                      largest_end_size=float(z[ok].max()) if ok.any() else None)
    res["same_verdict_with_finer_step"] = int((new["7_all_three"] == new["7_finer_step"]).sum())
    (HERE/"results.json").write_text(json.dumps(res, indent=1) + "\n")

    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
