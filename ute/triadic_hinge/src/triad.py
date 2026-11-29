"""UTE-001: the triad ODE.

    da/dtau = omega*(b - h)
    dh/dtau = omega*(a - b)
    db/dtau = omega*(h - a)

Written as dx/dtau = omega * M x with x = (a, h, b). M is the cross-product
matrix of n = (1, 1, 1): M x = n x x. So the flow is a rigid rotation about
the (1, 1, 1) axis at angular rate Omega = sqrt(3) * omega. Everything here is
dimensionless; nothing is identified with a physical quantity.
"""
from __future__ import annotations

import numpy as np
from scipy.integrate import solve_ivp
from scipy.linalg import expm

SQRT3 = np.sqrt(3.0)
N_AXIS = np.array([1.0, 1.0, 1.0])
N_HAT = N_AXIS / SQRT3


def cross_matrix(c) -> np.ndarray:
    """[c]x, the matrix with [c]x v = c x v. Skew-symmetric for any real c."""
    c1, c2, c3 = np.asarray(c, dtype=float)
    return np.array([[0.0, -c3, c2], [c3, 0.0, -c1], [-c2, c1, 0.0]])


# The spec's generator. Row 0 is (0, -1, 1): da = b - h. Equal to cross_matrix(N_AXIS).
M = np.array([[0.0, -1.0, 1.0], [1.0, 0.0, -1.0], [-1.0, 1.0, 0.0]])


def rhs(x, omega: float = 1.0) -> np.ndarray:
    """Right-hand side, written out from the spec's equations (not via M)."""
    a, h, b = x
    return omega * np.array([b - h, a - b, h - a])


# ---------------------------------------------------------------- invariants

def linear_invariant(x) -> np.ndarray:
    """a + h + b, for one state (shape 3) or a trajectory (shape (N, 3))."""
    return np.sum(np.asarray(x), axis=-1)


def quadratic_invariant(x) -> np.ndarray:
    """a^2 + h^2 + b^2."""
    x = np.asarray(x)
    return np.sum(x * x, axis=-1)


def model_energy(x, k: float = 1.0) -> np.ndarray:
    """k * (a^2 + h^2 + b^2). k > 0 is a free normalization (assumption S-06).
    Not identified with physical energy."""
    if k <= 0:
        raise ValueError("k must be positive")
    return k * quadratic_invariant(x)


def drift(values) -> np.ndarray:
    """Change of an invariant from its starting value, along a trajectory."""
    values = np.asarray(values, dtype=float)
    return values - values[0]


def relative_drift(values) -> np.ndarray:
    values = np.asarray(values, dtype=float)
    scale = abs(values[0]) if values[0] != 0 else 1.0
    return (values - values[0]) / scale


# --------------------------------------------------------- analytic solution

def decompose(x0):
    """Split x0 into the part along (1,1,1) (constant) and the part in the
    neutral-sum plane (rotates)."""
    x0 = np.asarray(x0, dtype=float)
    par = np.dot(N_HAT, x0) * N_HAT
    return par, x0 - par


def analytic(tau, x0, omega: float = 1.0) -> np.ndarray:
    """Closed form (Rodrigues): x = x_par + cos(th) x_perp + sin(th) n_hat x x0,
    th = sqrt(3) * omega * tau. Returns shape (len(tau), 3)."""
    tau = np.atleast_1d(np.asarray(tau, dtype=float))
    x0 = np.asarray(x0, dtype=float)
    par, perp = decompose(x0)
    w = np.cross(N_HAT, x0)
    th = SQRT3 * omega * tau
    return par[None, :] + np.cos(th)[:, None] * perp[None, :] + np.sin(th)[:, None] * w[None, :]


def propagator(tau: float, omega: float = 1.0) -> np.ndarray:
    """exp(omega*tau*M) = I + sin(th)/sqrt(3) M + (1 - cos th)/3 M^2."""
    th = SQRT3 * omega * tau
    return np.eye(3) + np.sin(th) / SQRT3 * M + (1.0 - np.cos(th)) / 3.0 * (M @ M)


def expm_solution(tau, x0, omega: float = 1.0) -> np.ndarray:
    """Independent check: SciPy's matrix exponential, evaluated at each tau."""
    tau = np.atleast_1d(np.asarray(tau, dtype=float))
    x0 = np.asarray(x0, dtype=float)
    return np.array([expm(omega * t * M) @ x0 for t in tau])


def neutral_sum_form(tau, x0, omega: float = 1.0):
    """For the rotating part: equal amplitudes, 120 degrees apart.
    Returns (offset, amplitude A, phase phi0) such that
      a = s/3 + A cos(phi0 + Omega tau)
      h = s/3 + A cos(phi0 + Omega tau - 2pi/3)
      b = s/3 + A cos(phi0 + Omega tau + 2pi/3)
    with Omega = sqrt(3) omega, s = a+h+b."""
    x0 = np.asarray(x0, dtype=float)
    s = x0.sum()
    _, perp = decompose(x0)
    A = np.linalg.norm(perp) * np.sqrt(2.0 / 3.0)
    # perp = A (cos phi0, cos(phi0 - 2pi/3), cos(phi0 + 2pi/3)), so
    # sqrt3 * perp_a = sqrt3 A cos phi0 and perp_h - perp_b = sqrt3 A sin phi0.
    phi0 = np.arctan2(perp[1] - perp[2], SQRT3 * perp[0]) if A > 0 else 0.0
    return s / 3.0, A, phi0


def neutral_sum_eval(tau, offset, A, phi0, omega: float = 1.0) -> np.ndarray:
    tau = np.atleast_1d(np.asarray(tau, dtype=float))
    ph = phi0 + SQRT3 * omega * tau
    return offset + A * np.stack(
        [np.cos(ph), np.cos(ph - 2 * np.pi / 3), np.cos(ph + 2 * np.pi / 3)], axis=1
    )


def eigenvalues(omega: float = 1.0) -> np.ndarray:
    return np.linalg.eigvals(omega * M)


def period(omega: float) -> float:
    """Recurrence time 2pi/(sqrt3 |omega|); inf when omega = 0 (every state is
    then fixed, which is trivial recurrence, not motion)."""
    if omega == 0:
        return np.inf
    return 2 * np.pi / (SQRT3 * abs(omega))


def first_return(x0, omega: float = 1.0, tau_max: float = 20.0, n: int = 200001):
    """Numerically find the first tau > 0 at which the orbit comes back to x0,
    by sampling the closed form finely. A check on `period`, not a definition.
    Returns 0.0 for a state that never moves (omega = 0, or x0 on the (1,1,1)
    axis): it is at x0 for every tau, so there is no first return to find."""
    x0 = np.asarray(x0, dtype=float)
    scale = np.linalg.norm(decompose(x0)[1])
    if omega == 0 or scale <= 1e-12 * max(np.linalg.norm(x0), 1e-300):
        return 0.0
    tau = np.linspace(0.0, tau_max, n)
    x = analytic(tau, x0, omega)
    d = np.linalg.norm(x - x0, axis=1)
    # leave the start, come back near it, and take the minimum inside that first
    # dip only (a global argmin over all later samples can land on a later return)
    near = d <= 0.5 * scale
    away = np.argmax(~near)
    if near[away]:
        return np.inf
    back = away + np.argmax(near[away:])
    if not near[back]:
        return np.inf
    leave = back + np.argmax(~near[back:])
    end = leave if leave > back else n
    j = back + np.argmin(d[back:end])
    # refine with a parabola through the three samples around the minimum
    if 0 < j < n - 1:
        y0, y1, y2 = d[j - 1] ** 2, d[j] ** 2, d[j + 1] ** 2
        denom = y0 - 2 * y1 + y2
        shift = 0.5 * (y0 - y2) / denom if denom != 0 else 0.0
        return tau[j] + shift * (tau[1] - tau[0])
    return tau[j]


# ----------------------------------------------------------------- integrators

def _fixed_step(step, x0, tau_end: float, h: float):
    nsteps = int(round(tau_end / h))
    if not np.isclose(nsteps * h, tau_end, rtol=0, atol=1e-9 * max(1.0, tau_end)):
        raise ValueError("tau_end must be a whole number of steps")
    x = np.empty((nsteps + 1, 3))
    x[0] = x0
    for i in range(nsteps):
        x[i + 1] = step(x[i])
    return np.linspace(0.0, nsteps * h, nsteps + 1), x


def euler(x0, omega: float, tau_end: float, h: float):
    """Explicit Euler, written from the spec's equations."""
    return _fixed_step(lambda x: x + h * rhs(x, omega), np.asarray(x0, float), tau_end, h)


def rk4(x0, omega: float, tau_end: float, h: float):
    def step(x):
        k1 = rhs(x, omega)
        k2 = rhs(x + 0.5 * h * k1, omega)
        k3 = rhs(x + 0.5 * h * k2, omega)
        k4 = rhs(x + h * k3, omega)
        return x + h / 6.0 * (k1 + 2 * k2 + 2 * k3 + k4)

    return _fixed_step(step, np.asarray(x0, float), tau_end, h)


def implicit_midpoint(x0, omega: float, tau_end: float, h: float):
    """x_{n+1} = x_n + h f((x_n + x_{n+1})/2). For a linear skew system this is
    the Cayley map, an exactly orthogonal matrix, so a^2+h^2+b^2 is kept to
    rounding error. The linear solve is done once."""
    A = omega * M
    I = np.eye(3)
    C = np.linalg.solve(I - 0.5 * h * A, I + 0.5 * h * A)
    return _fixed_step(lambda x: C @ x, np.asarray(x0, float), tau_end, h)


def exact_step(x0, omega: float, tau_end: float, h: float):
    """Step with the exact one-step propagator (SciPy expm). Orthogonal up to
    rounding; errors are rounding only."""
    P = expm(omega * h * M)
    return _fixed_step(lambda x: P @ x, np.asarray(x0, float), tau_end, h)


FIXED_STEP_METHODS = {
    "euler": euler,
    "rk4": rk4,
    "implicit_midpoint": implicit_midpoint,
    "exact_step": exact_step,
}

NOMINAL_ORDER = {"euler": 1, "implicit_midpoint": 2, "rk4": 4}


def adaptive(x0, omega: float, tau_end: float, method: str = "RK45",
             rtol: float = 1e-6, atol: float = 1e-9, n_out: int = 2001):
    """SciPy's adaptive integrators: the 'ordinary numerical integration' of
    the spec. Neither method is built to keep a quadratic invariant."""
    t_eval = np.linspace(0.0, tau_end, n_out)
    sol = solve_ivp(lambda t, x: rhs(x, omega), (0.0, tau_end), np.asarray(x0, float),
                    method=method, rtol=rtol, atol=atol, t_eval=t_eval)
    if not sol.success:
        raise RuntimeError(sol.message)
    return sol.t, sol.y.T, sol.nfev


# --------------------------------------------- predicted drift per method

def amplification_modulus_sq(method: str, omega: float, h: float) -> float:
    """|R(i y)|^2 for the rotating modes, y = sqrt3 * omega * h. Predicts the
    per-step factor on the rotating part of a^2+h^2+b^2.
      Euler:  1 + y^2
      RK4:    1 - y^6/72 + y^8/576
      midpoint, exact: 1
    """
    y = SQRT3 * omega * h
    if method == "euler":
        return 1.0 + y * y
    if method == "rk4":
        return 1.0 - y ** 6 / 72.0 + y ** 8 / 576.0
    if method in ("implicit_midpoint", "exact_step"):
        return 1.0
    raise KeyError(method)


def predicted_quadratic(method: str, x0, omega: float, h: float, nsteps: int) -> float:
    """a^2+h^2+b^2 after nsteps, from the amplification factor alone. The part
    along (1,1,1) is untouched by every Runge-Kutta method (n^T M = 0)."""
    par, perp = decompose(x0)
    g = amplification_modulus_sq(method, omega, h)
    return float(par @ par + (perp @ perp) * g ** nsteps)


def global_error(method: str, x0, omega: float, tau_end: float, h: float) -> float:
    tau, x = FIXED_STEP_METHODS[method](x0, omega, tau_end, h)
    ref = analytic([tau[-1]], x0, omega)[0]
    return float(np.linalg.norm(x[-1] - ref))


def observed_order(method: str, x0, omega: float, tau_end: float, steps) -> tuple[float, list]:
    """Least-squares slope of log(error) against log(h)."""
    errs = [global_error(method, x0, omega, tau_end, h) for h in steps]
    slope = np.polyfit(np.log(steps), np.log(errs), 1)[0]
    return float(slope), errs
