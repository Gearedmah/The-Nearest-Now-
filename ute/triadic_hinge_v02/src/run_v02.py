"""Run UTE v0.2 and write results/.

    python3 src/run_v02.py all            # every section, then the manifest
    python3 src/run_v02.py <section> ...  # refs control carrier maps flows memory drift clocks exact

Settings follow docs/preregistration.md (frozen before any model was run);
any departure is logged in docs/ledger.md.
"""
from __future__ import annotations

import hashlib
import json
import math
import platform
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import scipy
from scipy.optimize import least_squares

import carrier as CR
import descent as D
import exact_checks
import models as M
import novelty as NV
from rotations import E_AB, E_H, N_HAT, SQRT3, carrier, energy, random_states, rotate, total, v01

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results"
SEED = 20261129
GOLD = (math.sqrt(5.0) - 1.0) / 2.0
CFG = {
    "seed": SEED,
    "theta": math.pi / 2,
    "ensemble": 64, "lyap_steps": 20000, "lyap_transient": 500, "twin_states": 8,
    "record_len": 2 ** 15, "period_samples": 4096,
    "kappa": 6.0, "quant_levels": 8, "verifier_L": 6, "rigid_kick": 1.0,
    "flow": {"omega": 1.0, "h": 0.01, "tau": 5000.0, "variational_states": 4,
             "beta": 0.5, "kappa": 6.0, "record_len": 2 ** 14, "record_substeps": 45},
    "memory": {"kappa": [0.5, 1.0, 2.0, 4.0], "mu": [0.5, 2.0, 8.0], "twin_states": 8},
    "drift": {"omega": 1.0, "substeps": 90},
    "clocks": {"ticks": 2000, "window": 200, "theta0": math.pi / 2, "kappa": 6.0,
               "laws": [["constant", {}], ["geometric", {"q": 0.9}], ["geometric", {"q": 0.99}],
                        ["geometric", {"q": 136 / 137}], ["power", {"p": 2.0}], ["power", {"p": 1.0}],
                        ["power", {"p": 0.5}], ["floored", {"f": 0.25, "q": 0.99}],
                        ["stretched", {"lam": 0.1, "beta": 0.5}], ["ascending", {"q": 1.001}]],
               "frozen_thetas": [0.001, 0.003, 0.01, 0.02, 0.05, 0.1, 0.2, 0.3926990817, 0.5,
                                 0.7853981634, 1.0, 1.25, 1.5707963268, 2.0, 2.5, 3.1415926536]},
    "thresholds": {"chaotic": 0.02, "chaotic_fraction": 0.10, "lyap_zero": 0.005,
                   "lz_rhyme": 0.05, "lzma_rhyme": 0.05, "lz_imported": 0.2,
                   "twin_decades": 1.0, "twin_agree_rel": 0.15, "twin_agree_abs": 0.01},
}
TH = CFG["thresholds"]


def save(name: str, obj) -> None:
    RES.mkdir(parents=True, exist_ok=True)
    (RES / f"{name}.json").write_text(json.dumps(obj, indent=1, default=_enc))


def _enc(o):
    if isinstance(o, (np.floating,)):
        return float(o)
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, np.bool_):
        return bool(o)
    if isinstance(o, np.ndarray):
        return o.tolist()
    raise TypeError(type(o))


def ens(n=None, seed=SEED):
    return random_states(CFG["ensemble"] if n is None else n, seed)


def decide(chaotic_frac, period, takes_input, lz, twin_decades, max_abs_lyap, lzma_slope):
    """The preregistered decision rules, in their preregistered order.
    A NaN anywhere is an error, never a verdict (ledger L-v2-005)."""
    for v in (chaotic_frac, lz, twin_decades, max_abs_lyap, lzma_slope):
        if not np.isfinite(v):
            raise ValueError("non-finite input to decide()")
    if chaotic_frac >= TH["chaotic_fraction"]:
        return "GENERATED"
    if period is not None:
        return "REPEAT"
    if takes_input and lz > TH["lz_imported"] and twin_decades < TH["twin_decades"]:
        return "IMPORTED"
    if max_abs_lyap < TH["lyap_zero"] and lz < TH["lz_rhyme"] and lzma_slope < TH["lzma_rhyme"]:
        return "RHYME"
    return "UNDECIDED"


def record_stats(sym) -> dict:
    return {"lz_rate": NV.lz_rate(sym), "lzma_slope": NV.compression_slope(sym),
            "block_h": NV.entropy_rate_blocks(sym, 10).tolist()}


# ------------------------------------------------------------------ refs

def sec_refs():
    N = CFG["record_len"]
    out = {}
    xs = NV.logistic(N)
    s = (xs > 0.5).astype(int)
    out["logistic"] = {"lyap": NV.logistic_lyap(200000), "known": math.log(2), **record_stats(s)}
    rng = np.random.default_rng(SEED)
    out["coin"] = {"known_h": 1.0, **record_stats(rng.integers(0, 2, N))}
    out["iid8"] = {"known_h": 3.0, **record_stats(rng.integers(0, 8, N))}
    X = NV.circle_rotation(N, GOLD, 0.01)
    s = (2 * (X[:, 0] > 0) + (X[:, 1] > 0)).astype(int)
    out["golden_rotation"] = {"period": NV.exact_period(X[:4096]), "closest": NV.closest_return(X), **record_stats(s)}
    X = NV.circle_rotation(N, 3 / 7, 0.01)
    s = (2 * (X[:, 0] > 0) + (X[:, 1] > 0)).astype(int)
    out["rotation_3_7"] = {"period": NV.exact_period(X[:4096]), **record_stats(s)}
    X = NV.circle_rotation(N, 3 / 7, 0.0)
    s = (2 * (X[:, 0] > 0) + (X[:, 1] > 0)).astype(int)
    out["rotation_3_7_on_boundary"] = {"note": "L-v2-002: started on a partition boundary",
                                        "block_h": NV.entropy_rate_blocks(s, 10).tolist(),
                                        "distinct_symbols_at_returns": int(len(set(s[::7].tolist())))}
    out["standard_map"] = {str(K): {"lyap": NV.standard_map_lyap(K, 200000), "approx": math.log(K / 2)}
                           for K in (10.0, 20.0)}
    out["lz_classic"] = NV.lz76_complexity([int(c) for c in "0001101001000101"])
    save("references", out)


# --------------------------------------------------------------- control

def sec_control():
    v01_dir = ROOT.parent / "triadic_hinge"
    recorded = {}
    for line in (RES / "v01_control_hashes.txt").read_text().split("\n"):
        if line.strip():
            h, p = line.split()
            recorded[p] = h
    now = {p: hashlib.sha256((v01_dir / p).read_bytes()).hexdigest() for p in recorded}
    om, x0 = 1.3, np.array([1.0, 0.2, -0.5])
    tau = np.linspace(0, 50, 501)
    diff = float(np.abs(v01.analytic(tau, x0, om) - carrier(x0[None, :].repeat(len(tau), 0), SQRT3 * om * tau)).max())
    v01_json = json.loads((v01_dir / "results" / "ute001.json").read_text())
    # rerun one v0.1 number with v0.1's own code: Euler drift over tau=100, h=0.01, omega=1.3
    _, xe = v01.euler(x0, 1.3, 100.0, 0.01)
    q0 = v01.quadratic_invariant(x0)
    euler_rel = float((v01.quadratic_invariant(xe[-1]) - q0) / q0)
    save("control", {"v01_files_unchanged": now == recorded, "hashes": now,
                     "carrier_vs_v01_analytic_max_diff": diff,
                     "v01_euler_rel_change_rerun": euler_rel,
                     "v01_json_keys": list(v01_json.keys())[:20]})


# --------------------------------------------------------------- carrier

def sec_carrier():
    out = {}
    th = CFG["theta"]
    x0 = random_states(1, SEED + 7)[0]
    # v0.1 sampled every theta of phase, using v0.1's own analytic solution
    om = 1.0
    tau = np.arange(4096) * th / (SQRT3 * om)
    X = v01.analytic(tau, x0, om)
    r = CR.carrier_residual(X)
    out["v01"] = {"rms_residual_rel": r["rms_residual_rel"], "axis": r["axis"], "angle": r["angle"]}
    # O2s (state-dependent rate, axis fixed): sampled at fixed external intervals
    m2 = M.RateModulated(om, CFG["flow"]["beta"])
    dt = th / (SQRT3 * om)
    sub = 45
    x, Xs = x0.copy(), [x0.copy()]
    for _ in range(4095):
        for _ in range(sub):
            x = m2.step(x, dt / sub)
        Xs.append(x.copy())
    r = CR.carrier_residual(np.array(Xs))
    out["O2s"] = {"rms_residual_rel": r["rms_residual_rel"]}
    k = M.Kicked(th, CFG["kappa"], axis=E_AB)
    x, Xs = x0.copy(), [x0.copy()]
    for _ in range(4095):
        x = k.step(x)
        Xs.append(x.copy())
    r = CR.carrier_residual(np.array(Xs))
    out["O3k_ab"] = {"rms_residual_rel": r["rms_residual_rel"]}
    # a message on the carrier
    rng = np.random.default_rng(SEED)
    bits = rng.integers(0, 2, 64)
    t, Xf, Xm = CR.fm_transmit(x0, bits)
    got = CR.fm_receive(t, Xf, x0)
    perm = rng.permutation(bits)                    # same number of ones, different order
    _, _, Xm2 = CR.fm_transmit(x0, perm)
    other = np.array(bits)
    other[0] = 1 - other[0]                          # one more or one fewer one
    _, _, Xm3 = CR.fm_transmit(x0, other)
    out["fm"] = {
        "bits": bits.tolist(), "bit_errors": int(np.sum(got != bits)),
        "max_sum_change": float(np.abs(total(Xf) - total(x0)).max()),
        "max_energy_change": float(np.abs(energy(Xf) - energy(x0)).max()),
        "marks_identical_same_count": bool(len(Xm) == len(Xm2) and np.array_equal(Xm, Xm2)),
        "messages_differ": bool(not np.array_equal(bits, perm)),
        "marks_len": [len(Xm), len(Xm2), len(Xm3)],
        "marks_prefix_identical_other_count": bool(np.array_equal(Xm[:min(len(Xm), len(Xm3))], Xm3[:min(len(Xm), len(Xm3))])),
        "guess_from_marks_errors": int(np.sum(CR.fm_receive_from_marks(Xm, len(bits), x0) != bits)),
    }
    save("carrier", out)


# --------------------------------------------------------------- map models

def map_model_report(name, step, tangent, takes_input=False, coins=None, record_fn=None):
    n, tr, X0 = CFG["lyap_steps"], CFG["lyap_transient"], ens()
    t0 = time.time()
    if tangent is not None:
        lam, _ = NV.lyap_tangent(tangent, X0, n, transient=tr, seed=SEED,
                                 args_fn=(lambda i: (coins[i % len(coins)],)) if coins is not None else None)
    else:
        lam = None
    twins = []
    for i in range(CFG["twin_states"]):
        if coins is not None:
            twins.append(NV.lyap_twin(step, X0[i], n, transient=tr, seed=SEED + i,
                                      args_fn=lambda j: (coins[j % len(coins)],)))
        else:
            twins.append(NV.lyap_twin(step, X0[i], n, transient=tr, seed=SEED + i))
    twins = np.array(twins)
    # record of state 0
    x = X0[0].copy()
    Xr = np.empty((CFG["record_len"], 3))
    for i in range(CFG["record_len"]):
        x = step(x, coins[i % len(coins)]) if coins is not None else step(x)
        Xr[i] = x
    sym = M.octant(Xr)
    stats = record_stats(sym)
    period = NV.exact_period(Xr[:CFG["period_samples"]])
    # shared-input twins, no renormalization (only meaningful with input)
    twin_dec = None
    if coins is not None:
        a, b = X0[0].copy(), X0[0] + 1e-10 * NV._tangent_basis(X0[0], NV._stream(3))
        A, B = [], []
        for i in range(10000):
            a, b = step(a, coins[i]), step(b, coins[i])
            A.append(a)
            B.append(b)
        dv = NV.twin_divergence((A, B))
        twin_dec = float(dv[-1] - (-10.0))
    lam_use = lam if lam is not None else twins
    chaotic = lam_use > TH["chaotic"]
    agree = []
    for i in range(CFG["twin_states"]):
        if lam is not None:
            agree.append(bool(abs(twins[i] - lam[i]) <= max(TH["twin_agree_rel"] * abs(lam[i]), TH["twin_agree_abs"])))
    # energy over the Lyapunov run length, whole ensemble
    Xe = X0.copy()
    for i in range(n):
        Xe = step(Xe, coins[i % len(coins)]) if coins is not None else step(Xe)
    rep = {
        "lyap_tangent": None if lam is None else lam.tolist(),
        "lyap_twin": twins.tolist(),
        "twin_agrees": agree,
        "chaotic_fraction": float(np.mean(chaotic)),
        "mean_lyap_chaotic": float(np.mean(lam_use[chaotic])) if np.any(chaotic) else 0.0,
        "max_abs_lyap": float(np.max(np.abs(lam_use))),
        "period": period, "closest_return": NV.closest_return(Xr[:CFG["period_samples"]]),
        "twin_decades_shared_input": twin_dec,
        "max_energy_change": float(np.abs(energy(Xe) - 1.0).max()),
        "max_sum_change": float(np.abs(total(Xe) - total(X0)).max()),
        "seconds": time.time() - t0, **stats,
    }
    rep["class"] = decide(rep["chaotic_fraction"], period, takes_input, rep["lz_rate"],
                          twin_dec if twin_dec is not None else 99.0, rep["max_abs_lyap"], rep["lzma_slope"])
    print(f"  {name}: {rep['class']}  chaotic {rep['chaotic_fraction']:.2f}  lz {rep['lz_rate']:.3f}  "
          f"lzma {rep['lzma_slope']:.3f}  period {period}  ({rep['seconds']:.0f}s)", flush=True)
    return rep


def sec_maps():
    th, kap = CFG["theta"], CFG["kappa"]
    out = {}
    rigid = lambda x, v: (carrier(x, th), carrier(v, th))
    out["O0_v01"] = map_model_report("O0_v01", lambda x: carrier(x, th), rigid)
    for nm, t1 in (("O1_rational", 2 * math.pi / 5), ("O1_golden", 2 * math.pi * GOLD)):
        out[nm] = map_model_report(nm, lambda x, t1=t1: carrier(x, t1),
                                   lambda x, v, t1=t1: (carrier(x, t1), carrier(v, t1)))
    for nm, ax, lv in (("O3k_ab", E_AB, None), ("O3k_h", E_H, None),
                       ("O3k_aligned", N_HAT, None), ("O3q_ab", E_AB, CFG["quant_levels"])):
        k = M.Kicked(th, kap, axis=ax, levels=lv)
        out[nm] = map_model_report(nm, k.step, k.tangent)
    # O6r: outside coins
    rk = M.RandomKicks(th, CFG["rigid_kick"])
    coins = rk.coins(max(CFG["record_len"], CFG["lyap_steps"] + CFG["lyap_transient"] + 10), SEED)
    out["O6r_random"] = map_model_report("O6r_random", rk.step, rk.tangent, takes_input=True, coins=coins)
    # O4v: stateful verifier (no step map: evaluated from runs)
    t0 = time.time()
    vf = M.Verifier(th, CFG["rigid_kick"], CFG["verifier_L"])
    X0 = ens()
    Xr, hist, kicks = vf.run(X0[0], CFG["record_len"])
    sym = hist.symbols()
    divs = []
    for i in range(CFG["twin_states"]):
        a = vf.run(X0[i], 10000)[0]
        b = vf.run(X0[i] + 1e-10 * NV._tangent_basis(X0[i], NV._stream(100 + i)), 10000)[0]
        dv = NV.twin_divergence((a, b))
        divs.append(float(dv[-1] - dv[0]))
    stats = record_stats(sym)
    period = NV.exact_period(Xr[1:CFG["period_samples"] + 1])
    rep = {"twin_decades": divs, "kick_fraction": float(kicks.mean()), "history_verifies": hist.verify(),
           "history_len": len(hist), "period": period, "max_energy_change": float(abs(energy(Xr) - 1).max()),
           "lyap_tangent": "0 by construction (every action is a rotation)",
           "seconds": time.time() - t0, **stats}
    # twin decades over 1e4 steps divided by steps gives a rate in decades/step
    max_rate = max(abs(d) for d in divs) * math.log(10) / 10000
    rep["max_abs_lyap"] = max_rate
    rep["chaotic_fraction"] = float(np.mean(np.array(divs) * math.log(10) / 10000 > TH["chaotic"]))
    rep["class"] = decide(rep["chaotic_fraction"], period, False, rep["lz_rate"], 99.0, max_rate, rep["lzma_slope"])
    print(f"  O4v_verifier: {rep['class']}  lz {rep['lz_rate']:.3f}  kicks {rep['kick_fraction']:.2f}  period {period}", flush=True)
    out["O4v_verifier"] = rep
    # O1 accumulation: what a compressor sees in the history itself
    x0 = X0[0]
    acc = {}
    for nm, t1 in (("rational", 2 * math.pi / 5), ("golden", 2 * math.pi * GOLD)):
        _, h = M.passive_record(x0, t1, CFG["record_len"])
        stamps = "\n".join(str(int(t)) for t in h.times()).encode()
        deltas = np.diff(np.concatenate([[0.0], h.times()])).astype(np.uint8)
        acc[nm] = {"records": len(h), "verifies": h.verify(),
                   "lzma_slope_symbols": NV.compression_slope(h.symbols()),
                   "lzma_slope_timestamp_text_bits_per_record": _text_slope(stamps, len(h)),
                   "lzma_slope_time_deltas": NV.compression_slope(deltas),
                   "growth_bits": [[n, NV.compressed_bits(h.symbols()[:n])] for n in (1024, 4096, 16384, 32768)],
                   "growth_bits_timestamps": [[n, 8 * len(__import__("lzma").compress(b"\n".join(stamps.split(b"\n")[:n]), preset=9))]
                                              for n in (1024, 4096, 16384, 32768)]}
    out["O1_accumulation"] = acc
    save("maps", out)


def _text_slope(text: bytes, n: int) -> float:
    import lzma
    lines = text.split(b"\n")
    full = 8 * len(lzma.compress(text, preset=9 | lzma.PRESET_EXTREME))
    half = 8 * len(lzma.compress(b"\n".join(lines[: n // 2]), preset=9 | lzma.PRESET_EXTREME))
    return (full - half) / (n - n // 2)


# --------------------------------------------------------------- flows

def flow_report(name, model, X0, takes_sum_invariant):
    F = CFG["flow"]
    h, nst = F["h"], int(F["tau"] / F["h"])
    t0 = time.time()
    twin = NV.lyap_twin_ensemble(lambda X: model.step(X, h), X0, nst, transient=500) / h
    var = NV.lyap_variational(model.rhs_batch, model.jvp_batch, X0[:F["variational_states"]], F["tau"])
    # record: quarter carrier period samples
    dts = CFG["theta"] / (SQRT3 * F["omega"])
    sub = F["record_substeps"]
    x = X0[0].copy()
    Xr = np.empty((F["record_len"], 3))
    for i in range(F["record_len"]):
        for _ in range(sub):
            x = model.step(x, dts / sub)
        Xr[i] = x
    stats = record_stats(M.octant(Xr))
    Xe = X0.copy()
    for _ in range(nst):
        Xe = model.step(Xe, h)
    chaotic_var = var > TH["chaotic"]
    agree = [bool(abs(twin[i] - var[i]) <= max(TH["twin_agree_rel"] * abs(var[i]), TH["twin_agree_abs"]))
             for i in range(len(var))]
    rep = {"lyap_twin_per_tau": twin.tolist(), "lyap_variational_per_tau": var.tolist(), "twin_agrees": agree,
           "chaotic_fraction_twin": float(np.mean(twin > TH["chaotic"])),
           "chaotic_fraction": float(np.mean(chaotic_var)),
           "max_abs_lyap": float(max(np.abs(twin).max(), np.abs(var).max())),
           "period_samples": NV.exact_period(Xr[:CFG["period_samples"]]),
           "max_energy_change": float(np.abs(energy(Xe) - energy(X0)).max()),
           "max_sum_change": float(np.abs(total(Xe) - total(X0)).max()),
           "seconds": time.time() - t0, **stats}
    rep["class"] = decide(max(rep["chaotic_fraction"], rep["chaotic_fraction_twin"]), rep["period_samples"], False,
                          rep["lz_rate"], 99.0, rep["max_abs_lyap"], rep["lzma_slope"])
    print(f"  {name}: {rep['class']}  max|lam| {rep['max_abs_lyap']:.4f}  lz {rep['lz_rate']:.3f}  ({rep['seconds']:.0f}s)", flush=True)
    return rep


def still_points(model, n_starts=400, seed=SEED):
    """Zeros of the tangent field on the unit sphere (states that do not move),
    with their type from the tangent-plane Jacobian: centre (index +1) or
    saddle (index -1). Poincare-Hopf: centres - saddles = 2 on the sphere."""
    rng = np.random.default_rng(seed)

    def sph(p):
        th, ph = p
        return np.array([np.sin(th) * np.cos(ph), np.sin(th) * np.sin(ph), np.cos(th)])

    found = []
    for _ in range(n_starts):
        p0 = [np.arccos(rng.uniform(-1, 1)), rng.uniform(0, 2 * np.pi)]
        r = least_squares(lambda p: model.rhs(sph(p)), p0, xtol=1e-15, ftol=1e-15, gtol=1e-15)
        x = sph(r.x)
        if np.linalg.norm(model.rhs(x)) < 1e-10 and not any(np.linalg.norm(x - y) < 1e-6 for y, _ in found):
            # tangent-plane Jacobian
            t1 = np.cross(x, [0.3, 0.5, 0.8])
            t1 /= np.linalg.norm(t1)
            t2 = np.cross(x, t1)
            J = model.jac(x)
            Jt = np.array([[t1 @ J @ t1, t1 @ J @ t2], [t2 @ J @ t1, t2 @ J @ t2]])
            det = float(np.linalg.det(Jt))
            found.append((x, "centre" if det > 0 else "saddle"))
    return [{"x": x.tolist(), "type": t} for x, t in found]


def sec_flows():
    F = CFG["flow"]
    X0 = ens(seed=SEED + 1)
    out = {}
    out["O2s_rate"] = flow_report("O2s_rate", M.RateModulated(F["omega"], F["beta"]), X0, True)
    tc = M.TiltCoupled(F["omega"], F["kappa"])
    out["O2c_tilt"] = flow_report("O2c_tilt", tc, X0, False)
    sp = still_points(tc)
    out["O2c_tilt"]["still_points"] = sp
    out["O2c_tilt"]["poincare_hopf_index_sum"] = sum(1 if s["type"] == "centre" else -1 for s in sp)
    # O2s: period by quadrature and return
    m2 = M.RateModulated(F["omega"], F["beta"])
    rets = []
    for x0 in X0[:8]:
        P = m2.period(x0)
        x = x0.copy()
        nstep = 20000
        for _ in range(nstep):
            x = m2.step(x, P / nstep)
        rets.append({"period": P, "return_error": float(np.linalg.norm(x - x0)),
                     "sum_change": float(abs(total(x) - total(x0))), "energy_change": float(abs(energy(x) - energy(x0)))})
    out["O2s_returns"] = rets
    save("flows", out)


# --------------------------------------------------------------- memory

def sec_memory():
    C = CFG["memory"]
    F = CFG["flow"]
    pairs = [(k, m) for k in C["kappa"] for m in C["mu"]]
    nt = C["twin_states"]
    X0 = random_states(nt, SEED + 2)
    Z = []
    kap, mu = [], []
    for k, m in pairs:
        for x in X0:
            Z.append(np.concatenate([x, np.zeros(3)]))
            kap.append([k])
            mu.append([m])
    Z, kap, mu = np.array(Z), np.array(kap), np.array(mu)
    mem = M.Memory(F["omega"], kap, mu)
    h, nst = F["h"], int(F["tau"] / F["h"])
    t0 = time.time()
    twin = NV.lyap_twin_ensemble(lambda Z: mem.step(Z, h), Z, nst, transient=2000) / h
    # variational on the first 4 states of each pair, batched
    sel = np.array([i * nt + j for i in range(len(pairs)) for j in range(F["variational_states"])])
    memv = M.Memory(F["omega"], kap[sel], mu[sel])
    var = NV.lyap_variational(memv.rhs_batch, memv.jvp_batch, Z[sel], F["tau"], transient=20.0)
    Ze = Z.copy()
    for _ in range(nst):
        Ze = mem.step(Ze, h)
    out = {"seconds": time.time() - t0, "pairs": []}
    for i, (k, m) in enumerate(pairs):
        tw = twin[i * nt:(i + 1) * nt]
        vr = var[i * F["variational_states"]:(i + 1) * F["variational_states"]]
        agree = [bool(abs(tw[j] - vr[j]) <= max(TH["twin_agree_rel"] * abs(vr[j]), TH["twin_agree_abs"]))
                 for j in range(len(vr))]
        rec = {"kappa": k, "mu": m, "lyap_twin_per_tau": tw.tolist(), "lyap_variational_per_tau": vr.tolist(),
               "twin_agrees": agree, "chaotic_fraction": float(np.mean(vr > TH["chaotic"])),
               "chaotic_fraction_twin": float(np.mean(tw > TH["chaotic"])),
               "max_abs_lyap": float(max(np.abs(tw).max(), np.abs(vr).max())),
               "max_energy_change": float(np.abs(energy(Ze[i * nt:(i + 1) * nt, :3]) - 1).max()),
               "final_memory_norm": float(np.linalg.norm(Ze[i * nt:(i + 1) * nt, 3:], axis=1).mean()),
               "fraction_locked_on_carrier_axis": float(np.mean(Ze[i * nt:(i + 1) * nt, :3] @ N_HAT > 0.999)),
               "final_speed_max": float(np.linalg.norm(mem.rhs_batch(Ze)[i * nt:(i + 1) * nt, :3], axis=1).max()),
               "eigs_at_axis_point": sorted(np.linalg.eigvals(M.Memory(F["omega"], k, m).jac(
                   np.concatenate([N_HAT, N_HAT]))).real.round(6).tolist())}
        rec["class_by_lyapunov"] = "GENERATED" if max(rec["chaotic_fraction"], rec["chaotic_fraction_twin"]) >= TH["chaotic_fraction"] else "not generated"
        out["pairs"].append(rec)
        print(f"  O5m k={k} mu={m}: {rec['class_by_lyapunov']}  var {np.round(vr, 4)}  twin max {tw.max():.4f}", flush=True)
    save("memory", out)


# --------------------------------------------------------------- drift

def sec_drift():
    Dc = CFG["drift"]
    om = Dc["omega"]
    dts = CFG["theta"] / (SQRT3 * om)
    sub = Dc["substeps"]
    h = dts / sub
    x0 = random_states(1, SEED + 3)[0]
    out = {"h": h}
    for meth in ("euler", "exact_step", "rk4"):
        _, X = v01.FIXED_STEP_METHODS[meth](x0, om, dts * CFG["period_samples"], h)
        S = X[::sub]
        out[meth] = {"period": NV.exact_period(S[: CFG["period_samples"]]),
                     "radius_ratio_end": float(np.linalg.norm(S[-1]) / np.linalg.norm(S[0])),
                     "closest_return": NV.closest_return(S)}
    # twin separation, Euler, with and without size normalization (per unit tau)
    step = lambda x: x + h * v01.rhs(x, om)
    n = 20000
    a = x0.copy()
    b = x0 + 1e-9 * NV._tangent_basis(x0, NV._stream(0))
    S_abs = S_rel = 0.0
    for _ in range(n):
        a2, b2 = step(a), step(b)
        d_abs = np.linalg.norm(b2 - a2) / np.linalg.norm(b - a)
        d_rel = (np.linalg.norm(b2 - a2) / np.linalg.norm(a2)) / (np.linalg.norm(b - a) / np.linalg.norm(a))
        S_abs += math.log(d_abs)
        S_rel += math.log(d_rel)
        a, b = a2, a2 + (b2 - a2) * (1e-9 / np.linalg.norm(b2 - a2))
    out["euler_twin_abs_per_tau"] = S_abs / (n * h)
    out["euler_twin_rel_per_tau"] = S_rel / (n * h)
    out["predicted_abs_per_tau"] = 0.5 * math.log(1 + 3 * om ** 2 * h ** 2) / h
    save("drift", out)


# --------------------------------------------------------------- clocks

def sec_clocks():
    C = CFG["clocks"]
    N, W = C["ticks"], C["window"]
    X0 = random_states(CFG["ensemble"], SEED + 4)
    k = M.Kicked(C["theta0"], C["kappa"], axis=E_AB)
    out = {"laws": []}
    ref_records = None
    for law, p in C["laws"]:
        T = D.durations(law, N, **p)
        rec = {"law": law, "params": p, "total_duration": D.total_duration(law, **p),
               "T_last": float(T[-1]), "elapsed": float(T.sum())}
        for scaling in ("fixed", "rate"):
            run = D.stretch_under_clock(k, X0, T, C["theta0"], C["kappa"], "free", scaling, seed=SEED)
            end = (run[-1] - run[-1 - W]) / W
            rec[scaling] = {"end_rate_mean": float(np.mean(end)), "end_rate_max": float(np.max(end)),
                            "generated_bits_mean": float(np.mean(run[-1]) / math.log(2)),
                            "cumulative_bits_mean": (np.mean(run, axis=1)[::20] / math.log(2)).tolist()}
        slaved = D.run_records(k, X0[0], T, C["theta0"], C["kappa"], "slaved", "fixed")
        if ref_records is None:
            ref_records = slaved
        rec["slaved_records_identical_to_constant"] = bool(np.array_equal(slaved, ref_records))
        slaved_rate = D.run_records(k, X0[0], T, C["theta0"], C["kappa"], "slaved", "rate")
        rec["slaved_rate_records_identical_to_constant"] = bool(np.array_equal(slaved_rate, ref_records))
        out["laws"].append(rec)
        print(f"  {law} {p}: fixed end {rec['fixed']['end_rate_mean']:.4f}  rate end {rec['rate']['end_rate_mean']:.4f}  "
              f"bits {rec['fixed']['generated_bits_mean']:.0f}  slaved same {rec['slaved_records_identical_to_constant']}", flush=True)
    out["frozen_curve_kappa6"] = D.frozen_curve(k, X0, C["frozen_thetas"], C["kappa"])
    out["frozen_curve_floor_rate"] = D.frozen_curve(k, X0, [0.25 * C["theta0"]], 0.25 * C["kappa"])
    save("clocks", out)


# --------------------------------------------------------------- exact

def sec_exact():
    save("exact", exact_checks.run_all())


# --------------------------------------------------------------- manifest

def manifest():
    files = sorted(p for p in RES.rglob("*") if p.is_file() and p.name != "manifest.json")
    try:
        commit = subprocess.check_output(["git", "-C", str(ROOT), "rev-parse", "HEAD"], text=True).strip()
    except Exception:
        commit = None
    m = {"generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
         "base_commit_v01": commit, "python": platform.python_version(),
         "numpy": np.__version__, "scipy": scipy.__version__,
         "preregistration_sha256": hashlib.sha256((ROOT / "docs" / "preregistration.md").read_bytes()).hexdigest(),
         "config": CFG,
         "files": {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in files}}
    (RES / "manifest.json").write_text(json.dumps(m, indent=1, default=_enc))


SECTIONS = {"refs": sec_refs, "control": sec_control, "carrier": sec_carrier, "maps": sec_maps,
            "flows": sec_flows, "memory": sec_memory, "drift": sec_drift, "clocks": sec_clocks,
            "exact": sec_exact}

if __name__ == "__main__":
    args = sys.argv[1:] or ["all"]
    names = list(SECTIONS) if args == ["all"] else [a for a in args if a != "manifest"]
    for nm in names:
        t0 = time.time()
        print(f"[{nm}]", flush=True)
        SECTIONS[nm]()
        print(f"[{nm}] done in {time.time() - t0:.0f}s", flush=True)
    manifest()
