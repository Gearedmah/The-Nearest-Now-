"""Symbolic checks (SymPy) for UTE-001, UTE-002, UTE-003.

Each function returns an ordered dict: check name -> {"holds": bool, "detail": str}.
"holds" is True only when SymPy reduces the required difference to exactly 0
(or the required set equality holds exactly). Nothing is checked by sampling here.

Run: python3 src/symbolic.py
"""
from __future__ import annotations

import json

import sympy as sp

a, h, b = sp.symbols("a h b", real=True)
w, tau, theta, lam = sp.symbols("omega tau theta lambda", real=True)
A, s = sp.symbols("A s", real=True)
x = sp.Matrix([a, h, b])

# The spec's equations, written out term by term (not via a matrix).
F_SPEC = sp.Matrix([w * (b - h), w * (a - b), w * (h - a)])
M = sp.Matrix([[0, -1, 1], [1, 0, -1], [-1, 1, 0]])
ZETA = sp.exp(2 * sp.pi * sp.I / 3)


def _check(holds, detail) -> dict:
    return {"holds": bool(holds), "detail": str(detail)}


def _is_zero(expr) -> bool:
    return sp.simplify(expr) == 0


def _is_zero_matrix(mat) -> bool:
    return all(sp.simplify(e) == 0 for e in mat)


def cross_matrix(c):
    c1, c2, c3 = c
    return sp.Matrix([[0, -c3, c2], [c3, 0, -c1], [-c2, c1, 0]])


def ute001() -> dict:
    out = {}
    out["generator_matches_spec_equations"] = _check(_is_zero_matrix(w * M * x - F_SPEC), "omega*M*x == spec RHS")
    out["generator_is_cross_product_with_(1,1,1)"] = _check(
        _is_zero_matrix(M * x - sp.Matrix([1, 1, 1]).cross(x)), "M x = (1,1,1) x x")
    out["generator_skew_symmetric"] = _check(_is_zero_matrix(M + M.T), "M + M^T = 0")
    out["sum_invariant"] = _check(_is_zero(sum(F_SPEC)), f"d/dtau (a+h+b) = {sp.simplify(sum(F_SPEC))}")
    dsq = sp.expand(2 * (x.T * F_SPEC)[0])
    out["squared_sum_invariant"] = _check(dsq == 0, f"d/dtau (a^2+h^2+b^2) = {dsq}")

    cp = sp.expand((lam * sp.eye(3) - w * M).det())
    out["characteristic_polynomial"] = _check(sp.expand(cp - (lam ** 3 + 3 * w ** 2 * lam)) == 0, f"det(lambda I - omega M) = {cp}")
    eig = set(sp.solve(cp, lam))
    want = {0, sp.sqrt(3) * sp.I * w, -sp.sqrt(3) * sp.I * w}
    out["eigenvalues"] = _check(eig == want, f"eigenvalues = {sorted(map(str, eig))}")

    v_plus = sp.Matrix([1, ZETA ** 2, ZETA])  # (1, e^{-2pi i/3}, e^{2pi i/3})
    out["eigenvector_+i_sqrt3"] = _check(
        _is_zero_matrix(sp.expand_complex(M * v_plus - sp.sqrt(3) * sp.I * v_plus)),
        "M (1, zeta^2, zeta) = i sqrt3 (1, zeta^2, zeta): h lags a by 120 degrees for omega > 0")
    out["eigenvector_0_is_(1,1,1)"] = _check(_is_zero_matrix(M * sp.Matrix([1, 1, 1])), "M (1,1,1) = 0")
    out["M_cubed"] = _check(_is_zero_matrix(M ** 3 + 3 * M), "M^3 = -3 M")
    out["M_squared"] = _check(_is_zero_matrix(M ** 2 - (sp.ones(3, 3) - 3 * sp.eye(3))), "M^2 = J - 3I")

    th = sp.sqrt(3) * w * tau
    E = sp.eye(3) + sp.sin(th) / sp.sqrt(3) * M + (1 - sp.cos(th)) / 3 * M ** 2
    out["propagator_solves_ode"] = _check(_is_zero_matrix(E.diff(tau) - w * M * E), "d/dtau E = omega M E")
    out["propagator_initial_identity"] = _check(_is_zero_matrix(E.subs(tau, 0) - sp.eye(3)), "E(0) = I")
    out["propagator_orthogonal"] = _check(_is_zero_matrix(sp.simplify(E.T * E) - sp.eye(3)), "E^T E = I")
    out["propagator_det_one"] = _check(_is_zero(E.det() - 1), "det E = 1 (a rotation)")
    T = 2 * sp.pi / (sp.sqrt(3) * w)
    out["propagator_period"] = _check(_is_zero_matrix(E.subs(tau, tau + T) - E), "E(tau + 2pi/(sqrt3 omega)) = E(tau)")
    k = sp.symbols("k", positive=True)
    out["depends_only_on_omega_tau"] = _check(
        _is_zero_matrix(E.subs({w: k * w, tau: tau / k}, simultaneous=True) - E),
        "omega -> k omega, tau -> tau/k leaves E unchanged: omega has no scale of its own")

    phi = sp.symbols("phi", real=True)
    ph = phi + sp.sqrt(3) * w * tau
    X = sp.Matrix([s / 3 + A * sp.cos(ph), s / 3 + A * sp.cos(ph - 2 * sp.pi / 3), s / 3 + A * sp.cos(ph + 2 * sp.pi / 3)])
    Fx = sp.Matrix([w * (X[2] - X[1]), w * (X[0] - X[2]), w * (X[1] - X[0])])
    out["equal_amplitude_120_solution"] = _check(
        _is_zero_matrix(sp.expand_trig(X.diff(tau) - Fx)),
        "s/3 + A cos(phi + sqrt3 omega tau - 2pi j/3) (j=0,1,2 for a,h,b; h lags a) solves the ODE for any s")
    sumX = sp.simplify(sp.expand_trig(sum(X)))
    sqX = sp.simplify(sp.expand_trig(sum(e ** 2 for e in X)))
    out["that_solution_sum"] = _check(sp.simplify(sumX - s) == 0, f"a+h+b = {sumX}")
    out["that_solution_squared_sum"] = _check(sp.simplify(sqX - (s ** 2 / 3 + 3 * A ** 2 / 2)) == 0, f"a^2+h^2+b^2 = {sqX}")
    out["omega_zero_control"] = _check(_is_zero_matrix(F_SPEC.subs(w, 0)), "omega = 0: every state is fixed")
    return out


def ute002() -> dict:
    out = {}
    u = [A * sp.sin(theta + 2 * sp.pi * j / 3) for j in range(3)]
    out["three_phase_sum_zero"] = _check(_is_zero(sp.expand_trig(sum(u))), "sum A sin(theta + 2pi j/3) = 0")
    sq = sp.simplify(sp.expand_trig(sum(e ** 2 for e in u)))
    out["three_phase_squared_sum"] = _check(sp.simplify(sq - 3 * A ** 2 / 2) == 0, f"sum of squares = {sq}")

    A0, A1, A2, p0, p1, p2 = sp.symbols("A0 A1 A2 phi0 phi1 phi2", real=True)
    amps, phs = [A0, A1, A2], [p0, p1, p2]
    ug = [amps[j] * sp.sin(theta + phs[j]) for j in range(3)]
    ReS = sum(amps[j] * sp.cos(phs[j]) for j in range(3))
    ImS = sum(amps[j] * sp.sin(phs[j]) for j in range(3))
    ReQ = sum(amps[j] ** 2 * sp.cos(2 * phs[j]) for j in range(3))
    ImQ = sum(amps[j] ** 2 * sp.sin(2 * phs[j]) for j in range(3))
    # Im(e^{i theta} S) = sin(theta) Re S + cos(theta) Im S
    out["signed_sum_is_Im(e^itheta S)"] = _check(
        _is_zero(sp.expand_trig(sum(ug) - (sp.sin(theta) * ReS + sp.cos(theta) * ImS))),
        "sum u_j = Im(e^{i theta} S), so it vanishes for all theta iff S = 0")
    # Re(e^{2 i theta} Q) = cos(2theta) Re Q - sin(2theta) Im Q
    target = (A0 ** 2 + A1 ** 2 + A2 ** 2) / 2 - (sp.cos(2 * theta) * ReQ - sp.sin(2 * theta) * ImQ) / 2
    out["squared_sum_is_mean_minus_Re(e^2itheta Q)/2"] = _check(
        _is_zero(sp.expand(sp.expand_trig(sum(e ** 2 for e in ug) - target))),
        "sum u_j^2 = sum A_j^2/2 - Re(e^{2i theta} Q)/2, so it is constant iff Q = 0")

    z1, z2, z3, Z = sp.symbols("z1 z2 z3 Z")
    e1, e2, e3 = z1 + z2 + z3, z1 * z2 + z2 * z3 + z1 * z3, z1 * z2 * z3
    p2s = z1 ** 2 + z2 ** 2 + z3 ** 2
    out["newton_identity"] = _check(sp.expand(e2 - (e1 ** 2 - p2s) / 2) == 0, "e2 = (e1^2 - p2)/2, so S = Q = 0 forces e2 = 0")
    poly = sp.expand((Z - z1) * (Z - z2) * (Z - z3))
    reduced = sp.expand(poly - (Z ** 3 - e1 * Z ** 2 + e2 * Z - e3))
    out["S=Q=0_means_roots_of_Z^3=c"] = _check(
        reduced == 0, "the z_j are roots of Z^3 - e1 Z^2 + e2 Z - e3; with e1 = e2 = 0 they are the cube roots of e3: "
                      "equal modulus, 120 degrees apart")
    out["zeta_rotation_preserves_cube"] = _check(_is_zero(sp.expand(ZETA ** 3) - 1), "zeta^3 = 1")
    Ssym = sum(sp.exp(2 * sp.pi * sp.I * j / 3) for j in range(3))
    Qsym = sum(sp.exp(4 * sp.pi * sp.I * j / 3) for j in range(3))
    out["converse_equal_120_gives_S=Q=0"] = _check(
        _is_zero(sp.expand_complex(Ssym)) and _is_zero(sp.expand_complex(Qsym)), "equal amplitudes, 120 degrees: S = Q = 0")

    d = sp.symbols("delta", real=True)
    S_d = sp.exp(sp.I * d) - 1
    out["phase_offset_|S|^2"] = _check(
        _is_zero(sp.expand_complex(S_d * sp.conjugate(S_d)) - 4 * sp.sin(d / 2) ** 2),
        "one channel shifted by delta: |S| = 2A|sin(delta/2)|")
    Q_d = sp.exp(2 * sp.I * d) - 1
    out["phase_offset_|Q|^2"] = _check(
        _is_zero(sp.expand_complex(Q_d * sp.conjugate(Q_d)) - 4 * sp.sin(d) ** 2),
        "and |Q| = 2A^2|sin delta|")
    eps = sp.symbols("epsilon", real=True)
    out["amplitude_change_S"] = _check(
        _is_zero(sp.expand_complex((1 + eps) + ZETA + ZETA ** 2 - eps)), "one channel scaled by (1+eps): S = A eps")

    S_ce = 1 + sp.I + sp.sqrt(2) * sp.exp(sp.I * 5 * sp.pi / 4)
    Q_ce = 1 + sp.exp(sp.I * sp.pi) + 2 * sp.exp(sp.I * 5 * sp.pi / 2)
    out["counterexample_S=0_Q!=0"] = _check(
        _is_zero(sp.expand_complex(S_ce)) and sp.simplify(sp.expand_complex(Q_ce) - 2 * sp.I) == 0,
        "amps (1,1,sqrt2), phases (0, 90, 225 deg): signed sum cancels, squared sum oscillates (Q = 2i)")
    S_ce2 = 1 + sp.exp(sp.I * sp.pi / 3) + sp.exp(2 * sp.I * sp.pi / 3)
    Q_ce2 = 1 + sp.exp(2 * sp.I * sp.pi / 3) + sp.exp(4 * sp.I * sp.pi / 3)
    out["counterexample_Q=0_S!=0"] = _check(
        _is_zero(sp.expand_complex(Q_ce2)) and sp.simplify(sp.expand_complex(S_ce2) - (1 + sp.sqrt(3) * sp.I)) == 0,
        "equal amps, phases (0, 60, 120 deg): squared sum constant, signed sum oscillates (S = 1 + i sqrt3)")

    c1, c2, c3 = sp.symbols("c1 c2 c3", real=True)
    C = cross_matrix((c1, c2, c3))
    fC = C * x
    out["skew_asym_keeps_c.x"] = _check(_is_zero((sp.Matrix([c1, c2, c3]).T * fC)[0]), "d/dtau (c . x) = 0")
    out["skew_asym_keeps_|x|^2"] = _check(_is_zero(sp.expand((x.T * fC)[0])), "d/dtau |x|^2 = 0")
    dsum_C = sp.factor(sp.expand(sum(fC)))
    out["skew_asym_breaks_sum"] = _check(
        _is_zero(dsum_C - x.dot(sp.Matrix([1, 1, 1]).cross(sp.Matrix([c1, c2, c3])))),
        f"d/dtau (a+h+b) = x . ((1,1,1) x c) = {dsum_C}; zero for all x only if c is parallel to (1,1,1)")

    Me = sp.Matrix([[0, -(1 + eps), 1], [1, 0, -(1 + eps)], [-(1 + eps), 1, 0]])
    fe = w * Me * x
    out["circulant_sum_decays"] = _check(_is_zero(sum(fe) + eps * w * (a + h + b)), "d/dtau (a+h+b) = -eps omega (a+h+b)")
    dsq_e = sp.expand(2 * (x.T * fe)[0])
    out["circulant_squared_sum"] = _check(
        _is_zero(dsq_e - eps * w * ((a ** 2 + h ** 2 + b ** 2) - (a + h + b) ** 2)),
        "d/dtau |x|^2 = eps omega (|x|^2 - (a+h+b)^2)")
    cpe = sp.factor(sp.expand((lam * sp.eye(3) - Me).det()))
    roots_e = sp.solve(cpe, lam)
    want_e = {-eps, eps / 2 + sp.sqrt(3) * sp.I * (2 + eps) / 2, eps / 2 - sp.sqrt(3) * sp.I * (2 + eps) / 2}
    out["circulant_eigenvalues"] = _check(
        {sp.simplify(r) for r in roots_e} == {sp.simplify(r) for r in want_e},
        f"eigenvalues/omega = -eps, eps/2 +- i sqrt3 (2+eps)/2  (char poly {cpe})")
    return out


def ute003() -> dict:
    out = {}
    q = sp.symbols("q", positive=True)
    T0, t = sp.symbols("T0 t", positive=True)
    n, N = sp.symbols("n N", integer=True, nonnegative=True)
    part = sp.summation(T0 * q ** n, (n, 0, N - 1))
    closed = T0 * (1 - q ** N) / (1 - q)
    part = sp.piecewise_fold(part)  # SymPy returns T0*Piecewise((N, q == 1), (closed form, True))
    if isinstance(part, sp.Piecewise):
        part = next(expr for expr, cond in part.args if cond == sp.true)
    out["geometric_partial_sum"] = _check(
        sp.simplify(part - closed) == 0, f"sum_(n<N) T0 q^n = {closed} (q != 1)")
    qq = sp.Rational(1, 2)
    out["geometric_total_example_q=1/2"] = _check(
        sp.summation(T0 * qq ** n, (n, 0, sp.oo)) == 2 * T0, "q = 1/2: total = 2 T0")
    out["geometric_total_general"] = _check(
        sp.simplify(sp.limit(T0 * (1 - sp.Rational(9, 10) ** N) / (1 - sp.Rational(9, 10)), N, sp.oo) - 10 * T0) == 0,
        "q = 9/10: total = 10 T0; in general T0/(1-q) for 0<q<1 (q^N -> 0)")
    out["geometric_q_to_1_diverges"] = _check(
        sp.limit(T0 / (1 - q), q, 1, dir="-") == sp.oo, "T0/(1-q) -> infinity as q -> 1-: the constant clock has no Zeno point")
    nreal = sp.symbols("nu", positive=True)
    sol = sp.solve(sp.Eq(T0 * (1 - q ** nreal) / (1 - q), t), nreal)
    want = sp.log(1 - t * (1 - q) / T0) / sp.log(q)
    out["cycles_by_time_t"] = _check(
        len(sol) == 1 and sp.simplify(sp.expand_log(sol[0] - want, force=True)) == 0,
        f"cycles completed by elapsed t: {want} (finite only for t < T0/(1-q))")
    lam_ = sp.symbols("lambda_", positive=True)
    out["scale_covariance"] = _check(
        sp.simplify(want.subs({t: lam_ * t, T0: lam_ * T0}, simultaneous=True) - want) == 0,
        "t -> k t, T0 -> k T0 leaves the cycle count (and so phase in degrees) unchanged: no absolute frequency")
    k = sp.symbols("k", integer=True, positive=True)
    out["power_p=2_total"] = _check(sp.summation(k ** -2, (k, 1, sp.oo)) == sp.pi ** 2 / 6, "p = 2: total = zeta(2) T0 = pi^2/6 T0")
    # Convergence is tested with Sum.is_convergent(); SymPy leaves sum k^(-1/2) unevaluated
    # rather than returning oo (see docs/ledger.md, L-002).
    for p_val, label in [(sp.Rational(1, 2), "1/2"), (1, "1"), (sp.Rational(3, 2), "3/2"), (2, "2")]:
        conv = sp.Sum(k ** -p_val, (k, 1, sp.oo)).is_convergent()
        out[f"power_p={label}_convergence"] = _check(
            conv == (p_val > 1), f"p = {label}: total finite = {conv} (finite iff p > 1)")
    pp = sp.symbols("p", positive=True)
    ratio = ((n + 1) / (n + 2)) ** pp
    out["power_ratio_tends_to_1"] = _check(sp.limit(ratio, n, sp.oo) == 1, "q_n = ((n+1)/(n+2))^p -> 1: a varying ratio")

    Wf = sp.Function("W")
    E = sp.eye(3) + sp.sin(sp.sqrt(3) * Wf(t)) / sp.sqrt(3) * M + (1 - sp.cos(sp.sqrt(3) * Wf(t))) / 3 * M ** 2
    out["varying_rate_is_reparametrization"] = _check(
        _is_zero_matrix(E.diff(t) - Wf(t).diff(t) * M * E),
        "with omega(t) = W'(t), x(t) = exp(W(t) M) x0 solves dx/dt = omega(t) M x: same orbit, new timing")
    return out


def all_checks() -> dict:
    return {"UTE-001": ute001(), "UTE-002": ute002(), "UTE-003": ute003()}


if __name__ == "__main__":
    res = all_checks()
    for stage, checks in res.items():
        for name, c in checks.items():
            print(f"{'PASS' if c['holds'] else 'FAIL'}  {stage}  {name}: {c['detail']}")
    print(json.dumps({k: all(c["holds"] for c in v.values()) for k, v in res.items()}))
