"""UTE v0.2B clock test (Dot's proposal, ZERO NODE ADDENDUM 8 Dec 2026).

Runs v0.2's kicked observer (O3k) under descending clocks in three arms and
reads each run with two observers. v0.2's code is imported read-only from
../triadic_hinge_v02/src; nothing there is copied or changed.

    python3 src/clock_test.py run        # every arm, writes results/
    python3 src/clock_test.py score      # scores docs/preregistration.md

Arms (only the carrier's turn per kick changes; kicks are kappa every time):
  C0  constant clock (control)
  C1  fixed frequency:        turn theta0 * T_n
  C2  partial synchronization: turn theta0 * sqrt(T_n)
  C3  full synchronization:    turn theta0 (omega_n T_n constant)

No units, no G, no Planck time: every number is a ratio to T_0 = 1.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
V02 = ROOT.parent / "triadic_hinge_v02"
if str(V02 / "src") not in sys.path:
    sys.path.insert(0, str(V02 / "src"))

import descent as D  # noqa: E402  (v0.2, read-only)
import models as M  # noqa: E402
import novelty as NV  # noqa: E402
from rotations import E_AB, E_H, energy  # noqa: E402

CFG = json.loads((ROOT / "docs" / "config.json").read_text())
RES = ROOT / "results"
AXES = {"ab": E_AB, "h": E_H}
ARMS = ("C1", "C2", "C3")


# ------------------------------------------------------------ the clock arms

def turns(arm: str, T, theta0: float) -> np.ndarray:
    """Carrier turn per kick for an arm. Written as v0.2's descent.tick_angles
    writes the free carrier (theta0 * T), so C1 matches v0.2 bit for bit."""
    T = np.asarray(T, dtype=float)
    if arm == "C1":
        return theta0 * T
    if arm == "C2":
        return theta0 * np.sqrt(T)
    if arm == "C3":
        return np.full_like(T, theta0)
    raise KeyError(arm)


def step_fn(model: M.Kicked):
    """The step the runs use: v0.2's exact-rotation step. Kept as a hook so the
    planted-bug check can swap in a step that is not a rotation."""
    return model.step


def tangent_run(model, X0, th, kappa, seed):
    """Running log stretch (nats), shape (N, starts), by v0.2's exact tangent
    map with tangent vectors from novelty._stream(seed)."""
    kap = np.full_like(th, kappa)
    _, run = NV.lyap_tangent(lambda x, v, t, k: model.tangent(x, v, t, k), X0, len(th),
                             transient=0, seed=seed, args_fn=lambda i: (th[i], kap[i]))
    return run


def twin_run(model, X0, th, kappa, seed, d0):
    """Running log stretch (nats) by twins: two states d0 apart, renormalized
    each kick, kept on the sphere. Uses only the step map (not the tangent)."""
    step = step_fn(model)
    rng = NV._stream(seed)
    X = np.array(X0, dtype=float)
    W = NV._tangent_basis(X, rng)
    Y = X + d0 * W
    Y *= (np.linalg.norm(X, axis=1) / np.linalg.norm(Y, axis=1))[:, None]
    S = np.zeros(len(X))
    run = np.empty((len(th), len(X)))
    for i in range(len(th)):
        X, Y = step(X, th[i], kappa), step(Y, th[i], kappa)
        Dv = Y - X
        d = np.linalg.norm(Dv, axis=1)
        S = S + np.log(d / d0)
        Y = X + Dv * (d0 / d)[:, None]
        Y *= (np.linalg.norm(X, axis=1) / np.linalg.norm(Y, axis=1))[:, None]
        run[i] = S
    return run


def state_run(model, X0, th, kappa):
    """Every state (N, starts, 3), the octant readings (N, starts), and the
    largest change of a^2 + h^2 + b^2 from its start."""
    step = step_fn(model)
    X = np.array(X0, dtype=float)
    E0 = energy(X)
    states = np.empty((len(th),) + X.shape)
    for i in range(len(th)):
        X = step(X, th[i], kappa)
        states[i] = X
    drift = float(np.abs(energy(states) - E0[None, :]).max())
    return states, M.octant(states), drift


# ---------------------------------------------------------------- observers

def auc(a, b) -> float:
    """P(a > b) + P(a = b)/2 over all pairs: 0.5 means the two sets can't be
    told apart by this statistic; 1 or 0 means they separate completely."""
    a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    gt = (a[:, None] > b[None, :]).mean()
    eq = (a[:, None] == b[None, :]).mean()
    return float(gt + 0.5 * eq)


def internal_stat(readings, L) -> np.ndarray:
    """What the internal observer has: the ordered readings only. Its
    statistic is the LZ76 rate of the last L readings, one value per start."""
    return np.array([NV.lz_rate(readings[-L:, j]) for j in range(readings.shape[1])])


def reference_stat(readings, ticks, L) -> np.ndarray:
    """What the reference observer has: the readings plus each one's time on an
    outside clock that does not descend. Its statistic is readings per unit
    reference time over the last L readings (one value per start). The window's
    length is the sum of its own ticks, not a difference of elapsed times, which
    underflows to zero under finite-horizon laws (ledger L-B-001)."""
    span = float(np.sum(ticks[-L:]))
    return np.full(readings.shape[1], L / span)


def tells_apart(a: float) -> bool:
    t = CFG["thresholds"]["tells_apart_auc"]
    return bool(a >= t or a <= 1.0 - t)


# ---------------------------------------------------------------- one run

def run_one(law, p, arm, axis, X0, c0=None):
    N, Ws, Lr = CFG["ticks"], CFG["window_stretch"], CFG["window_record"]
    th0, kap = CFG["theta0"], CFG["kappa"]
    T = D.durations(law, N, **p)
    times = np.cumsum(T)
    th = turns(arm, T, th0)
    model = M.Kicked(th0, kap, axis=AXES[axis])
    tan = tangent_run(model, X0, th, kap, CFG["seed_tangent"])
    tw = twin_run(model, X0, th, kap, CFG["seed_tangent"] + 1, CFG["twin_d0"])
    states, readings, drift = state_run(model, X0, th, kap)
    # Window durations as the sum of the window's own ticks. The difference of
    # elapsed times underflows for finite-horizon laws (ledger L-B-001), so it
    # is kept only as a record of what a double-precision outside clock resolves.
    wt_s = float(np.sum(T[-Ws:]))
    wt_r = float(np.sum(T[-Lr:]))
    wt_r_resolved = float(times[-1] - times[-1 - Lr])
    end_tan = (tan[-1] - tan[-1 - Ws]) / Ws
    end_twin = (tw[-1] - tw[-1 - Ws]) / Ws
    lz = internal_stat(readings, Lr)
    ref = reference_stat(readings, T, Lr)
    th_cfg = CFG["thresholds"]
    agree = np.abs(end_twin - end_tan) <= np.maximum(th_cfg["twin_agree_rel"] * np.abs(end_tan),
                                                    th_cfg["twin_agree_abs"])
    out = {
        "law": law, "params": p, "arm": arm, "axis": axis,
        "total_duration": D.total_duration(law, **p), "elapsed": float(times[-1]),
        "T_last": float(T[-1]), "turn_last": float(th[-1]),
        "window_time_stretch": wt_s, "window_time_record": wt_r,
        "window_time_record_as_resolved_by_elapsed_clock": wt_r_resolved,
        "per_kick": {
            "end_lyap_tangent_mean": float(np.mean(end_tan)),
            "end_lyap_twin_mean": float(np.mean(end_twin)),
            "end_bits_tangent_mean": float(np.mean(end_tan) / math.log(2)),
            "generated_bits_mean": float(np.mean(tan[-1]) / math.log(2)),
            "lz_end_mean": float(np.mean(lz)),
        },
        "per_time": {
            "end_lyap_tangent_mean": float(np.mean((tan[-1] - tan[-1 - Ws]) / wt_s)),
            "end_lyap_twin_mean": float(np.mean((tw[-1] - tw[-1 - Ws]) / wt_s)),
            "lz_end_mean": float(np.mean(lz) * Lr / wt_r),
        },
        "twin_agree_count": int(np.sum(agree)),
        "drift_max": drift,
        "cumulative_bits_mean": (np.mean(tan, axis=1)[::50] / math.log(2)).tolist(),
        "end_lyap_tangent": end_tan.tolist(),
        "lz_end": lz.tolist(),
        "ref_stat": float(ref[0]),
        "tail_share_last_quarter": float(np.mean(tan[-1] - tan[-1 - N // 4]) / np.mean(tan[-1]))
        if np.mean(tan[-1]) > 0 else None,
    }
    if c0 is not None:
        out["internal_auc_vs_C0"] = auc(lz, c0["lz"])
        out["reference_auc_vs_C0"] = auc(ref, c0["ref"])
        out["internal_tells"] = tells_apart(out["internal_auc_vs_C0"])
        out["reference_tells"] = tells_apart(out["reference_auc_vs_C0"])
        out["states_identical_to_C0"] = bool(np.array_equal(states, c0["states"]))
        out["readings_identical_to_C0"] = bool(np.array_equal(readings, c0["readings"]))
        out["changed_dynamics"] = bool(out["internal_tells"] or abs(
            out["per_kick"]["end_lyap_tangent_mean"] - c0["end_lyap"]) > th_cfg["changed_dynamics_nats"])
    return out, {"lz": lz, "ref": ref, "states": states, "readings": readings,
                 "end_lyap": float(np.mean(end_tan))}


def control_runs(X0):
    """C0 on each axis (any arm gives the same turns under a constant clock)."""
    out = {}
    for axis in AXES:
        rec, raw = run_one("constant", {}, "C3", axis, X0)
        rec["arm"] = "C0"
        out[axis] = (rec, raw)
    return out


# ------------------------------------------------------------ hashing (controls)

def tree_hash(path: Path) -> dict:
    return {str(f.relative_to(path)): hashlib.sha256(f.read_bytes()).hexdigest()
            for f in sorted(path.rglob("*")) if f.is_file() and "__pycache__" not in f.parts
            and ".pytest_cache" not in f.parts}


def v01_unchanged() -> bool:
    v01 = ROOT.parent / "triadic_hinge"
    rec = {}
    for line in (V02 / "results" / "v01_control_hashes.txt").read_text().split("\n"):
        if line.strip():
            h, p = line.split()
            rec[p] = h
    return all(hashlib.sha256((v01 / p).read_bytes()).hexdigest() == h for p, h in rec.items())


# ------------------------------------------------- planted bugs (mutation check)
# Only src/mutation_check.py sets UTE_V02B_MUTATION; each mutation must make
# at least one test fail. Never set in a real run.

MUTATION = os.environ.get("UTE_V02B_MUTATION")
if MUTATION == "M1":            # C3 given C1's turn
    _turns = turns
    def turns(arm, T, theta0):  # noqa: F811
        return _turns("C1" if arm == "C3" else arm, T, theta0)
elif MUTATION == "M2":          # tangent vectors drawn from the state stream (L-v2-005)
    NV._stream = lambda s: np.random.default_rng(s)
    CFG["seed_tangent"] = CFG["seed_states"]
elif MUTATION == "M3":          # a step that is not a rotation
    def step_fn(model):         # noqa: F811
        return lambda x, t, k: model.step(x, t, k) * (1.0 + 1e-9)
elif MUTATION == "M4":          # the reference observer denied its times
    def reference_stat(readings, ticks, L):  # noqa: F811
        return np.full(readings.shape[1], 1.0)
elif MUTATION is not None:
    raise KeyError(MUTATION)


# -------------------------------------------------------------------- main

def run_all():
    t_start = time.time()
    v02_before = tree_hash(V02)
    X0 = M_random_states()
    out = {"config_sha256": hashlib.sha256((ROOT / "docs" / "config.json").read_bytes()).hexdigest(),
           "prereg_sha256": hashlib.sha256((ROOT / "docs" / "preregistration.md").read_bytes()).hexdigest(),
           "versions": {"python": sys.version.split()[0], "numpy": np.__version__,
                        "scipy": __import__("scipy").__version__},
           "control": {}, "runs": []}
    c0 = control_runs(X0)
    for axis, (rec, _) in c0.items():
        out["control"][axis] = rec
        print(f"C0 {axis}: lyap/kick {rec['per_kick']['end_lyap_tangent_mean']:.4f}  "
              f"lz {rec['per_kick']['lz_end_mean']:.3f}  drift {rec['drift_max']:.1e}", flush=True)
    laws = ([("infinite", l, p) for l, p in CFG["laws_infinite_horizon"]]
            + [("finite", l, p) for l, p in CFG["laws_finite_horizon"]])
    for horizon, law, p in laws:
        for arm in ARMS:
            for axis in AXES:
                rec, _ = run_one(law, p, arm, axis, X0, c0[axis][1])
                rec["horizon"] = horizon
                out["runs"].append(rec)
                pk = rec["per_kick"]
                print(f"{horizon:8s} {law:9s} {str(p):28s} {arm} {axis:2s}  lyap/kick {pk['end_lyap_tangent_mean']:.4f} "
                      f"(twin {pk['end_lyap_twin_mean']:.4f}, agree {rec['twin_agree_count']})  "
                      f"lz {pk['lz_end_mean']:.3f}  int {rec['internal_auc_vs_C0']:.2f}  "
                      f"ref {rec['reference_auc_vs_C0']:.2f}  same {rec['states_identical_to_C0']}  "
                      f"drift {rec['drift_max']:.1e}", flush=True)
    v02_after = tree_hash(V02)
    out["v02_files_unchanged_during_run"] = v02_before == v02_after
    out["v02_tree_sha256"] = hashlib.sha256(json.dumps(v02_before, sort_keys=True).encode()).hexdigest()
    out["v01_files_unchanged"] = v01_unchanged()
    out["seconds"] = time.time() - t_start
    RES.mkdir(exist_ok=True)
    (RES / "clock_test.json").write_text(json.dumps(out, indent=1))
    print(f"done in {out['seconds']:.0f}s; v0.2 unchanged {out['v02_files_unchanged_during_run']}; "
          f"v0.1 unchanged {out['v01_files_unchanged']}")
    return out


def M_random_states():
    from rotations import random_states
    return random_states(CFG["ensemble"], CFG["seed_states"])


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "run"
    if cmd == "run":
        run_all()
    elif cmd == "score":
        import score
        score.main()
    else:
        raise SystemExit(__doc__)
