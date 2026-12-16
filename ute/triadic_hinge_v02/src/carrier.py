"""Carrier versus information (brief item 1).

Carrier: the part of a sampled trajectory predicted by one fixed rotation
(fitted axis, fitted angle per sample). Modulation: what is left after
removing it. Information: what the record contains that cannot be predicted,
measured in novelty.py as an entropy rate. A modulation can be large and
still carry no information (if it is a fixed function of the carrier phase),
and a carrier's visited states can stay exactly the same while a message
rides on its timing. Both are shown here.
"""
from __future__ import annotations

import numpy as np

from rotations import N_HAT, SQRT3, carrier


def fit_rotation(X) -> np.ndarray:
    """Best single rotation R with X[n+1] ~ R X[n] (Kabsch / orthogonal
    Procrustes on consecutive samples)."""
    X = np.asarray(X, dtype=float)
    H = X[:-1].T @ X[1:]                 # sum of x_n x_{n+1}^T
    U, _, Vt = np.linalg.svd(H)
    d = np.sign(np.linalg.det(Vt.T @ U.T))
    return Vt.T @ np.diag([1.0, 1.0, d]) @ U.T


def rotation_axis_angle(R):
    """Axis (unit) and angle in [0, pi] of a rotation matrix."""
    ang = np.arccos(np.clip((np.trace(R) - 1.0) / 2.0, -1.0, 1.0))
    ax = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]])
    nrm = np.linalg.norm(ax)
    return (ax / nrm if nrm > 0 else np.array([0.0, 0.0, 1.0])), float(ang)


def carrier_residual(X) -> dict:
    """One-step prediction residual after removing the fitted carrier.
    For the v0.1 triad sampled at any fixed interval, it is zero to rounding."""
    X = np.asarray(X, dtype=float)
    R = fit_rotation(X)
    pred = X[:-1] @ R.T
    res = X[1:] - pred
    scale = np.sqrt(np.mean(np.sum(X * X, axis=1)))
    axis, ang = rotation_axis_angle(R)
    return {
        "R": R, "axis": axis, "angle": ang,
        "residual": res,
        "rms_residual_rel": float(np.sqrt(np.mean(np.sum(res * res, axis=1))) / scale),
    }


# ------------------------------------------------- a message on the carrier

def phase_about_carrier(X, x_ref) -> np.ndarray:
    """Unwrapped carrier phase of each state, measured about (1,1,1) from a
    reference state (all states on one carrier circle)."""
    X = np.asarray(X, dtype=float)
    p = x_ref - np.dot(x_ref, N_HAT) * N_HAT
    p /= np.linalg.norm(p)
    q = np.cross(N_HAT, p)
    Y = X - np.outer(X @ N_HAT, N_HAT)
    return np.unwrap(np.arctan2(Y @ q, Y @ p))


def fm_transmit(x0, bits, omega: float = 1.0, beta: float = 0.25,
                slot: float = 1.0, samples_per_slot: int = 32):
    """Carry a bit string on the v0.1 carrier by changing its rate:
    bit 1 -> omega (1 + beta), bit 0 -> omega (1 - beta), each for `slot` of
    tau. The axis never changes, so a+h+b and a^2+h^2+b^2 are those of x0
    throughout: every state is on x0's v0.1 circle whatever the message.
    Returns external-clock times t, states X (sampled every slot/samples),
    and the phase-mark record (state each time the phase crosses a multiple
    of 2pi/samples_per_slot, i.e. sampled by the carrier's own clock)."""
    bits = np.asarray(bits, dtype=int)
    dt = slot / samples_per_slot
    t, X, phase = [0.0], [np.asarray(x0, float)], [0.0]
    for b in bits:
        w = omega * (1.0 + beta if b else 1.0 - beta)
        for _ in range(samples_per_slot):
            phase.append(phase[-1] + SQRT3 * w * dt)
            X.append(carrier(x0, phase[-1]))      # exact: no stepping error
            t.append(t[-1] + dt)
    phase = np.array(phase)
    # the carrier's own clock: a mark every fixed phase step
    mark = 2 * np.pi / samples_per_slot
    marks = np.arange(0.0, phase[-1], mark)
    X_marks = np.array([carrier(x0, m) for m in marks])
    return np.array(t), np.array(X), X_marks


def fm_receive(t, X, x0, omega: float = 1.0, slot: float = 1.0) -> np.ndarray:
    """Read the bits back from states stamped with an external clock: the phase
    advance over each slot is above or below the unmodulated advance."""
    ph = phase_about_carrier(X, x0)
    n_slots = int(round(t[-1] / slot))
    idx = np.searchsorted(t, np.arange(n_slots + 1) * slot - 1e-12)
    adv = np.diff(ph[idx])
    return (adv > SQRT3 * omega * slot).astype(int)


def fm_receive_from_marks(X_marks, n_bits: int, x0) -> np.ndarray:
    """Try to read the bits from the carrier-clock record alone (no external
    times). The record is the same sequence of states for every message, so
    the best any reader can do is a fixed guess."""
    # whatever rule is used, it is a function of X_marks only; X_marks depends
    # on the message only through its length. Use the same rule as above with
    # sample index standing in for time.
    ph = phase_about_carrier(X_marks, x0)
    per = max(1, len(ph) // max(n_bits, 1))
    adv = np.array([ph[min((i + 1) * per, len(ph) - 1)] - ph[i * per] for i in range(n_bits)])
    return (adv > np.median(adv)).astype(int)
