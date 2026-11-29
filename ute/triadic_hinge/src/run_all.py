"""Run UTE-001 to UTE-003 and write everything to results/.

    python3 src/run_all.py            # experiments, figures, symbolic checks, tests
    python3 src/run_all.py --no-tests # skip the pytest run

Outputs (all under results/): ute001.json, ute002.json, ute003.json,
symbolic.json, pytest.txt, figures/*.png, manifest.json (versions, seed,
config, git commit, sha256 of every output).
"""
from __future__ import annotations

import hashlib
import json
import math
import platform
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import matplotlib
import numpy as np
import scipy
import sympy

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

import clock as C  # noqa: E402
import phase as P  # noqa: E402
import symbolic  # noqa: E402
import triad as T  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
FIGS = RESULTS / "figures"

SEED = 20261129
CONFIG = {
    "seed": SEED,
    "ute001": {
        "x0_nonzero_sum": [1.0, 0.2, -0.5],
        "x0_neutral_sum": [1.0, -1.0, 0.0],
        "omega": 1.3,
        "drift_h": 0.01,
        "drift_tau_end": 100.0,
        "adaptive_tau_end": 1000.0,
        "adaptive_tolerances": [[1e-3, 1e-6], [1e-6, 1e-9], [1e-10, 1e-12]],
        "convergence": {"omega": 1.0, "tau_end": 5.0,
                        "steps": {"euler": [0.02, 0.01, 0.005, 0.0025],
                                  "implicit_midpoint": [0.1, 0.05, 0.025, 0.0125],
                                  "rk4": [0.2, 0.1, 0.05, 0.025]}},
    },
    "ute002": {
        "deltas": list(np.round(np.linspace(0, np.pi, 25), 6)),
        "epsilons": list(np.round(np.linspace(-0.9, 1.5, 25), 6)),
        "skew_weights": [1.0, 0.5, 2.0],
        "circulant_eps": 0.05,
        "tau_end": 20.0,
    },
    "ute003": {
        "q_sweep": [0.05, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 0.95, 0.99],
        "p_sweep": [0.5, 1.0, 1.5, 2.0, 3.0],
        "q_clock": 0.8,
        "random_ratio": {"q_lo": 0.6, "q_hi": 0.9, "N": 400},
        "clocked_triad_cycles": 25,
    },
}

# ----------------------------------------------------------------- style
# Categorical slots in fixed order (validated reference palette, light mode).
BLUE, ORANGE, AQUA, YELLOW, MAGENTA, GREEN = "#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17"
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({
    "figure.dpi": 150, "savefig.dpi": 150, "font.size": 9, "axes.titlesize": 10,
    "axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2, "ytick.color": INK2,
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
    "grid.color": GRID, "grid.linewidth": 0.6, "lines.linewidth": 1.6, "lines.markersize": 6,
    "legend.frameon": False, "figure.facecolor": "white", "axes.facecolor": "white",
    "text.color": INK,
})


def _end_label(ax, x, y, text, color):
    ax.annotate(text, (x[-1], y[-1]), xytext=(4, 0), textcoords="offset points",
                va="center", fontsize=8, color=INK)
    ax.plot([], [], color=color)


def _save(fig, name):
    FIGS.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIGS / name, bbox_inches="tight")
    plt.close(fig)


def _f(v):
    """JSON-friendly floats (inf stays as the string 'inf')."""
    if isinstance(v, (list, tuple, np.ndarray)):
        return [_f(e) for e in v]
    if isinstance(v, (complex, np.complexfloating)):
        return {"re": _f(v.real), "im": _f(v.imag)}
    if isinstance(v, (bool, np.bool_)):
        return bool(v)
    if isinstance(v, (int, np.integer)):
        return int(v)
    v = float(v)
    return "inf" if math.isinf(v) else v


# ----------------------------------------------------------------- UTE-001

def run_ute001() -> dict:
    cfg = CONFIG["ute001"]
    x0 = np.array(cfg["x0_nonzero_sum"])
    x0n = np.array(cfg["x0_neutral_sum"])
    w = cfg["omega"]
    out = {"status_key": "proved within model unless marked 'numerically observed'"}

    tau = np.linspace(0, 20, 401)
    out["closed_form_vs_scipy_expm_max_abs"] = _f(np.abs(T.analytic(tau, x0, w) - T.expm_solution(tau, x0, w)).max())
    t, xd, _ = T.adaptive(x0, w, 20.0, "DOP853", 1e-12, 1e-14)
    out["closed_form_vs_DOP853_max_abs"] = _f(np.abs(T.analytic(t, x0, w) - xd).max())
    out["eigenvalues"] = _f(np.sort_complex(T.eigenvalues(w)))
    out["period"] = _f(T.period(w))
    out["first_return_numerical"] = _f(T.first_return(x0, w))
    off, A, phi0 = T.neutral_sum_form(tau, x0, w)
    out["nonzero_sum_case"] = {"x0": _f(x0), "sum": _f(x0.sum()), "offset_s_over_3": _f(off),
                               "common_amplitude": _f(A), "phase0_rad": _f(phi0)}
    out["controls"] = {
        "omega_zero_max_motion": _f(np.abs(T.analytic(tau, x0, 0.0) - x0).max()),
        "axis_state_max_motion": _f(np.abs(T.analytic(tau, [0.3, 0.3, 0.3], w) - 0.3).max()),
        "negative_omega_equals_time_reversal_max_abs": _f(np.abs(T.analytic(tau, x0, -w) - T.analytic(-tau, x0, w)).max()),
    }

    h, te = cfg["drift_h"], cfg["drift_tau_end"]
    drift_rows, curves = [], {}
    for m in ["euler", "rk4", "implicit_midpoint", "exact_step"]:
        tt, x = T.FIXED_STEP_METHODS[m](x0, w, te, h)
        q = T.quadratic_invariant(x)
        rel = T.relative_drift(q)
        curves[m] = (tt, rel)
        drift_rows.append({
            "method": m, "h": h, "tau_end": te, "steps": len(tt) - 1,
            "rel_drift_sq_end": _f(rel[-1]),
            "rel_drift_sq_predicted": _f((T.predicted_quadratic(m, x0, w, h, len(tt) - 1) - q[0]) / q[0]),
            "max_abs_drift_sum": _f(np.abs(T.drift(T.linear_invariant(x))).max()),
            "state_error_end": _f(np.linalg.norm(x[-1] - T.analytic([te], x0, w)[0])),
        })
    out["fixed_step_drift"] = drift_rows

    adaptive_rows = []
    for rtol, atol in cfg["adaptive_tolerances"]:
        for meth in ["RK45", "DOP853"]:
            tt, x, nfev = T.adaptive(x0, w, cfg["adaptive_tau_end"], meth, rtol, atol)
            rel = T.relative_drift(T.quadratic_invariant(x))
            if meth == "RK45" and rtol == 1e-6:
                curves["RK45 rtol 1e-6"] = (tt, rel)
            if meth == "DOP853" and rtol == 1e-10:
                curves["DOP853 rtol 1e-10"] = (tt, rel)
            adaptive_rows.append({"method": meth, "rtol": rtol, "atol": atol, "tau_end": cfg["adaptive_tau_end"],
                                  "nfev": int(nfev), "rel_drift_sq_end": _f(rel[-1]),
                                  "max_abs_drift_sum": _f(np.abs(T.drift(T.linear_invariant(x))).max()),
                                  "max_state_error": _f(np.abs(x - T.analytic(tt, x0, w)).max())})
    out["adaptive_drift"] = adaptive_rows
    out["adaptive_drift_status"] = "numerically observed within model"

    conv = cfg["convergence"]
    out["convergence"] = {}
    conv_data = {}
    for m, steps in conv["steps"].items():
        slope, errs = T.observed_order(m, x0, conv["omega"], conv["tau_end"], steps)
        out["convergence"][m] = {"steps": steps, "errors": _f(errs), "fitted_order": _f(slope),
                                 "nominal_order": T.NOMINAL_ORDER[m]}
        conv_data[m] = (steps, errs, slope)

    # ---- figures
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.2), sharey=True)
    for ax, xs, title in [(axes[0], x0n, "neutral sum: a+h+b = 0"), (axes[1], x0, f"nonzero sum: a+h+b = {x0.sum():.1f}")]:
        tt = np.linspace(0, 2 * T.period(w), 400)
        xx = T.analytic(tt, xs, w)
        for j, (lab, col, ls) in enumerate([("a", BLUE, "-"), ("h", ORANGE, "--"), ("b", AQUA, ":")]):
            ax.plot(tt, xx[:, j], color=col, ls=ls, label=lab)
            _end_label(ax, tt, xx[:, j], lab, col)
        ax.axhline(xs.sum() / 3, color=INK2, lw=0.8, ls=(0, (2, 3)))
        ax.annotate("s/3", (0, xs.sum() / 3), xytext=(2, 3), textcoords="offset points", fontsize=7, color=INK2)
        ax.set_title(title)
        ax.set_xlabel("τ (dimensionless), two periods")
    axes[0].set_ylabel("amplitude")
    axes[1].legend(loc="upper left", bbox_to_anchor=(1.04, 1.0), fontsize=8)
    fig.suptitle(f"UTE-001 · triad trajectories, ω = {w}: equal amplitudes, 120° apart, h lags a", fontsize=10, y=1.03)
    _save(fig, "ute001_trajectories.png")

    fig, ax = plt.subplots(figsize=(7.5, 3.8))
    styles = [("euler", "Euler (grows)", BLUE, "-"), ("rk4", "RK4 (shrinks)", ORANGE, "-"),
              ("RK45 rtol 1e-6", "SciPy RK45, rtol 1e-6", AQUA, "--"), ("DOP853 rtol 1e-10", "SciPy DOP853, rtol 1e-10", YELLOW, "--"),
              ("implicit_midpoint", "implicit midpoint", MAGENTA, ":"), ("exact_step", "exact step", GREEN, ":")]
    for key, lab, col, ls in styles:
        tt, rel = curves[key]
        y = np.maximum(np.abs(rel), 1e-17)
        mask = tt <= te
        ax.plot(tt[mask], y[mask], color=col, ls=ls, label=lab)
    ax.set_yscale("log")
    ax.set_xlim(0, te)
    ax.set_xlabel("τ")
    ax.set_ylabel("|relative change of a²+h²+b²|")
    ax.set_title(f"UTE-001 · drift of a²+h²+b² (fixed steps h = {h}; ω = {w})\nmidpoint and exact step: rounding only; values of exactly 0 drawn at 1e-17", fontsize=9)
    ax.legend(loc="upper left", bbox_to_anchor=(1.02, 1.0), fontsize=7.5)
    _save(fig, "ute001_drift.png")

    fig, ax = plt.subplots(figsize=(5.5, 3.8))
    for (m, col, mk) in [("euler", BLUE, "o"), ("implicit_midpoint", MAGENTA, "s"), ("rk4", ORANGE, "^")]:
        steps, errs, slope = conv_data[m]
        ax.loglog(steps, errs, color=col, marker=mk, label=f"{m}: fitted order {slope:.2f}")
        ax.annotate(f"{m}\norder {slope:.2f}", (steps[0], errs[0]), xytext=(5, 0), textcoords="offset points", fontsize=7.5, va="center")
    ax.set_xlabel("step size h")
    ax.set_ylabel(f"global error at τ = {conv['tau_end']}")
    ax.set_title("UTE-001 · convergence against the closed form")
    ax.legend(fontsize=7.5, loc="lower left")
    _save(fig, "ute001_convergence.png")
    return out


# ----------------------------------------------------------------- UTE-002

def run_ute002() -> dict:
    cfg = CONFIG["ute002"]
    out = {}
    theta = np.linspace(0, 4 * np.pi, 600)
    cases = [("balanced: equal, 120° apart", np.ones(3), P.SYMMETRIC_PHASES),
             ("S = 0, Q ≠ 0: amps (1,1,√2), 0°/90°/225°", *P.CANCEL_NOT_CONSTANT),
             ("Q = 0, S ≠ 0: equal amps, 0°/60°/120°", *P.CONSTANT_NOT_CANCEL)]
    out["cases"] = []
    for name, amps, phases in cases:
        S, Q = P.phasor_sums(amps, phases)
        out["cases"].append({"name": name, "amps": _f(amps), "phases_deg": _f(np.degrees(phases)),
                             "S": _f(S), "Q": _f(Q), "predicted": {k: _f(v) for k, v in P.predicted_sums(amps, phases).items()},
                             "measured": {k: _f(v) for k, v in P.measured_sums(amps, phases).items()},
                             "is_balanced": P.is_balanced(amps, phases), "equal_and_120": P.equal_and_120(amps, phases)})
    out["single_channel_readings_A=1"] = P.single_channel_readings(1.0)

    deltas, epss = np.array(cfg["deltas"]), np.array(cfg["epsilons"])
    sweep_d = [P.measured_sums(*P.phase_offset_case(d)) for d in deltas]
    sweep_e = [P.measured_sums(*P.amplitude_case(e)) for e in epss]
    pd, pe = P.phase_offset_prediction(deltas), P.amplitude_prediction(epss)
    out["phase_offset_sweep"] = {"delta": _f(deltas), "measured": {k: _f([s[k] for s in sweep_d]) for k in pd},
                                 "predicted": {k: _f(v) for k, v in pd.items()},
                                 "max_abs_mismatch": _f(max(abs(s[k] - pd[k][i]) for i, s in enumerate(sweep_d) for k in pd))}
    out["amplitude_sweep"] = {"epsilon": _f(epss), "measured": {k: _f([s[k] for s in sweep_e]) for k in pe},
                              "predicted": {k: _f(v) for k, v in pe.items()},
                              "max_abs_mismatch": _f(max(abs(s[k] - pe[k][i]) for i, s in enumerate(sweep_e) for k in pe))}

    x0 = np.array(CONFIG["ute001"]["x0_nonzero_sum"])
    tau = np.linspace(0, cfg["tau_end"], 2001)
    c = np.array(cfg["skew_weights"])
    eps = cfg["circulant_eps"]
    gens = [("equal skew couplings (the spec)", T.M), (f"unequal skew c = ({c[0]:g}, {c[1]:g}, {c[2]:g})", P.skew_generator(c)),
            (f"cyclic non-skew, ε = {eps}", P.circulant_generator(eps))]
    out["coupling_asymmetry"] = []
    traj = {}
    for name, G in gens:
        x = P.evolve(G, x0, tau)
        traj[name] = x
        row = {"name": name, **P.invariant_report(G, x0, tau)}
        out["coupling_asymmetry"].append(row)
    Om, par, amp, lag = P.skew_component_waves(c, x0)
    out["unequal_skew_waves"] = {"frequency": _f(Om), "offsets": _f(par), "amplitudes": _f(amp),
                                 "phase_lags_deg": _f(np.degrees(lag)), "conserved_c_dot_x": _f(np.dot(c, x0)),
                                 "equal_and_120": P.equal_and_120(amp, -lag, tol=1e-3)}
    out["circulant_rates"] = {"sum_decay_rate": _f(-eps), "perp_sq_growth_rate": _f(eps),
                              "rotation_rate": _f(np.sqrt(3) * (2 + eps) / 2),
                              "max_abs_vs_exact": _f(np.abs(traj[gens[2][0]] - P.circulant_prediction(eps, x0, tau)).max())}
    out["summary_table"] = [
        {"coupling": "equal skew (spec)", "sum_kept": True, "sq_kept": True, "equal_amp_120": True},
        {"coupling": "unequal skew", "sum_kept": False, "sq_kept": True, "equal_amp_120": False,
         "note": "c.x is kept instead of a+h+b"},
        {"coupling": "cyclic non-skew", "sum_kept": False, "sq_kept": False, "equal_amp_120": True,
         "note": "the pattern survives inside a growing envelope"},
    ]

    # ---- figures
    fig, axes = plt.subplots(2, 3, figsize=(10, 4.6), sharex=True)
    for j, (name, amps, phases) in enumerate(cases):
        u = P.signals(theta, amps, phases)
        axes[0, j].plot(theta, u.sum(1), color=BLUE)
        axes[1, j].plot(theta, (u ** 2).sum(1), color=ORANGE)
        axes[0, j].set_title(name, fontsize=8.5)
        axes[1, j].set_xlabel("θ (rad)")
        axes[0, j].set_ylim(-2.3, 2.3)
        axes[1, j].set_ylim(0, 3.2)
    axes[0, 0].set_ylabel("signed sum Σ u_j")
    axes[1, 0].set_ylabel("squared sum Σ u_j²")
    fig.suptitle("UTE-002 · signed cancellation and a constant squared sum are separate properties", fontsize=10, y=1.03)
    _save(fig, "ute002_sums.png")

    fig, axes = plt.subplots(2, 2, figsize=(8.5, 5), sharex="col")
    for col, (xs, pred, meas, xl) in enumerate([(deltas, pd, sweep_d, "phase offset δ of one channel (rad)"),
                                                (epss, pe, sweep_e, "amplitude change ε of one channel")]):
        for row, (k, lab, color) in enumerate([("signed_sum_amplitude", "amplitude of Σ u_j  (|S|)", BLUE),
                                               ("squared_sum_oscillation", "oscillation of Σ u_j²  (|Q|/2)", ORANGE)]):
            ax = axes[row, col]
            ax.plot(xs, pred[k], color=color, label="analytic")
            ax.plot(xs, [m[k] for m in meas], ls="none", marker="o", mfc="white", mec=color, label="sampled")
            ax.set_ylabel(lab, fontsize=8)
            if row == 1:
                ax.set_xlabel(xl)
            if row == 0 and col == 0:
                ax.legend(fontsize=7.5)
    fig.suptitle("UTE-002 · perturbing one channel of the balanced set (A = 1)", fontsize=10, y=1.03)
    _save(fig, "ute002_sweeps.png")

    fig, axes = plt.subplots(3, 3, figsize=(10.5, 6.6), sharex=True, sharey="row")
    for j, (name, _) in enumerate(gens):
        x = traj[name]
        for k, (lab, col, ls) in enumerate([("a", BLUE, "-"), ("h", ORANGE, "--"), ("b", AQUA, ":")]):
            axes[0, j].plot(tau, x[:, k], color=col, ls=ls, label=lab)
        axes[0, j].set_title(name, fontsize=8.5)
        axes[1, j].plot(tau, x.sum(1) - x[0].sum(), color=YELLOW)
        q2 = (x ** 2).sum(1)
        axes[2, j].plot(tau, (q2 - q2[0]) / q2[0], color=MAGENTA)
        axes[2, j].set_xlabel("τ")
    axes[0, 2].legend(loc="upper left", bbox_to_anchor=(1.03, 1.0), fontsize=7.5)
    axes[0, 0].set_ylabel("a, h, b")
    axes[1, 0].set_ylabel("change in a + h + b")
    axes[2, 0].set_ylabel("relative change\nin a² + h² + b²")
    fig.suptitle("UTE-002 · coupling asymmetry: skew-symmetry keeps a²+h²+b²; equal couplings keep a+h+b and the 120° pattern", fontsize=9.5, y=1.02)
    _save(fig, "ute002_asymmetry.png")
    return out


# ----------------------------------------------------------------- UTE-003

def run_ute003() -> dict:
    cfg = CONFIG["ute003"]
    out = {"units": "every duration is in units of T0; no physical units are assigned"}
    rows = []
    for q in cfg["q_sweep"]:
        rows.append({"q": q, "total_closed_form": _f(C.total_geometric(q)),
                     **{f"S_{N}": _f(math.fsum(C.durations_geometric(N, q))) for N in (10, 100, 1000)},
                     "cycles_to_reach_99pct_of_total": _f(math.ceil(math.log(0.01) / math.log(q)))})
    out["geometric_sweep"] = rows
    out["expanding_q=1.1"] = {f"S_{N}": _f(C.partial_sum_geometric(N, 1.1)) for N in (10, 100, 1000)}
    out["constant_q=1"] = {f"S_{N}": _f(float(N)) for N in (10, 100, 1000)}

    prow = []
    for p in cfg["p_sweep"]:
        prow.append({"p": p, "total": _f(C.total_power(p)),
                     **{f"S_{N}": _f(math.fsum(C.durations_power(N, p))) for N in (10, 1000, 100000)}})
    out["power_sweep"] = prow

    rr = cfg["random_ratio"]
    d_r, r_r = C.durations_random_ratio(rr["N"], rr["q_lo"], rr["q_hi"], SEED)
    out["random_ratio"] = {**rr, "seed": SEED, "total": _f(math.fsum(d_r)),
                           "bounds": [_f(1 / (1 - rr["q_lo"])), _f(1 / (1 - rr["q_hi"]))],
                           "mean_ratio": _f(r_r.mean())}

    q = cfg["q_clock"]
    d = C.durations_geometric(400, q)
    tz = C.total_geometric(q)
    gaps = 10.0 ** -np.arange(1, 10)
    out["zeno"] = {"q": q, "zeno_point": _f(tz), "time_before_zeno_point": _f(gaps),
                   "cycles_completed": _f(C.phase_cycles(tz - gaps, d)),
                   "cycles_per_decade_predicted": _f(np.log(10) / abs(np.log(q))),
                   "status": "proved within model: infinitely many cycles before elapsed time T0/(1-q); "
                             "the law says nothing about what happens after it"}

    t = np.linspace(0, 0.95 * tz, 50)
    errs = []
    for k in [1e-3, 2.5, 1e6]:
        errs.append(float(np.abs(C.phase_degrees(k * t, C.durations_geometric(400, q, k)) - C.phase_degrees(t, d)).max()))
    out["scale_covariance_max_abs_degrees"] = _f(max(errs))

    x0 = np.array(CONFIG["ute001"]["x0_nonzero_sum"])
    dc = C.durations_geometric(cfg["clocked_triad_cycles"], q)
    tt, xx = C.triad_under_clock(x0, dc, samples_per_cycle=64)
    ends = np.searchsorted(tt, C.cycle_starts(dc)[1:] - 1e-12)
    om = lambda s: 1 + 0.5 * np.sin(s)  # noqa: E731
    W = lambda s: s + 0.5 * (1 - np.cos(s))  # noqa: E731
    ts, xn, xe = C.triad_smooth_rate(x0, om, W, 30.0)
    out["clocked_triad"] = {"cycles": cfg["clocked_triad_cycles"], "elapsed_at_end": _f(tt[-1]), "zeno_point": _f(tz),
                            "max_return_error_at_cycle_ends": _f(np.abs(xx[ends] - x0).max()),
                            **C.orbit_summary(xx),
                            "smooth_rate_vs_reparametrized_exact_max_abs": _f(np.abs(xn - xe).max()),
                            "status": "proved within model: a scalar rate omega(t) only reparametrizes the same orbit"}

    # ---- figures
    fig, ax = plt.subplots(figsize=(7.5, 3.8))
    N = 100
    n = np.arange(N + 1)
    laws = [("constant, q = 1", C.durations_constant(N), BLUE, "-"),
            (f"geometric, q = {q}", C.durations_geometric(N, q), ORANGE, "-"),
            ("power, p = 2", C.durations_power(N, 2.0), AQUA, "--"),
            ("power, p = 1", C.durations_power(N, 1.0), YELLOW, "--"),
            (f"random ratio U[{rr['q_lo']}, {rr['q_hi']}]", C.durations_random_ratio(N, rr["q_lo"], rr["q_hi"], SEED)[0], MAGENTA, ":")]
    for lab, dd, col, ls in laws:
        y = C.cycle_starts(dd)
        ax.plot(n, y, color=col, ls=ls, label=lab)
    ax.axhline(tz, color=INK2, lw=0.8, ls=(0, (2, 3)))
    ax.annotate(f"T0/(1−q) = {tz:g}", (2, tz), xytext=(0, 3), textcoords="offset points", fontsize=7, color=INK2)
    ax.set_yscale("log")
    ax.set_xlim(0, N)
    ax.set_xlabel("cycle n")
    ax.set_ylabel("elapsed duration (units of T0)")
    ax.set_title("UTE-003 · elapsed duration after n cycles, by clock law")
    ax.legend(fontsize=7.5, loc="upper left", bbox_to_anchor=(1.02, 1.0))
    _save(fig, "ute003_clocks.png")

    fig, axes = plt.subplots(1, 2, figsize=(10, 3.8))
    qs = np.linspace(0.02, 0.99, 200)
    axes[0].plot(qs, 1 / (1 - qs), color=BLUE, label="T0/(1−q), infinitely many cycles")
    for N_, col, mk in [(10, ORANGE, "o"), (100, AQUA, "s")]:
        axes[0].plot(cfg["q_sweep"], [C.partial_sum_geometric(N_, qq) for qq in cfg["q_sweep"]], ls="none",
                     marker=mk, mfc="white", mec=col, label=f"first {N_} cycles")
    axes[0].set_yscale("log")
    axes[0].set_xlabel("fixed ratio q")
    axes[0].set_ylabel("total duration (units of T0)")
    axes[0].set_title("geometric: finite total for every q < 1")
    axes[0].legend(fontsize=7.5)
    Ns = np.unique(np.logspace(0, 5, 60).astype(int))
    for p, col, ls in zip(cfg["p_sweep"], [BLUE, ORANGE, AQUA, YELLOW, MAGENTA], ["-", "-", "--", "--", ":"]):
        cs = np.cumsum(C.durations_power(int(Ns[-1]), p))[Ns - 1]
        axes[1].plot(Ns, cs, color=col, ls=ls, label=f"p = {p}" + (" (finite)" if p > 1 else " (diverges)"))
        axes[1].annotate(f"p = {p}", (Ns[-1], cs[-1]), xytext=(4, 0), textcoords="offset points", va="center", fontsize=7.5)
    axes[1].set_xscale("log")
    axes[1].set_yscale("log")
    axes[1].set_xlim(1, Ns[-1] * 12)
    axes[1].set_xlabel("cycles N")
    axes[1].set_ylabel("elapsed duration (units of T0)")
    axes[1].set_title("power law T0 (n+1)^(−p): finite iff p > 1")
    axes[1].legend(fontsize=7.5, loc="upper left")
    fig.suptitle("UTE-003 · parameter sweeps", fontsize=10, y=1.03)
    _save(fig, "ute003_totals.png")

    fig, axes = plt.subplots(1, 2, figsize=(10, 3.6))
    tg = np.linspace(0, tz * (1 - 1e-9), 4000)
    tg = np.concatenate([tg, tz - np.logspace(-1, -9, 200)])
    tg.sort()
    axes[0].plot(tg, C.phase_cycles(tg, d), color=ORANGE, label=f"geometric, q = {q}")
    axes[0].plot(tg, C.phase_cycles(tg, C.durations_constant(400)), color=BLUE, label="constant, q = 1")
    axes[0].axvline(tz, color=INK2, lw=0.8, ls=(0, (2, 3)))
    axes[0].annotate(f"Zeno point\nt = T0/(1−q) = {tz:g}", (tz, 60), xytext=(-6, 0), textcoords="offset points",
                     fontsize=7.5, color=INK2, ha="right")
    axes[0].set_xlabel("elapsed duration t (units of T0)")
    axes[0].set_ylabel("accumulated phase (cycles; ×360 for degrees)")
    axes[0].set_ylim(0, 100)
    axes[0].legend(fontsize=7.5, loc="upper left")
    axes[0].set_title("phase runs away at T0/(1−q)")
    tt2 = np.linspace(0, tt[-1], 20000)
    axes[1].plot(tt, xx[:, 0], color=BLUE, lw=0.9, label="a(t)")
    axes[1].axvline(tz, color=INK2, lw=0.8, ls=(0, (2, 3)))
    axes[1].set_xlabel("elapsed duration t (units of T0)")
    axes[1].set_ylabel("a")
    axes[1].set_title(f"triad driven by the clock: {cfg['clocked_triad_cycles']} returns to x0 before t = {tz:g}")
    del tt2
    fig.suptitle("UTE-003 · geometric contraction: finite duration, unbounded phase", fontsize=10, y=1.03)
    _save(fig, "ute003_zeno.png")
    return out


# ----------------------------------------------------------------- manifest

def _json_default(o):
    if isinstance(o, (np.bool_, np.integer, np.floating, np.complexfloating, np.ndarray)):
        return _f(o)
    raise TypeError(type(o).__name__)


def _dump(obj) -> str:
    return json.dumps(obj, indent=1, ensure_ascii=False, default=_json_default) + "\n"

def _git(*args):
    try:
        return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
    except Exception:  # noqa: BLE001
        return None


def main(run_tests: bool = True):
    RESULTS.mkdir(exist_ok=True)
    res = {"ute001": run_ute001(), "ute002": run_ute002(), "ute003": run_ute003()}
    for k, v in res.items():
        (RESULTS / f"{k}.json").write_text(_dump(v))
    sym = symbolic.all_checks()
    (RESULTS / "symbolic.json").write_text(_dump(sym))

    test_summary = None
    if run_tests:
        r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests"],
                           cwd=ROOT, capture_output=True, text=True)
        (RESULTS / "pytest.txt").write_text(r.stdout + r.stderr)
        test_summary = (r.stdout.strip().splitlines() or [""])[-1]

    outputs = sorted(p for p in RESULTS.rglob("*") if p.is_file() and p.name != "manifest.json")
    manifest = {
        "run_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "git_commit": _git("rev-parse", "HEAD"),
        "git_dirty_paths": (_git("status", "--porcelain", "--", "src", "tests") or "").splitlines(),
        "python": platform.python_version(), "platform": platform.platform(),
        "versions": {"numpy": np.__version__, "scipy": scipy.__version__, "sympy": sympy.__version__,
                     "matplotlib": matplotlib.__version__},
        "seed": SEED, "config": CONFIG,
        "symbolic_all_hold": {k: all(c["holds"] for c in v.values()) for k, v in sym.items()},
        "pytest": test_summary,
        "outputs_sha256": {str(p.relative_to(RESULTS)): hashlib.sha256(p.read_bytes()).hexdigest() for p in outputs},
    }
    (RESULTS / "manifest.json").write_text(_dump(manifest))
    print(json.dumps({"symbolic": manifest["symbolic_all_hold"], "pytest": test_summary}, ensure_ascii=False))


if __name__ == "__main__":
    main(run_tests="--no-tests" not in sys.argv)
