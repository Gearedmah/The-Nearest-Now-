"""Observer-feedback and state-dependent couplings (brief item 2).

Every model moves the state x = (a, h, b) only by rotations: dx/dtau = n x x,
with an axis n that may depend on the state, on the observer's memory, or on
observation events. n x x is perpendicular to x for any n, so the model
energy a^2 + h^2 + b^2 is conserved exactly; every step below is an exact
rotation, so it is kept to rounding. The observer steers; it does no work.

Map models advance one observation interval. Continuous models advance a
step h of the dimensionless time tau. Nothing has physical units.

IDs follow docs/plan.md: O1 passive recorder, O2s rate-modulated carrier,
O2c tilt-coupled (continuous), O3k kicked shear, O3q kicked quantized,
O4v verifier, O5m memory, O6r random kicks. O0 is v0.1 itself (rotations.v01).
"""
from __future__ import annotations

import numpy as np
from scipy.integrate import quad

from history import History
from rotations import E_H, N_HAT, SQRT3, carrier, rot_matrix, rotate


def octant(x) -> np.ndarray:
    """Coarse record of a state: the signs of (a, h, b) as a symbol 0..7."""
    x = np.asarray(x, dtype=float)
    return (4 * (x[..., 0] > 0) + 2 * (x[..., 1] > 0) + (x[..., 2] > 0)).astype(np.int64)


def quantize(u, levels: int) -> np.ndarray:
    """Finite-resolution reading of u in [-1, 1]: the centre of one of `levels`
    equal bins."""
    u = np.asarray(u, dtype=float)
    i = np.clip(np.floor((u + 1.0) * 0.5 * levels), 0, levels - 1)
    return -1.0 + (i + 0.5) * 2.0 / levels


def _component(y, e):
    """u = (y . e)/|y| and |y|, for one state or an ensemble."""
    r = np.linalg.norm(y, axis=-1)
    return np.sum(y * e, axis=-1) / r, r


# ------------------------------------------------------------- map models

class Kicked:
    """O3k (levels=None) and O3q (levels=M).

    One observation interval: the carrier turns the state by theta about
    (1,1,1); then the observer reads u = (y . e)/|y| and turns the state about
    its own axis e by kappa * u (O3k), or by kappa * quantize(u, M) (O3q, the
    observer acts only on its coarse record). With e perpendicular to (1,1,1)
    and theta = pi/2 this is the classical kicked top of Haake, Kus and Scharf
    (1987)."""

    def __init__(self, theta: float, kappa: float, axis=E_H, levels: int | None = None):
        self.theta, self.kappa, self.levels = float(theta), float(kappa), levels
        self.e = np.asarray(axis, dtype=float) / np.linalg.norm(axis)

    def angle(self, y, kappa=None):
        k = self.kappa if kappa is None else kappa
        u, _ = _component(y, self.e)
        if self.levels is not None:
            u = quantize(u, self.levels)
        return k * u

    def step(self, x, theta=None, kappa=None):
        th = self.theta if theta is None else theta
        y = carrier(x, th)
        return rotate(y, self.e, self.angle(y, kappa))

    def tangent(self, x, v, theta=None, kappa=None):
        """Advance a state and a tangent vector together (exact Jacobian).
        Works for one state (3,) or an ensemble (N, 3)."""
        th = self.theta if theta is None else theta
        k = self.kappa if kappa is None else kappa
        y, w = carrier(x, th), carrier(v, th)          # the carrier is linear
        phi = self.angle(y, k)
        y2, w2 = rotate(y, self.e, phi), rotate(w, self.e, phi)
        if self.levels is None:                        # quantized angle: no gradient
            u, r = _component(y, self.e)
            r_ = r[..., None] if np.ndim(r) else r
            u_ = u[..., None] if np.ndim(u) else u
            grad = k * (self.e - u_ * y / r_) / r_     # d(phi)/dy
            gw = np.sum(grad * w, axis=-1, keepdims=np.ndim(w) > 1)
            w2 = w2 + np.cross(self.e, y2) * gw
        return y2, w2

    def jacobian(self, x, theta=None, kappa=None) -> np.ndarray:
        """3x3 Jacobian of one step at one state (for tests)."""
        return np.stack([self.tangent(x, ei, theta, kappa)[1] for ei in np.eye(3)], axis=1)


class RandomKicks:
    """O6r: after each carrier interval, a rigid turn about e by +kappa0 or
    -kappa0, chosen by a seeded fair coin. Input entropy: exactly 1 bit per
    observation. The coins are outside input: whatever the record gains comes
    from them."""

    def __init__(self, theta: float, kappa0: float, axis=E_H):
        self.theta, self.kappa0 = float(theta), float(kappa0)
        self.e = np.asarray(axis, dtype=float) / np.linalg.norm(axis)

    @staticmethod
    def coins(n: int, seed: int) -> np.ndarray:
        return np.random.default_rng(seed).choice(np.array([-1.0, 1.0]), size=n)

    def step(self, x, coin: float):
        return rotate(carrier(x, self.theta), self.e, coin * self.kappa0)

    def tangent(self, x, v, coin: float):
        return self.step(x, coin), self.step(v, coin)   # rigid: same map on v

    def run(self, x0, coins) -> np.ndarray:
        X = np.empty((len(coins) + 1, 3))
        X[0] = x0
        for i, c in enumerate(coins):
            X[i + 1] = self.step(X[i], c)
        return X


class Verifier:
    """O4v: the spec's verification loop, as a rigid observer. After each
    carrier interval it records the octant symbol in an append-only History.
    If the last L symbols repeat a pattern already in the history, it gives a
    rigid kick (turn about e by kappa0) to break the repeat; otherwise it
    does nothing. History-dependent, but every action is an isometry."""

    def __init__(self, theta: float, kappa0: float, L: int, axis=E_H):
        self.theta, self.kappa0, self.L = float(theta), float(kappa0), int(L)
        self.e = np.asarray(axis, dtype=float) / np.linalg.norm(axis)

    def run(self, x0, n: int):
        hist = History()
        X = np.empty((n + 1, 3))
        X[0] = x0
        kicks = np.zeros(n, dtype=bool)
        for i in range(n):
            y = carrier(X[i], self.theta)
            hist.append(int(octant(y)), float(i + 1))
            if hist.last_pattern_seen_before(self.L):
                y = rotate(y, self.e, self.kappa0)
                kicks[i] = True
            X[i + 1] = y
        return X, hist, kicks


def passive_record(x0, theta: float, n: int):
    """O1: the v0.1 carrier, observed every theta of phase, every reading
    appended to a History. No feedback: the accumulation-only null."""
    hist = History()
    X = np.empty((n + 1, 3))
    X[0] = x0
    for i in range(n):
        X[i + 1] = carrier(X[i], theta)
        hist.append(int(octant(X[i + 1])), float(i + 1))
    return X, hist


# -------------------------------------------------------- continuous models

class RateModulated:
    """O2s: the carrier with a state-dependent rate, axis fixed:
        dx/dtau = omega (1 + beta u(x)) (1,1,1) x x,   u = (x . e)/|x|.
    Both invariants (a+h+b and a^2+h^2+b^2) are kept, so the state stays on
    v0.1's circle. Integrated by a Lie midpoint step: each step is a rotation
    about (1,1,1)."""

    def __init__(self, omega: float, beta: float, axis=E_H):
        if abs(beta) >= 1:
            raise ValueError("|beta| < 1 keeps the rate positive")
        self.omega, self.beta = float(omega), float(beta)
        self.e = np.asarray(axis, dtype=float) / np.linalg.norm(axis)

    def rate(self, x):
        u, _ = _component(x, self.e)
        return SQRT3 * self.omega * (1.0 + self.beta * u)

    def step(self, x, h: float):
        xm = carrier(x, 0.5 * h * self.rate(x))
        return carrier(x, h * self.rate(xm))

    def rhs(self, x):
        return self.rate(x) / SQRT3 * np.cross(np.ones(3), x)

    def rhs_batch(self, X):
        return (self.rate(X) / SQRT3)[:, None] * np.cross(np.ones(3), X)

    def jvp_batch(self, X, V):
        u, r = _component(X, self.e)
        grad = (self.e - u[:, None] * X / r[:, None]) / r[:, None]
        gv = np.sum(grad * V, axis=1, keepdims=True)
        one = np.ones(3)
        return (self.rate(X) / SQRT3)[:, None] * np.cross(one, V) + self.omega * self.beta * gv * np.cross(one, X)

    def jac(self, x) -> np.ndarray:
        return np.stack([self.jvp_batch(x[None, :], ei[None, :])[0] for ei in np.eye(3)], axis=1)

    def period(self, x0) -> float:
        """Exact period by quadrature along the circle (independent of `step`)."""
        val, _ = quad(lambda ph: 1.0 / self.rate(carrier(x0, ph)), 0.0, 2 * np.pi,
                      epsabs=1e-13, epsrel=1e-13, limit=200)
        return val


class TiltCoupled:
    """O2c: continuous state-dependent coupling, energy only:
        dx/dtau = (omega (1,1,1) + kappa u(x) e) x x,   u = (x . e)/|x|.
    The axis tilts toward e in proportion to what the observer reads. This is
    the continuous (LMG-type) limit of the kicked observer. Integrated by
    Strang splitting into two exact rotations (the twist about e keeps u)."""

    def __init__(self, omega: float, kappa: float, axis=E_H):
        self.omega, self.kappa = float(omega), float(kappa)
        self.e = np.asarray(axis, dtype=float) / np.linalg.norm(axis)

    def step(self, x, h: float):
        th = SQRT3 * self.omega * h
        y = carrier(x, 0.5 * th)
        u, _ = _component(y, self.e)
        y = rotate(y, self.e, self.kappa * u * h)
        return carrier(y, 0.5 * th)

    def rhs(self, x):
        u, _ = _component(x, self.e)
        A = self.omega * np.ones(3) + self.kappa * u * self.e
        return np.cross(A, x)

    def rhs_batch(self, X):
        u, _ = _component(X, self.e)
        A = self.omega * np.ones(3) + self.kappa * u[:, None] * self.e
        return np.cross(A, X)

    def jvp_batch(self, X, V):
        """J(x) v for each row, without forming J."""
        u, r = _component(X, self.e)
        A = self.omega * np.ones(3) + self.kappa * u[:, None] * self.e
        grad = (self.e - u[:, None] * X / r[:, None]) / r[:, None]
        gv = np.sum(grad * V, axis=1, keepdims=True)
        return np.cross(A, V) + self.kappa * gv * np.cross(self.e, X)

    def jac(self, x) -> np.ndarray:
        r = np.linalg.norm(x)
        u = x @ self.e / r
        A = self.omega * np.ones(3) + self.kappa * u * self.e
        grad = (self.e - u * x / r) / r
        Ax = np.array([[0, -A[2], A[1]], [A[2], 0, -A[0]], [-A[1], A[0], 0]])
        return Ax + self.kappa * np.outer(np.cross(self.e, x), grad)


class Memory:
    """O5m: continuous feedback from a running memory m of past states:
        dx/dtau = (omega (1,1,1) + kappa m) x x
        dm/dtau = (x - m) / mu
    m is a record (an exponentially weighted WAS), not energy; the model
    energy is still |x|^2 and is conserved exactly. Integrated by Strang
    splitting: exact relaxation of m, exact rotation of x."""

    def __init__(self, omega: float, kappa, mu):
        # kappa, mu: scalars, or arrays of shape (N, 1) to run a sweep as one ensemble
        self.omega = float(omega)
        self.kappa, self.mu = np.asarray(kappa, dtype=float), np.asarray(mu, dtype=float)

    def step(self, z, h: float):
        z = np.asarray(z, dtype=float)
        x, m = z[..., :3], z[..., 3:]
        d = np.exp(-0.5 * h / self.mu)
        m = x + (m - x) * d
        W = self.omega * np.ones(3) + self.kappa * m
        wn = np.linalg.norm(W, axis=-1, keepdims=True)
        x = rotate(x, W / wn, (wn * h)[..., 0] if np.ndim(wn) > 1 else float(wn[0] * h))
        m = x + (m - x) * d
        return np.concatenate([x, m], axis=-1)

    def rhs(self, z):
        x, m = z[:3], z[3:]
        W = self.omega * np.ones(3) + self.kappa * m
        return np.concatenate([np.cross(W, x), (x - m) / self.mu])

    def rhs_batch(self, Z):
        x, m = Z[:, :3], Z[:, 3:]
        W = self.omega * np.ones(3) + self.kappa * m
        return np.concatenate([np.cross(W, x), (x - m) / self.mu], axis=1)

    def jvp_batch(self, Z, V):
        x, m = Z[:, :3], Z[:, 3:]
        vx, vm = V[:, :3], V[:, 3:]
        W = self.omega * np.ones(3) + self.kappa * m
        return np.concatenate([np.cross(W, vx) + self.kappa * np.cross(vm, x),
                               (vx - vm) / self.mu], axis=1)

    def jac(self, z) -> np.ndarray:
        x, m = z[:3], z[3:]
        W = self.omega * np.ones(3) + self.kappa * m
        cx = lambda c: np.array([[0, -c[2], c[1]], [c[2], 0, -c[0]], [-c[1], c[0], 0]])
        J = np.zeros((6, 6))
        J[:3, :3] = cx(W)
        J[:3, 3:] = -self.kappa * cx(x)
        J[3:, :3] = np.eye(3) / self.mu
        J[3:, 3:] = -np.eye(3) / self.mu
        return J


def matrix_of_step(step, x, eps: float = 1e-6) -> np.ndarray:
    """Finite-difference Jacobian of any step (an independent check)."""
    x = np.asarray(x, dtype=float)
    cols = []
    for i in range(len(x)):
        d = np.zeros_like(x)
        d[i] = eps
        cols.append((step(x + d) - step(x - d)) / (2 * eps))
    return np.stack(cols, axis=1)


__all__ = ["octant", "quantize", "Kicked", "RandomKicks", "Verifier", "passive_record",
           "RateModulated", "TiltCoupled", "Memory", "matrix_of_step", "rot_matrix"]
