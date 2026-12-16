"""Exact rotations, and the v0.1 carrier imported read-only as the control.

Every v0.2 coupling moves the state x = (a, h, b) by rotations only, so the
model energy E = a^2 + h^2 + b^2 is unchanged to rounding by every step.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

V01_SRC = Path(__file__).resolve().parents[2] / "triadic_hinge" / "src"
if str(V01_SRC) not in sys.path:
    sys.path.append(str(V01_SRC))

import triad as v01  # noqa: E402  (v0.1, unmodified: the control)

SQRT3 = np.sqrt(3.0)
N_HAT = np.array([1.0, 1.0, 1.0]) / SQRT3          # the carrier axis of v0.1
E_H = np.array([0.0, 1.0, 0.0])                    # the h channel (IS, if Q-1 holds)
E_AB = np.array([1.0, 0.0, -1.0]) / np.sqrt(2.0)   # the a - b (WAS - WILL BE) axis, perpendicular to N_HAT


def unit(v) -> np.ndarray:
    v = np.asarray(v, dtype=float)
    return v / np.linalg.norm(v, axis=-1, keepdims=True)


def rot_matrix(k, angle: float) -> np.ndarray:
    """Rotation by `angle` about unit axis k (right-hand rule):
    R = cos I + sin [k]x + (1 - cos) k k^T."""
    k = np.asarray(k, dtype=float)
    c, s = np.cos(angle), np.sin(angle)
    kx = np.array([[0.0, -k[2], k[1]], [k[2], 0.0, -k[0]], [-k[1], k[0], 0.0]])
    return c * np.eye(3) + s * kx + (1.0 - c) * np.outer(k, k)


def rotate(x, k, angle) -> np.ndarray:
    """Rodrigues' formula on states. x: (3,) or (N, 3). k: unit axis, (3,) or
    (N, 3). angle: scalar or (N,). Returns the rotated states."""
    x = np.asarray(x, dtype=float)
    k = np.broadcast_to(np.asarray(k, dtype=float), x.shape)
    ang = np.asarray(angle, dtype=float)
    c = np.cos(ang)[..., None] if ang.ndim else np.cos(ang)
    s = np.sin(ang)[..., None] if ang.ndim else np.sin(ang)
    kd = np.sum(k * x, axis=-1, keepdims=True)
    return x * c + np.cross(k, x) * s + k * kd * (1.0 - c)


def carrier(x, theta) -> np.ndarray:
    """The v0.1 carrier advanced by phase angle theta: rotation about (1,1,1)
    by theta. Equal to v0.1's flow for tau = theta / (sqrt3 omega)."""
    return rotate(x, N_HAT, theta)


def energy(x) -> np.ndarray:
    x = np.asarray(x, dtype=float)
    return np.sum(x * x, axis=-1)


def total(x) -> np.ndarray:
    """a + h + b."""
    return np.sum(np.asarray(x, dtype=float), axis=-1)


def random_states(n: int, seed: int, radius: float = 1.0) -> np.ndarray:
    """n states drawn uniformly on the sphere of the given radius (seeded)."""
    rng = np.random.default_rng(seed)
    v = rng.normal(size=(n, 3))
    return radius * unit(v)
