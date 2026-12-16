"""Novelty instruments (brief item 4) and the systems used to check them.

Classes (docs/plan.md, section C):
  REPEAT    the state returns exactly
  RHYME     never returns exactly; no new information (zero Lyapunov exponent,
            entropy rate falling toward zero)
  IMPORTED  positive entropy rate, but twins fed the same input do not separate
  GENERATED twins separate exponentially with no (or the same) input

Every instrument here is checked on systems with known answers before it is
used on any UTE model (tests/test_instruments.py, results/references.json).
"""
from __future__ import annotations

import lzma
import math

import numpy as np
from scipy.spatial import cKDTree

# ------------------------------------------------------ recurrence / repeat

def exact_period(X, tol: float = 1e-9, max_lag: int | None = None) -> int | None:
    """Smallest lag p with |X[n+p] - X[n]| < tol (relative to the state size)
    for every n, or None. A REPEAT test on sampled states."""
    X = np.asarray(X, dtype=float)
    N = len(X)
    max_lag = N // 2 if max_lag is None else min(max_lag, N // 2)
    scale = np.sqrt(np.mean(np.sum(X * X, axis=1)))
    d0 = np.linalg.norm(X[1:max_lag + 1] - X[0], axis=1)
    for p in np.nonzero(d0 < tol * scale)[0] + 1:
        if np.max(np.linalg.norm(X[p:] - X[:-p], axis=1)) < tol * scale:
            return int(p)
    return None


def closest_return(X) -> float:
    """Smallest distance between two different samples, relative to the
    state size. Tiny for REPEAT; shrinks slowly with N for RHYME; does not
    by itself separate RHYME from GENERATED (both come back close)."""
    X = np.asarray(X, dtype=float)
    scale = np.sqrt(np.mean(np.sum(X * X, axis=1)))
    d, _ = cKDTree(X).query(X, k=2)
    return float(np.min(d[:, 1]) / scale)


# ----------------------------------------------------------- entropy rates

def block_entropies(sym, Lmax: int) -> np.ndarray:
    """H_L in bits for L = 1..Lmax (empirical word frequencies)."""
    sym = np.asarray(sym, dtype=np.int64)
    k = int(sym.max()) + 1 if sym.size else 1
    k = max(k, 2)
    H = []
    for L in range(1, Lmax + 1):
        n = len(sym) - L + 1
        if n <= 0:
            break
        code = np.zeros(n, dtype=np.int64)
        for j in range(L):
            code = code * k + sym[j:j + n]
        _, c = np.unique(code, return_counts=True)
        p = c / c.sum()
        H.append(float(-(p * np.log2(p)).sum()))
    return np.array(H)


def entropy_rate_blocks(sym, Lmax: int) -> np.ndarray:
    """h_L = H_{L+1} - H_L (h_0 = H_1), bits per symbol. For a generating
    partition h_L falls to the entropy rate; for zero-entropy sequences it
    keeps falling toward zero."""
    H = block_entropies(sym, Lmax)
    return np.concatenate([[H[0]], np.diff(H)])


def lz76_complexity(sym) -> int:
    """Lempel-Ziv (1976) phrase count, Kaspar-Schuster algorithm."""
    s = [int(v) for v in sym]
    n = len(s)
    if n < 2:
        return n
    c, l, i, k, k_max = 1, 1, 0, 1, 1
    while True:
        if s[i + k - 1] == s[l + k - 1]:
            k += 1
            if l + k > n:
                c += 1
                break
        else:
            k_max = max(k, k_max)
            i += 1
            if i == l:
                c += 1
                l += k_max
                if l + 1 > n:
                    break
                i, k, k_max = 0, 1, 1
            else:
                k = 1
    return c


def lz_rate(sym) -> float:
    """Entropy-rate estimate c(N) log2(N) / N, bits per symbol."""
    n = len(sym)
    return lz76_complexity(sym) * math.log2(n) / n


def compressed_bits(sym) -> int:
    return 8 * len(lzma.compress(np.asarray(sym, dtype=np.uint8).tobytes(),
                                 preset=9 | lzma.PRESET_EXTREME))


def compression_slope(sym) -> float:
    """Extra compressed bits per extra symbol, from the second half of the
    record: (bits(N) - bits(N/2)) / (N/2). Removes the fixed overhead. For
    accumulation alone it tends to 0; for a source with entropy rate h it
    tends to about h (lzma is not optimal, so somewhat above)."""
    sym = np.asarray(sym)
    n = len(sym)
    return (compressed_bits(sym) - compressed_bits(sym[: n // 2])) / (n - n // 2)


# ------------------------------------------------------- Lyapunov exponents

def _stream(seed: int) -> np.random.Generator:
    """A random stream that is distinct from np.random.default_rng(seed), so a
    tangent vector can never repeat the draw that made the starting states
    (ledger L-v2-005: that collision made tangent vectors parallel to states)."""
    return np.random.default_rng(np.random.SeedSequence(seed, spawn_key=(0x7A,)))


def _tangent_basis(x, rng):
    v = rng.normal(size=np.shape(x))
    if np.ndim(x) == 1:
        v -= (v @ x) / (x @ x) * x
        nv = np.linalg.norm(v)
        if not nv > 1e-6 * np.linalg.norm(x):
            raise ValueError("degenerate tangent vector (draw parallel to the state)")
        return v / nv
    v -= (np.sum(v * x, axis=1) / np.sum(x * x, axis=1))[:, None] * x
    nv = np.linalg.norm(v, axis=1, keepdims=True)
    if not np.all(nv[:, 0] > 1e-6 * np.linalg.norm(x, axis=1)):
        raise ValueError("degenerate tangent vector (draw parallel to the state)")
    return v / nv


def lyap_tangent(tangent, x0, n: int, transient: int = 200, seed: int = 0, args_fn=None):
    """Largest Lyapunov exponent per step from an exact tangent map
    tangent(x, v, *args) -> (x', v'), for one state or an ensemble (N,3).
    args_fn(i) gives per-step arguments (for clocks). Returns the exponent
    (array for an ensemble) and the running sum of log stretch."""
    rng = _stream(seed)
    x = np.array(x0, dtype=float)
    v = _tangent_basis(x, rng)
    ens = np.ndim(x) > 1
    for i in range(transient):
        a = args_fn(-transient + i) if args_fn else ()
        x, v = tangent(x, v, *a)
        v = v / (np.linalg.norm(v, axis=-1, keepdims=True) if ens else np.linalg.norm(v))
    S = np.zeros(len(x)) if ens else 0.0
    run = []
    for i in range(n):
        a = args_fn(i) if args_fn else ()
        x, v = tangent(x, v, *a)
        g = np.linalg.norm(v, axis=-1) if ens else np.linalg.norm(v)
        S = S + np.log(g)
        v = v / (g[:, None] if ens else g)
        run.append(np.copy(S))
    return S / n, np.array(run)


def lyap_twin(step, x0, n: int, d0: float = 1e-9, transient: int = 200, seed: int = 1,
              on_sphere: bool = True, args_fn=None):
    """Largest Lyapunov exponent per step by the twin (Benettin) method: two
    nearby states, separation renormalized to d0 each step. Uses only the step
    map, not its Jacobian: independent of lyap_tangent."""
    rng = _stream(seed)
    x = np.array(x0, dtype=float)
    for i in range(transient):
        a = args_fn(-transient + i) if args_fn else ()
        x = step(x, *a)
    w = _tangent_basis(x, rng)
    y = x + d0 * w
    if on_sphere:
        y *= np.linalg.norm(x) / np.linalg.norm(y)
    S = 0.0
    for i in range(n):
        a = args_fn(i) if args_fn else ()
        x, y = step(x, *a), step(y, *a)
        d = np.linalg.norm(y - x)
        S += math.log(d / d0)
        y = x + (y - x) * (d0 / d)
        if on_sphere:
            y *= np.linalg.norm(x) / np.linalg.norm(y)
    return S / n


def lyap_twin_ensemble(step, X0, n: int, d0: float = 1e-9, transient: int = 200,
                       seed: int = 1, sphere_dims: int = 3) -> np.ndarray:
    """Twin method for an ensemble of states at once (rows of X0). The first
    `sphere_dims` coordinates are kept on their sphere (|x| conserved); any
    further coordinates (the memory m of O5m) are left free. Returns the
    exponent per step for each row."""
    rng = _stream(seed)
    X = np.array(X0, dtype=float)
    for _ in range(transient):
        X = step(X)
    W = rng.normal(size=X.shape)
    xs = X[:, :sphere_dims]
    W[:, :sphere_dims] -= (np.sum(W[:, :sphere_dims] * xs, axis=1) / np.sum(xs * xs, axis=1))[:, None] * xs
    W /= np.linalg.norm(W, axis=1, keepdims=True)

    def project(Y, X):
        r = np.linalg.norm(X[:, :sphere_dims], axis=1) / np.linalg.norm(Y[:, :sphere_dims], axis=1)
        Y[:, :sphere_dims] *= r[:, None]
        return Y

    Y = project(X + d0 * W, X)
    S = np.zeros(len(X))
    for _ in range(n):
        X, Y = step(X), step(Y)
        D = Y - X
        d = np.linalg.norm(D, axis=1)
        S += np.log(d / d0)
        Y = project(X + D * (d0 / d)[:, None], X)
    return S / n


def lyap_variational(f_batch, jvp_batch, Z0, T: float, transient: float = 50.0,
                     seed: int = 2, rtol: float = 1e-10, atol: float = 1e-12,
                     sphere_dims: int = 3) -> np.ndarray:
    """Largest Lyapunov exponent per unit time of a flow dz/dt = f(z), for a
    batch of states (rows of Z0), from the normalized variational equations
        v' = J v - (v . J v) v,   l' = v . J v,   exponent = l(T)/T,
    integrated together by SciPy DOP853 in one call. f_batch(Z) and
    jvp_batch(Z, V) act on all rows at once. Independent of every splitting
    integrator used elsewhere.

    The start vector's first `sphere_dims` components are made tangent to
    the sphere |x| = const. The flows conserve |x|, so the exact linearization
    keeps x . v_x fixed: a radial part in the start vector never decays and
    would report a neutral 0 instead of the exponent on the sphere
    (ledger L-v2-010)."""
    from scipy.integrate import solve_ivp
    Z0 = np.atleast_2d(np.asarray(Z0, dtype=float))
    B, d = Z0.shape
    if transient > 0:
        Z0 = solve_ivp(lambda t, y: f_batch(y.reshape(B, d)).ravel(), (0, transient),
                       Z0.ravel(), method="DOP853", rtol=rtol, atol=atol).y[:, -1].reshape(B, d)
    rng = _stream(seed)
    V0 = rng.normal(size=(B, d))
    if sphere_dims:
        xs = Z0[:, :sphere_dims]
        V0[:, :sphere_dims] -= (np.sum(V0[:, :sphere_dims] * xs, axis=1) / np.sum(xs * xs, axis=1))[:, None] * xs
    V0 /= np.linalg.norm(V0, axis=1, keepdims=True)

    def g(t, y):
        Y = y.reshape(B, 2 * d + 1)
        Z, V = Y[:, :d], Y[:, d:2 * d].copy()
        if sphere_dims:
            # remove the radial part that rounding seeds (the exact flow keeps it 0),
            # then renormalize: the exponent is the one on the sphere |x| = const
            xs = Z[:, :sphere_dims]
            V[:, :sphere_dims] -= (np.sum(V[:, :sphere_dims] * xs, axis=1) / np.sum(xs * xs, axis=1))[:, None] * xs
            V /= np.linalg.norm(V, axis=1, keepdims=True)
        JV = jvp_batch(Z, V)
        s_ = np.sum(V * JV, axis=1, keepdims=True)
        return np.concatenate([f_batch(Z), JV - s_ * V, s_], axis=1).ravel()

    y0 = np.concatenate([Z0, V0, np.zeros((B, 1))], axis=1).ravel()
    sol = solve_ivp(g, (0, T), y0, method="DOP853", rtol=rtol, atol=atol)
    if not sol.success:
        raise RuntimeError(sol.message)
    return sol.y[:, -1].reshape(B, 2 * d + 1)[:, -1] / T


def twin_divergence(run_pair, d0: float = 1e-10) -> np.ndarray:
    """log10 separation of two runs, without renormalization. For stateful
    observers (the verifier) and shared-input twins (random kicks)."""
    X, Y = run_pair
    return np.log10(np.maximum(np.linalg.norm(np.asarray(X) - np.asarray(Y), axis=1), 1e-300))


# --------------------------------------------------- reference systems

def logistic(n: int, x0: float = 0.1234567, r: float = 4.0, transient: int = 1000):
    x = x0
    for _ in range(transient):
        x = r * x * (1 - x)
    out = np.empty(n)
    for i in range(n):
        x = r * x * (1 - x)
        out[i] = x
    return out


def logistic_lyap(n: int, x0: float = 0.1234567, r: float = 4.0) -> float:
    xs = logistic(n, x0, r)
    return float(np.mean(np.log(np.abs(r * (1 - 2 * xs)))))


def circle_rotation(n: int, alpha: float, x0: float = 0.0):
    """Points exp(2 pi i (x0 + n alpha)) as 3-vectors in the plane z = 0."""
    ph = 2 * np.pi * (x0 + alpha * np.arange(n))
    return np.stack([np.cos(ph), np.sin(ph), np.zeros(n)], axis=1)


def standard_map_step(z, K: float):
    """Chirikov standard map on the torus: p' = p + K sin q, q' = q + p'."""
    q, p = z
    p2 = (p + K * np.sin(q)) % (2 * np.pi)
    return np.array([(q + p2) % (2 * np.pi), p2])


def standard_map_lyap(K: float, n: int, z0=(1.0, 2.0)) -> float:
    q, p = z0
    v = np.array([1.0, 0.0])
    S = 0.0
    for _ in range(n):
        J = np.array([[1 + K * np.cos(q), 1.0], [K * np.cos(q), 1.0]])   # d(q', p')/d(q, p)
        p = (p + K * np.sin(q)) % (2 * np.pi)
        q = (q + p) % (2 * np.pi)
        v = J @ v
        g = np.linalg.norm(v)
        S += math.log(g)
        v /= g
    return S / n


# ----------------------------------------------------------- the verdict

def classify(*, period, lyap, h_rate, twins_share_input: bool, thresholds: dict) -> str:
    """Apply the frozen decision rules (docs/preregistration.md)."""
    if period is not None:
        return "REPEAT"
    if lyap > thresholds["lyap_generated"]:
        return "GENERATED"
    if h_rate > thresholds["h_imported"] and twins_share_input:
        return "IMPORTED"
    if abs(lyap) < thresholds["lyap_zero"] and h_rate < thresholds["h_rhyme"]:
        return "RHYME"
    return "UNDECIDED"
