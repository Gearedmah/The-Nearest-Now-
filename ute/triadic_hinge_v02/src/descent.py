"""Descending clock laws (brief item 5).

A clock law is a sequence of tick lengths T_n in units of T0 (T_0 = 1 for
every law, so the first tick is the same everywhere). No physical units, no
G, no Planck time: every number here is a ratio.

Laws compared:
  constant     T_n = 1                         (control: no descent)
  geometric    T_n = q^n                       (v0.1's candidate, S-10)
  power        T_n = (n+1)^(-p)
  floored      T_n = f + (1 - f) q^n           (descends to a floor f > 0)
  stretched    T_n = exp(-lam n^beta)
  ascending    T_n = q^n with q > 1            (mirror: the rate descends)

v0.1 showed that a clock alone only re-times the carrier (R-18). New here:
the clock also times the observer's kicks, so it can change what the
observer generates. Two attachments:
  slaved: the carrier turns a fixed angle per tick (it keeps time with the clock)
  free:   the carrier keeps its own rate, so it turns theta0 * T_n per tick
and two kick scalings:
  fixed:  each observation gives the same twist strength kappa
  rate:   twist strength kappa * T_n (the observer acts at a rate, not per event)
"""
from __future__ import annotations

import math

import numpy as np
from scipy.special import zeta

from models import Kicked, octant
from novelty import lyap_tangent

LAWS = ("constant", "geometric", "power", "floored", "stretched", "ascending")


def durations(law: str, N: int, **p) -> np.ndarray:
    n = np.arange(N, dtype=float)
    if law == "constant":
        return np.ones(N)
    if law in ("geometric", "ascending"):
        q = p["q"]
        if law == "geometric" and not 0 < q < 1:
            raise ValueError("geometric descent needs 0 < q < 1")
        if law == "ascending" and not q > 1:
            raise ValueError("ascending needs q > 1")
        return q ** n
    if law == "power":
        return (n + 1.0) ** (-p["p"])
    if law == "floored":
        f, q = p["f"], p["q"]
        return f + (1.0 - f) * q ** n
    if law == "stretched":
        return np.exp(-p["lam"] * n ** p["beta"])
    raise KeyError(law)


def total_duration(law: str, **p) -> float:
    """Sum of all ticks (inf if it diverges). Closed forms where they exist;
    the stretched law is summed numerically with a tail bound below 1e-15."""
    if law in ("constant", "ascending", "floored"):
        return math.inf
    if law == "geometric":
        return 1.0 / (1.0 - p["q"])
    if law == "power":
        return float(zeta(p["p"])) if p["p"] > 1 else math.inf
    if law == "stretched":
        lam, beta = p["lam"], p["beta"]
        s, n = 0.0, 0
        while True:
            t = math.exp(-lam * n ** beta)
            s += t
            n += 1
            if t < 1e-17 and n > 10:
                return s
    raise KeyError(law)


def zeno_point(law: str, **p) -> float:
    """Elapsed time by which infinitely many ticks have happened (inf if never)."""
    return total_duration(law, **p)


def tick_angles(T, theta0: float, kappa: float, attach: str, scaling: str):
    """Per-tick carrier angle and kick strength."""
    T = np.asarray(T, dtype=float)
    theta = np.full_like(T, theta0) if attach == "slaved" else theta0 * T
    kap = np.full_like(T, kappa) if scaling == "fixed" else kappa * T
    return theta, kap


def run_records(model: Kicked, x0, T, theta0, kappa, attach, scaling) -> np.ndarray:
    """Octant record of one state under a clock."""
    theta, kap = tick_angles(T, theta0, kappa, attach, scaling)
    x = np.asarray(x0, dtype=float)
    out = np.empty(len(T), dtype=np.int64)
    for i in range(len(T)):
        x = model.step(x, theta[i], kap[i])
        out[i] = octant(x)
    return out


def stretch_under_clock(model: Kicked, X0, T, theta0, kappa, attach, scaling, seed=0):
    """Running sum of log stretch (nats) per tick for an ensemble of states,
    along the actual descending run (not a frozen map). Returns (N_ticks, N_states)."""
    theta, kap = tick_angles(T, theta0, kappa, attach, scaling)
    _, run = lyap_tangent(lambda x, v, th, k: model.tangent(x, v, th, k), X0, len(T),
                          transient=0, seed=seed, args_fn=lambda i: (theta[i], kap[i]))
    return run


def frozen_curve(model: Kicked, X0, thetas, kappa, n=4000, transient=500, seed=0):
    """Largest Lyapunov exponent per tick of the frozen map at each carrier
    angle (ensemble mean and fraction of states above 0.02)."""
    out = []
    for th in thetas:
        lam, _ = lyap_tangent(lambda x, v: model.tangent(x, v, th, kappa), X0, n,
                              transient=transient, seed=seed)
        out.append((float(th), float(np.mean(lam)), float(np.mean(lam > 0.02))))
    return out
