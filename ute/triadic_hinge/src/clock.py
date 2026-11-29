"""UTE-003: synchronization (clock) laws.

A clock law is a sequence of cycle durations T_0, T_1, ... in units of T0.
No physical units are assigned (assumption B-08): T0 is a free scale and every
result below is either proportional to T0 or independent of it.

Fixed ratio:   T_{n+1} = q T_n      (geometric; the spec's candidate, S-10)
Varying ratio: T_{n+1} = q_n T_n    (power law, seeded random ratio, any sequence)

One cycle is 360 degrees of phase. That fixes phase per cycle, not the length
of a cycle in seconds.
"""
from __future__ import annotations

import numpy as np
from scipy.integrate import solve_ivp
from scipy.special import zeta

from triad import M, SQRT3, analytic, quadratic_invariant, linear_invariant

# ------------------------------------------------------------ fixed ratio

def durations_constant(N: int, T0: float = 1.0) -> np.ndarray:
    """q = 1: every cycle the same length. The control case."""
    return np.full(N, float(T0))


def durations_geometric(N: int, q: float, T0: float = 1.0) -> np.ndarray:
    """T_n = T0 q^n, n = 0 .. N-1. Fixed ratio q > 0 (q < 1 contracts, q > 1 expands)."""
    if q <= 0:
        raise ValueError("q must be positive")
    return T0 * q ** np.arange(N, dtype=float)


def partial_sum_geometric(N, q: float, T0: float = 1.0):
    """Closed form of sum_{n<N} T0 q^n."""
    N = np.asarray(N, dtype=float)
    if q == 1.0:
        return T0 * N
    return T0 * (1.0 - q ** N) / (1.0 - q)


def total_geometric(q: float, T0: float = 1.0) -> float:
    """Total duration of infinitely many cycles: T0/(1-q) for 0<q<1, else inf."""
    if 0 < q < 1:
        return T0 / (1.0 - q)
    return np.inf


def completed_cycles_geometric(t, q: float, T0: float = 1.0):
    """Number of cycles completed by elapsed time t, closed form for 0<q<1:
    floor(log(1 - t(1-q)/T0) / log q); inf at or past the Zeno point."""
    t = np.asarray(t, dtype=float)
    t_inf = total_geometric(q, T0)
    with np.errstate(divide="ignore", invalid="ignore"):
        arg = 1.0 - t * (1.0 - q) / T0
        n = np.floor(np.log(arg) / np.log(q) + 1e-12)
    return np.where(t >= t_inf, np.inf, n)


# ---------------------------------------------------------- varying ratio

def durations_from_ratios(ratios, T0: float = 1.0) -> np.ndarray:
    """General varying-ratio law: T_0 = T0, T_{n+1} = q_n T_n."""
    ratios = np.asarray(ratios, dtype=float)
    if np.any(ratios <= 0):
        raise ValueError("ratios must be positive")
    return T0 * np.concatenate([[1.0], np.cumprod(ratios)])


def durations_power(N: int, p: float, T0: float = 1.0) -> np.ndarray:
    """T_n = T0 (n+1)^(-p). Ratio q_n = ((n+1)/(n+2))^p -> 1: a varying ratio
    that approaches the constant clock. Total is finite iff p > 1."""
    return T0 * (np.arange(N, dtype=float) + 1.0) ** (-p)


def power_ratios(N: int, p: float) -> np.ndarray:
    n = np.arange(N, dtype=float)
    return ((n + 1.0) / (n + 2.0)) ** p


def total_power(p: float, T0: float = 1.0) -> float:
    """T0 * zeta(p) for p > 1, else inf."""
    return T0 * float(zeta(p)) if p > 1 else np.inf


def power_tail_bounds(N: int, p: float, T0: float = 1.0) -> tuple[float, float]:
    """For p > 1: (N+1)^(1-p)/(p-1) <= (total - S_N)/T0 <= N^(1-p)/(p-1)."""
    return (T0 * (N + 1.0) ** (1 - p) / (p - 1), T0 * float(N) ** (1 - p) / (p - 1))


def durations_random_ratio(N: int, q_lo: float, q_hi: float, seed: int, T0: float = 1.0):
    """Seeded random ratios q_n ~ U[q_lo, q_hi]. Returns (durations, ratios).
    With q_hi < 1 the total lies between T0/(1-q_lo) and T0/(1-q_hi)."""
    rng = np.random.default_rng(seed)
    ratios = rng.uniform(q_lo, q_hi, size=N - 1)
    return durations_from_ratios(ratios, T0), ratios


# ------------------------------------------------------------ timekeeping

def cycle_starts(durations) -> np.ndarray:
    """Elapsed time at the start of each cycle: t_0 = 0, t_n = T_0 + ... + T_{n-1}.
    Length N+1; the last entry is the end of the last cycle."""
    return np.concatenate([[0.0], np.cumsum(durations)])


def completed_cycles(t, durations) -> np.ndarray:
    """Cycles completed by elapsed time t, from the durations themselves."""
    starts = cycle_starts(durations)
    return np.searchsorted(starts[1:], np.asarray(t, dtype=float), side="right")


def phase_cycles(t, durations) -> np.ndarray:
    """Accumulated phase in cycles at elapsed time t, with phase advancing
    linearly inside each cycle. Multiply by 360 for degrees, 2pi for radians."""
    t = np.atleast_1d(np.asarray(t, dtype=float))
    starts = cycle_starts(durations)
    durations = np.asarray(durations, dtype=float)
    n = np.clip(np.searchsorted(starts, t, side="right") - 1, 0, len(durations) - 1)
    frac = np.clip((t - starts[n]) / durations[n], 0.0, 1.0)
    return n + frac


def phase_degrees(t, durations) -> np.ndarray:
    return 360.0 * phase_cycles(t, durations)


def instantaneous_rate(durations) -> np.ndarray:
    """Cycles per unit of T0 during each cycle: 1/T_n. Diverges for any
    contracting law with a finite total."""
    return 1.0 / np.asarray(durations, dtype=float)


# ------------------------------------------------- clock acting on the triad

def triad_under_clock(x0, durations, samples_per_cycle: int = 64,
                      rtol: float = 1e-11, atol: float = 1e-13):
    """Drive the triad with a piecewise-constant rate chosen so that the triad
    makes exactly one revolution per clock cycle:
        omega(t) = 2pi / (sqrt3 T_n)   for t in cycle n.   (assumption B-06)
    Integrated numerically, one cycle at a time. Returns (t, x)."""
    x = np.asarray(x0, dtype=float)
    ts, xs = [np.array([0.0])], [x[None, :]]
    t_start = 0.0
    for T in np.asarray(durations, dtype=float):
        w = 2 * np.pi / (SQRT3 * T)
        t_eval = t_start + np.linspace(0.0, T, samples_per_cycle + 1)[1:]
        sol = solve_ivp(lambda t, y: w * (M @ y), (t_start, t_start + T), x,
                        method="DOP853", rtol=rtol, atol=atol, t_eval=t_eval)
        ts.append(sol.t)
        xs.append(sol.y.T)
        x = sol.y[:, -1]
        t_start += T
    return np.concatenate(ts), np.concatenate(xs)


def triad_smooth_rate(x0, omega_fn, W_fn, t_end: float, n_out: int = 2001):
    """Triad with a smooth time-varying rate omega(t). The exact solution is
    exp(W(t) M) x0 with W = integral of omega (M commutes with itself), i.e.
    the constant-rate solution at the reparametrized time W(t).
    Returns (t, numerical x, exact x)."""
    t_eval = np.linspace(0.0, t_end, n_out)
    sol = solve_ivp(lambda t, y: omega_fn(t) * (M @ y), (0.0, t_end), np.asarray(x0, float),
                    method="DOP853", rtol=1e-11, atol=1e-13, t_eval=t_eval)
    exact = np.array([analytic([W_fn(t)], x0, 1.0)[0] for t in t_eval])
    return t_eval, sol.y.T, exact


def orbit_summary(x) -> dict:
    """Invariants along a trajectory: if they do not change, every state lies
    on the starting circle, whatever the clock did."""
    lin = linear_invariant(x)
    quad = quadratic_invariant(x)
    return {
        "max_abs_change_sum": float(np.max(np.abs(lin - lin[0]))),
        "max_rel_change_sq": float(np.max(np.abs(quad - quad[0])) / quad[0]),
    }
