"""UTE-002: three-phase sums, their perturbations, and coupling asymmetry.

Three sinusoids at one frequency, u_j = A_j sin(theta + phi_j), j = 0, 1, 2.
Two complex numbers decide everything:

    S = sum_j A_j e^{i phi_j}          (phasor sum)
    Q = sum_j A_j^2 e^{2 i phi_j}      (squared-phasor sum)

    sum_j u_j   = Im(e^{i theta} S)               -> zero for all theta iff S = 0
    sum_j u_j^2 = sum A_j^2 / 2 - Re(e^{2i theta} Q) / 2
                                                  -> constant iff Q = 0

Three ideas are kept apart on purpose:
  * signed cancellation: sum_j u_j = 0;
  * constancy of the model energy k * sum_j u_j^2;
  * what an instrument would read, which this model does not define.
"""
from __future__ import annotations

import numpy as np
from scipy.linalg import expm

from triad import N_HAT, SQRT3, cross_matrix

SYMMETRIC_PHASES = np.array([0.0, 2 * np.pi / 3, 4 * np.pi / 3])


def signals(theta, amps, phases) -> np.ndarray:
    """u_j(theta), shape (len(theta), 3)."""
    theta = np.atleast_1d(np.asarray(theta, dtype=float))
    amps = np.asarray(amps, dtype=float)
    phases = np.asarray(phases, dtype=float)
    return amps[None, :] * np.sin(theta[:, None] + phases[None, :])


def symmetric_signals(theta, A: float = 1.0) -> np.ndarray:
    return signals(theta, [A, A, A], SYMMETRIC_PHASES)


def phasor_sums(amps, phases) -> tuple[complex, complex]:
    amps = np.asarray(amps, dtype=float)
    phases = np.asarray(phases, dtype=float)
    S = complex(np.sum(amps * np.exp(1j * phases)))
    Q = complex(np.sum(amps ** 2 * np.exp(2j * phases)))
    return S, Q


def predicted_sums(amps, phases) -> dict:
    """Analytic sizes: amplitude of the signed-sum oscillation, mean and
    oscillation amplitude of the squared sum."""
    S, Q = phasor_sums(amps, phases)
    amps = np.asarray(amps, dtype=float)
    return {
        "signed_sum_amplitude": abs(S),
        "squared_sum_mean": float(np.sum(amps ** 2) / 2.0),
        "squared_sum_oscillation": abs(Q) / 2.0,
    }


def measured_sums(amps, phases, n: int = 4096) -> dict:
    """The same three numbers, measured from samples over one full cycle."""
    theta = np.linspace(0.0, 2 * np.pi, n, endpoint=False)
    u = signals(theta, amps, phases)
    s1 = u.sum(axis=1)
    s2 = (u ** 2).sum(axis=1)
    return {
        "signed_sum_amplitude": float(0.5 * (s1.max() - s1.min())),
        "squared_sum_mean": float(s2.mean()),
        "squared_sum_oscillation": float(0.5 * (s2.max() - s2.min())),
    }


def is_balanced(amps, phases, tol: float = 1e-12) -> bool:
    """True iff S = 0 and Q = 0. Proved (docs/derivations.md, UTE-002 c):
    this holds iff the amplitudes are equal and the phases 120 degrees apart."""
    S, Q = phasor_sums(amps, phases)
    scale = max(np.sum(np.asarray(amps, float) ** 2), 1e-300)
    return abs(S) <= tol * np.sqrt(scale) and abs(Q) <= tol * scale


def equal_and_120(amps, phases, tol: float = 1e-9) -> bool:
    """Direct test of the geometric condition, independent of S and Q."""
    amps = np.asarray(amps, dtype=float)
    if np.ptp(amps) > tol * max(abs(amps).max(), 1.0):
        return False
    ph = np.sort(np.mod(phases, 2 * np.pi))
    gaps = np.diff(np.concatenate([ph, [ph[0] + 2 * np.pi]]))
    return bool(np.all(np.abs(gaps - 2 * np.pi / 3) < tol))


# ------------------------------------------------------- perturbation sweeps

def phase_offset_case(delta: float, A: float = 1.0, channel: int = 0):
    phases = SYMMETRIC_PHASES.copy()
    phases[channel] += delta
    return np.array([A, A, A]), phases


def phase_offset_prediction(delta, A: float = 1.0) -> dict:
    """One channel shifted by delta: |S| = 2A|sin(delta/2)|, |Q|/2 = A^2|sin delta|."""
    delta = np.asarray(delta, dtype=float)
    return {
        "signed_sum_amplitude": 2 * A * np.abs(np.sin(delta / 2)),
        "squared_sum_mean": np.full_like(delta, 1.5 * A * A),
        "squared_sum_oscillation": A * A * np.abs(np.sin(delta)),
    }


def amplitude_case(eps: float, A: float = 1.0, channel: int = 0):
    amps = np.array([A, A, A])
    amps[channel] *= 1.0 + eps
    return amps, SYMMETRIC_PHASES.copy()


def amplitude_prediction(eps, A: float = 1.0) -> dict:
    """One channel scaled by (1+eps): |S| = A|eps|, mean = A^2(3+2eps+eps^2)/2,
    |Q|/2 = A^2 |2eps + eps^2| / 2."""
    eps = np.asarray(eps, dtype=float)
    return {
        "signed_sum_amplitude": A * np.abs(eps),
        "squared_sum_mean": A * A * (3 + 2 * eps + eps ** 2) / 2,
        "squared_sum_oscillation": A * A * np.abs(2 * eps + eps ** 2) / 2,
    }


# Counterexamples that separate signed cancellation from constant model energy.
# S = 1 + i + sqrt2 e^{i 5pi/4} = 0, but Q = 1 - 1 + 2i = 2i.
CANCEL_NOT_CONSTANT = (np.array([1.0, 1.0, np.sqrt(2.0)]),
                       np.array([0.0, np.pi / 2, 5 * np.pi / 4]))
# Q = 1 + e^{2i pi/3} + e^{4i pi/3} = 0, but S = 1 + e^{i pi/3} + e^{2i pi/3} = 1 + i sqrt3.
CONSTANT_NOT_CANCEL = (np.array([1.0, 1.0, 1.0]),
                       np.array([0.0, np.pi / 3, 2 * np.pi / 3]))


def single_channel_readings(A: float = 1.0, n: int = 4096) -> dict:
    """A toy 'instrument' that averages one channel over a cycle reads 0, while
    the mean square of that channel is A^2/2. Which reading (if any) is
    physical is not decided by the model."""
    theta = np.linspace(0.0, 2 * np.pi, n, endpoint=False)
    u0 = symmetric_signals(theta, A)[:, 0]
    return {"time_average": float(u0.mean()), "mean_square": float((u0 ** 2).mean())}


# ------------------------------------------------------- coupling asymmetry

def skew_generator(c) -> np.ndarray:
    """Unequal but skew-symmetric couplings, generator [c]x:
      da = c2*b - c3*h,  dh = c3*a - c1*b,  db = c1*h - c2*a.
    c = (1,1,1) is the spec's model. (Assumption B-03.)"""
    return cross_matrix(c)


def circulant_generator(eps: float) -> np.ndarray:
    """Cyclic but non-skew couplings (assumption B-04):
      da = b - (1+eps)h,  dh = a - (1+eps)b,  db = h - (1+eps)a."""
    e = 1.0 + eps
    return np.array([[0.0, -e, 1.0], [1.0, 0.0, -e], [-e, 1.0, 0.0]])


def evolve(G, x0, tau, omega: float = 1.0) -> np.ndarray:
    tau = np.atleast_1d(np.asarray(tau, dtype=float))
    x0 = np.asarray(x0, dtype=float)
    return np.array([expm(omega * t * G) @ x0 for t in tau])


def skew_component_waves(c, x0, omega: float = 1.0):
    """Rotation about c_hat at rate omega|c|. Each component is
    offset_j + amp_j cos(Omega tau - lag_j). Returns (Omega, offset, amp, lag)."""
    c = np.asarray(c, dtype=float)
    x0 = np.asarray(x0, dtype=float)
    norm_c = np.linalg.norm(c)
    ch = c / norm_c
    par = np.dot(ch, x0) * ch
    perp = x0 - par
    w = np.cross(ch, x0)
    amp = np.sqrt(perp ** 2 + w ** 2)
    lag = np.arctan2(w, perp)  # x_j = par_j + perp_j cos + w_j sin = par_j + amp_j cos(Om tau - lag_j)
    return omega * norm_c, par, amp, lag


def fit_waves(tau, x, Omega: float):
    """Least-squares fit of offset + alpha cos + beta sin at a known frequency;
    independent of the analytic formula above."""
    tau = np.asarray(tau, dtype=float)
    D = np.stack([np.ones_like(tau), np.cos(Omega * tau), np.sin(Omega * tau)], axis=1)
    coef, *_ = np.linalg.lstsq(D, x, rcond=None)
    offset, alpha, beta = coef
    return offset, np.hypot(alpha, beta), np.arctan2(beta, alpha)


def circulant_prediction(eps: float, x0, tau, omega: float = 1.0) -> np.ndarray:
    """Exact solution for the circulant family: the (1,1,1) part decays as
    e^{-eps omega tau}; the neutral-sum part rotates about (1,1,1) at rate
    sqrt3 (2+eps) omega / 2 and grows as e^{eps omega tau / 2}."""
    tau = np.atleast_1d(np.asarray(tau, dtype=float))
    x0 = np.asarray(x0, dtype=float)
    par = np.dot(N_HAT, x0) * N_HAT
    perp = x0 - par
    w = np.cross(N_HAT, perp)
    th = SQRT3 * (2 + eps) * omega * tau / 2
    grow = np.exp(eps * omega * tau / 2)
    return (np.exp(-eps * omega * tau)[:, None] * par[None, :]
            + grow[:, None] * (np.cos(th)[:, None] * perp[None, :] + np.sin(th)[:, None] * w[None, :]))


def invariant_report(G, x0, tau, omega: float = 1.0) -> dict:
    """Which of the spec's two invariants survive under generator G."""
    x = evolve(G, x0, tau, omega)
    lin = x.sum(axis=1)
    quad = (x * x).sum(axis=1)
    return {
        "max_abs_change_sum": float(np.max(np.abs(lin - lin[0]))),
        "max_rel_change_sq": float(np.max(np.abs(quad - quad[0])) / quad[0]),
        "skew_symmetric": bool(np.allclose(G, -G.T)),
    }
