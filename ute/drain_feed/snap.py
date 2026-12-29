#!/usr/bin/env python3
"""The hinge with a snap. See SNAP_PREDICTIONS.md.

    python3 snap.py       # about ten minutes on 4 cores; writes snap.json
"""
import json
from concurrent.futures import ProcessPoolExecutor

import numpy as np

import triangle as t
from fourth import DT, SETTLE, SPAN, recorded
from hinge import STARTS, bumped, rule
from pivot import ROUND

N, SLOTS, TURNS, HALF, FLOOR = 300, 4, 2., .5, .01


def settings():
    q = np.random.default_rng(20261231); u = q.uniform
    s = dict(T=u(.5, 30, N), n=u(2, 10, N), r=u(.05, .5, N), k=u(.05, .5, N), w=u(.1, .5, N))
    return s | dict(alike=np.repeat(u(.05, .5, (2, N)), 3, 0), differ=u(.05, .5, (6, N)))


class Snap:
    """Wraps the hinge rule. Rows of x: 6 corners, dot, one row for the starting angle,
    SLOTS rows for recent snaps. The last two kinds are 0 in x; in the carried difference
    they hold how much the starting angle and each snap's time have moved."""

    def __init__(self, f, over, begin=SETTLE, times=None, sizes=None):
        self.f, self.over, self.begin, self.times, self.sizes, self.calls, self.log = f, over, begin, times, sizes, 0, []

    def __call__(self, x, side, spoke, v, vside, vspoke):
        i, second = divmod(self.calls, 2); self.calls += 1; now = (i + second)*DT; n = x.shape[1]
        if i == 0 and not second:
            self.tau = np.full((SLOTS, n), -9.); self.amp = np.zeros((SLOTS, n)); self.next = np.zeros(n, int)
            self.turned, self.scale, self.count = np.zeros(n), np.ones(n), np.zeros(n, int)
        if not second:
            self.set = np.zeros((1 + SLOTS, n)); self.now(x, v, i, n)
        s = now - self.tau; on = (s > 0) & (s < 1)
        h = np.where(on, self.amp*(1 - np.cos(2*np.pi*s)), 0); dh = np.where(on, self.amp*2*np.pi*np.sin(2*np.pi*s), 0)
        c, dc = self.f(x[:8], side[:8], spoke[:8], v[:8], vside[:8], vspoke[:8])
        out, dout = x[:6] - spoke[6], v[:6] - vspoke[6]; c, dc = c.copy(), dc.copy()
        c[:6] += h.sum(0)*out; dc[:6] += h.sum(0)*dout - (dh*v[8:]).sum(0)*out; dc[7] = 0
        return np.concatenate([c, np.zeros((SLOTS, n))]), np.concatenate([dc, np.zeros((SLOTS, n))]) + np.concatenate([np.zeros((7, n)), self.set/DT])

    def now(self, x, v, i, n):
        """Once a step, on the true x: wind, and snap if it is time."""
        time = i*DT; z = np.stack([ROUND@x[:3], ROUND@x[3:6]]); start = i == round(self.begin/DT)
        angle = np.imag(np.stack([ROUND@v[:3], ROUND@v[3:6]])*z.conj()/(np.abs(z)**2 + 1e-300)).mean(0)/(2*np.pi)
        done = time - self.tau > 1; self.set[1:] = np.where(done, -v[8:], 0)
        if start: self.set[0] = angle - v[7]
        elif i < round(self.begin/DT): self.set[0] = -v[7]
        if time > self.begin + DT/2:
            if self.times is None:
                step = np.angle(z*self.z.conj()).mean(0)/(2*np.pi); self.turned += step; limit = np.full(n, TURNS)
                go = np.abs(self.turned) >= limit; sign = np.sign(self.turned)
                speed = np.where(np.abs(step) > 1e-3*DT, step/DT, 1e-3*np.where(step < 0, -1, 1))
                tau = time - np.minimum((np.abs(self.turned) - limit)/np.abs(speed), DT); size = self.scale
                moved = -(angle - v[7])/speed
            else:
                k = np.minimum(self.count, self.times.shape[0] - 1); ix = np.arange(n)
                tau, size = self.times[k, ix], self.sizes[k, ix]; go = (self.count < self.times.shape[0]) & (time >= tau); moved = 0*tau
            for j in np.flatnonzero(go):
                m = self.next[j]; self.tau[m, j], self.amp[m, j] = tau[j], size[j]; self.set[1 + m, j] = moved[j] - v[8 + m, j]
                self.next[j] = (m + 1) % SLOTS; self.count[j] += 1; self.log.append((j, tau[j], size[j]))
                if self.times is None:
                    self.turned[j] -= sign[j]*limit[j]; self.scale[j] *= HALF
                    if self.scale[j] < FLOOR and self.over: self.scale[j] = 1
        self.z = z

    def lists(self, n):
        """Snap times and sizes, one column per setting, padded with infinity."""
        by = [[(a, b) for j, a, b in self.log if j == k] for k in range(n)]; m = max(1, max(map(len, by)))
        T, A = np.full((m, n), np.inf), np.zeros((m, n))
        for k, r in enumerate(by):
            if r: T[:len(r), k], A[:len(r), k] = np.array(r).T
        return T, A


def walk(f, mode, T, span):
    keep = []; x0 = np.zeros((8 + SLOTS, len(T))); x0[:8] = np.array(STARTS[mode])[:, None]
    L, h1, h2, *_ = t.run(recorded(f, keep), x0, T, DT, SETTLE, span)
    X = np.array(keep)[:, :7]; ok = np.isfinite(X).all((0, 1)) & (np.abs(X).max((0, 1)) < 1e3)
    return X, ok & np.isfinite(L) & (h1 > t.CUT) & (h2 > t.CUT), ok


def job(a):
    version, corners, mode = a; s = settings(); T = s["T"]
    base = lambda: rule(True, s[corners], s["n"], s["r"], s["k"], s["w"]); over = version == "starts_over"
    make = lambda **k: Snap(base(), over, begin=1e9 if version == "plain" else SETTLE, **k)
    f = make(); X, new, ok = walk(f, mode, T, SPAN); times, sizes = f.lists(N); A, B = X[:, :3], X[:, 3:6]
    move = ok & (np.ptp(A[-600:], axis=0).max(0) > 1e-3) & (np.ptp(B[-600:], axis=0).max(0) > 1e-3)
    sw = [np.sqrt(S.var(0).mean(0)) for S in (A, B)]; clock = SETTLE + .5*np.arange(len(X)); still = np.zeros(N, bool)
    for j in np.flatnonzero(move):
        away = np.ones(len(X), bool)
        for a0 in times[np.isfinite(times[:, j]), j]: away &= ~((clock >= a0) & (clock < a0 + 5))
        still[j] = away.sum() >= 200 and X[away, 6, j].std() <= min(sw[0][j], sw[1][j])/4
    Y = walk(bumped(make()), mode, T, 620)[0]; far = np.zeros(N)
    for j in range(N):
        m = min(len(Y), 1 + int(np.ceil(20*T[j]/.5))); far[j] = np.sqrt(((Y[:m, :3, j] - X[:m, :3, j])**2).mean())/(sw[0][j] + 1e-300)
    snaps = np.isfinite(times).sum(0); c = lambda v: int(v.sum()); carry = still & (far >= .1)
    out = dict(both_move=c(move), breaks=c(~ok), still=c(still), still_carries=c(carry), never_repeats=c(new),
               ever_snaps=c(snaps > 0), snaps_after_2100=c((np.where(np.isfinite(times), times, 0) > 2100).any(0)),
               middle_number_of_snaps=float(np.median(snaps)), still_carries_never_repeats=c(carry & new))
    if version != "plain":
        q = np.random.default_rng(8); R = np.sort(np.where(np.isfinite(times), q.uniform(SETTLE + 1, SETTLE + SPAN - 1, times.shape), np.inf), 0)
        Z = walk(make(times=R, sizes=sizes), mode, T, SPAN); out |= dict(random_never_repeats=c(Z[1]), random_breaks=c(~Z[2]))
    return a, out


def main():
    two = ("late", "other_start"); versions = ("half_life", "starts_over")
    jobs = [(v, "alike", m) for v in versions + ("plain",) for m in two] + [(v, "differ", "late") for v in versions + ("plain",)]
    with ProcessPoolExecutor(4) as ex: got = dict(ex.map(job, jobs))
    out = {", ".join(k): r for k, r in got.items()}; P = [got["plain", "alike", m] for m in two]; out["verdict"] = {}
    for v in versions:
        S = [got[v, "alike", m] for m in two]
        out["verdict"][v] = {"1_pin_still": all(s["still"] >= 150 for s in S), "2_carries": all(s["still_carries"] >= max(1, s["still"]/2) for s in S),
                             "3_room_for_new": all(s["never_repeats"] >= p["never_repeats"] + 15 for s, p in zip(S, P)),
                             "4_more_than_jolts": all(s["never_repeats"] >= s["random_never_repeats"] + 15 for s in S),
                             "5_goes_on": all(s["snaps_after_2100"] >= max(1, s["ever_snaps"]/2) for s in S)}
    (t.HERE/"snap.json").write_text(json.dumps(out, indent=1) + "\n")
    for k, v in out.items(): print(k, json.dumps(v))


if __name__ == "__main__":
    main()
