"""The balance test: past (memory pull), present (carrier), future (kicked observation).

Model and measures exactly as frozen in docs/plan.md. Vectorised over starts:
x and m have shape (n, 3).
"""

from __future__ import annotations

import numpy as np

E = np.ones(3) / np.sqrt(3.0)                 # carrier axis
U = np.array([1.0, -1.0, 0.0]) / np.sqrt(2.0)  # observer axis (a - b), perpendicular to E
PHI = np.pi / 2
MU = 0.1
STEPS = 3000
BURN = 1000
LAST = 1000
D0 = 1e-9
SEED = 20261201
KAPPAS = [0, 1, 2, 3, 4, 5, 6, 8]
LAMBDAS = [0, 0.02, 0.05, 0.1, 0.2, 0.3, 0.5, 0.8]
STARTS = 16
MOVE_MIN = 1e-4
GEN_MIN = 0.03
REC_MAX = 0.1
HORIZON = 10
SAMPLES = 20
RECORD_DECIMALS = 3
BAND_MIN = 12


def rotate(v, axis, angle):
    """Rodrigues: rotate rows of v about unit axis (shape (3,) or (n,3)) by angle (scalar or (n,))."""
    axis = np.broadcast_to(axis, v.shape)
    angle = np.asarray(angle, dtype=float)
    c, s = np.cos(angle)[..., None], np.sin(angle)[..., None]
    dot = np.sum(axis * v, axis=-1, keepdims=True)
    return v * c + np.cross(axis, v) * s + axis * dot * (1.0 - c)


def step(x, m, kappa, lam, phi=PHI, mu=MU):
    x = rotate(x, E, np.full(len(x), phi))                       # 1. present
    x = rotate(x, U, kappa * (x @ U))                            # 2. future
    if lam:                                                      # 3. past
        mn = np.linalg.norm(m, axis=1, keepdims=True)
        mhat = np.divide(m, mn, out=np.zeros_like(m), where=mn > 1e-12)
        cross = np.cross(x, mhat)
        cn = np.linalg.norm(cross, axis=1, keepdims=True)
        ok = (cn[:, 0] > 1e-12) & (mn[:, 0] > 1e-12)
        if ok.any():
            k = cross[ok] / cn[ok]
            ang = np.arctan2(cn[ok, 0], np.sum(x[ok] * mhat[ok], axis=1))
            x = x.copy()
            x[ok] = rotate(x[ok], k, lam * ang)
    m = (1.0 - mu) * m + mu * x                                  # 4. record
    return x, m


def random_starts(n, rng):
    v = rng.normal(size=(n, 3))
    return v / np.linalg.norm(v, axis=1, keepdims=True)


def run_cell(kappa, lam, x0, phi=PHI, steps=STEPS, rng=None):
    """Return per-start measures for one (kappa, lam) cell."""
    # The twin's direction needs its own random stream: drawn from the same
    # seed as the starts it would be parallel to them (ledger B-001).
    rng = rng or np.random.default_rng([SEED, 1])
    n = len(x0)
    if steps < BURN + LAST:
        raise ValueError(f"steps must be at least {BURN + LAST}")
    x, m = x0.copy(), x0.copy()
    # twin: perturb x along a random tangent direction
    t = rng.normal(size=(n, 3))
    t -= np.sum(t * x, axis=1, keepdims=True) * x
    tn = np.linalg.norm(t, axis=1, keepdims=True)
    if np.any(tn < 1e-6):
        raise ValueError("twin direction is (nearly) parallel to the start")
    t /= tn
    x2, m2 = x + D0 * t, m.copy()
    x2 /= np.linalg.norm(x2, axis=1, keepdims=True)
    logsum = np.zeros(n)
    hist_x = np.empty((steps - BURN + HORIZON, n, 3))
    hist_m = np.empty_like(hist_x)
    for i in range(steps):
        x, m = step(x, m, kappa, lam, phi)
        x2, m2 = step(x2, m2, kappa, lam, phi)
        dx, dm = x2 - x, m2 - m
        d = np.sqrt(np.sum(dx * dx, axis=1) + np.sum(dm * dm, axis=1))
        d = np.where(d > 0, d, D0)
        if i >= BURN:
            logsum += np.log(d / D0)
        scale = (D0 / d)[:, None]
        x2, m2 = x + dx * scale, m + dm * scale
        x2 /= np.linalg.norm(x2, axis=1, keepdims=True)
        if i >= BURN - 1:
            hist_x[i - BURN + 1], hist_m[i - BURN + 1] = x, m
    for j in range(HORIZON - 1):  # extend past the window for the last forecasts
        x, m = step(x, m, kappa, lam, phi)
        hist_x[steps - BURN + 1 + j], hist_m[steps - BURN + 1 + j] = x, m
    window = steps - BURN
    exponent = logsum / window
    if not np.all(np.isfinite(exponent)) or not np.all(np.isfinite(hist_x)):
        raise FloatingPointError("non-finite exponent or state")
    last = window - LAST  # motion and forecasts use the last LAST steps
    motion = np.mean(np.linalg.norm(np.diff(hist_x[last: window + 1], axis=0), axis=2), axis=0)
    times = np.linspace(last, window - 1, SAMPLES).astype(int)
    errs = []
    for t0 in times:
        rx = np.round(hist_x[t0], RECORD_DECIMALS)
        rm = np.round(hist_m[t0], RECORD_DECIMALS)
        rx /= np.linalg.norm(rx, axis=1, keepdims=True)
        for _ in range(HORIZON):
            rx, rm = step(rx, rm, kappa, lam, phi)
        errs.append(np.linalg.norm(rx - hist_x[t0 + HORIZON], axis=1))
    rec_err = np.median(np.array(errs), axis=0)
    moving = motion > MOVE_MIN
    generating = exponent > GEN_MIN
    recognisable = rec_err < REC_MAX
    return {
        "exponent": exponent, "motion": motion, "rec_err": rec_err,
        "moving": moving, "generating": generating, "recognisable": recognisable,
        "balanced": moving & generating & recognisable,
    }


def summarise(cell):
    return {
        "moving": int(cell["moving"].sum()),
        "generating": int(cell["generating"].sum()),
        "recognisable": int(cell["recognisable"].sum()),
        "balanced": int(cell["balanced"].sum()),
        "band": int(cell["balanced"].sum()) >= BAND_MIN,
        "exponent_mean": float(np.mean(cell["exponent"])),
        "rec_err_median": float(np.median(cell["rec_err"])),
        "motion_min": float(np.min(cell["motion"])),
    }
