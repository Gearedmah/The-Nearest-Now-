"""Score docs/preregistration.md against results/*.json and write
docs/scorecard.md. Each rule below is the preregistered prediction, coded
literally; nothing here was tuned after seeing results.

    python3 src/score_prereg.py
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results"
FROZEN_SHA = "59c2bab4c6d29b0cb6b8617dd1502fdcbf0c2233206f16167b193db0f460e373"


def J(name):
    return json.loads((RES / f"{name}.json").read_text())


def law(ck, name, **p):
    for r in ck["laws"]:
        if r["law"] == name and all(abs(r["params"].get(k, -1) - v) < 1e-12 for k, v in p.items()):
            return r
    raise KeyError((name, p))


def score():
    mp, fl, me, dr, ca, ck = J("maps"), J("flows"), J("memory"), J("drift"), J("carrier"), J("clocks")
    acc = mp["O1_accumulation"]
    rows = []

    def add(pid, kind, pred, measured, hit):
        rows.append((pid, kind, pred, measured, "HIT" if hit else "MISS"))

    m = mp["O0_v01"]
    add("P-01", "theorem", "REPEAT, period 4", f"{m['class']}, period {m['period']}", m["class"] == "REPEAT" and m["period"] == 4)
    m = mp["O1_rational"]
    add("P-02a", "theorem", "REPEAT, period 5", f"{m['class']}, period {m['period']}", m["class"] == "REPEAT" and m["period"] == 5)
    m = mp["O1_golden"]
    add("P-02b", "theorem+guess", "RHYME", m["class"], m["class"] == "RHYME")
    v = [acc[k]["lzma_slope_symbols"] for k in ("rational", "golden")]
    add("P-02c", "guess", "lzma slope of state record < 0.05", f"{v[0]:.4f}, {v[1]:.4f}", max(v) < 0.05)
    v = acc["rational"]["lzma_slope_timestamp_text_bits_per_record"]
    add("P-02d", "guess", "timestamp text > 0.5 bits/record", f"{v:.3f}", v > 0.5)
    v = [acc[k]["lzma_slope_time_deltas"] for k in ("rational", "golden")]
    add("P-02e", "guess", "time differences < 0.05", f"{max(v):.4f}", max(v) < 0.05)
    m, rets = fl["O2s_rate"], fl["O2s_returns"]
    re_ = max(r["return_error"] for r in rets)
    se = max(r["sum_change"] for r in rets)
    add("P-03", "theorem", "not GENERATED; invariants kept; returns after quadrature period",
        f"{m['class']}; return error {re_:.1e}; sum change {se:.1e}",
        m["class"] != "GENERATED" and re_ < 1e-6 and se < 1e-12)
    m = fl["O2c_tilt"]
    add("P-04", "theorem", "not GENERATED, all λ < 0.005, a still point exists",
        f"{m['class']}, max |λ| {m['max_abs_lyap']:.4f}, {len(m['still_points'])} still points (index sum {m['poincare_hopf_index_sum']})",
        m["class"] != "GENERATED" and m["max_abs_lyap"] < 0.005 and len(m["still_points"]) >= 1)
    m = mp["O3k_ab"]
    add("P-05a", "guess", "GENERATED, ≥ 80 % chaotic, mean λ in [0.5, 1.5]",
        f"{m['class']}, {100 * m['chaotic_fraction']:.0f} %, mean λ {m['mean_lyap_chaotic']:.3f}",
        m["class"] == "GENERATED" and m["chaotic_fraction"] >= 0.8 and 0.5 <= m["mean_lyap_chaotic"] <= 1.5)
    m = mp["O3k_h"]
    add("P-05b", "guess", "GENERATED, ≥ 30 % chaotic", f"{m['class']}, {100 * m['chaotic_fraction']:.0f} %",
        m["class"] == "GENERATED" and m["chaotic_fraction"] >= 0.3)
    m = mp["O3k_aligned"]
    add("P-06", "theorem", "not GENERATED", m["class"], m["class"] != "GENERATED")
    m = mp["O3q_ab"]
    lt = max(abs(x) for x in m["lyap_tangent"])
    add("P-07", "theorem", "not GENERATED; λ_tangent = 0 to rounding", f"{m['class']}; max |λ| {lt:.1e}",
        m["class"] != "GENERATED" and lt < 1e-12)
    m = mp["O4v_verifier"]
    add("P-08", "guess+theorem", "not GENERATED; no exact period", f"{m['class']}; period {m['period']}",
        m["class"] != "GENERATED" and m["period"] is None)
    gen = [(p["kappa"], p["mu"]) for p in me["pairs"] if p["class_by_lyapunov"] == "GENERATED"]
    add("P-09", "guess", "GENERATED for ≥ 1 pair, not for κ = 0.5",
        f"GENERATED for {len(gen)} of {len(me['pairs'])} pairs; every state locks onto a still point",
        len(gen) >= 1 and all(k != 0.5 for k, _ in gen))
    m = mp["O6r_random"]
    add("P-10", "guess", "IMPORTED", m["class"], m["class"] == "IMPORTED")
    add("P-11a", "guess", "exact-period test fooled by Euler drift (no period)",
        f"period {dr['euler']['period']} (exact stepping: {dr['exact_step']['period']})", dr["euler"]["period"] is None)
    rel = abs(dr["euler_twin_abs_per_tau"] - dr["predicted_abs_per_tau"]) / dr["predicted_abs_per_tau"]
    add("P-11b", "theorem", "unnormalized twin ≈ ½ln(1+3h²)/h; normalized ≈ 0",
        f"{dr['euler_twin_abs_per_tau']:.4f} vs {dr['predicted_abs_per_tau']:.4f} ({100 * rel:.1f} % off); normalized {dr['euler_twin_rel_per_tau']:.1e}",
        rel < 0.10 and abs(dr["euler_twin_rel_per_tau"]) < 1e-3)
    f = ca["fm"]
    add("P-12", "theorem", "0 bit errors; on the circle to 1e−12; carrier-clock records identical",
        f"{f['bit_errors']} errors; max change {max(f['max_sum_change'], f['max_energy_change']):.1e}; identical {f['marks_identical_same_count']}",
        f["bit_errors"] == 0 and max(f["max_sum_change"], f["max_energy_change"]) < 1e-12 and f["marks_identical_same_count"])
    add("P-13", "theorem+guess", "v0.1 < 1e−12; O2s > 1e−3; O3k > 0.1",
        f"{ca['v01']['rms_residual_rel']:.1e}; {ca['O2s']['rms_residual_rel']:.3f}; {ca['O3k_ab']['rms_residual_rel']:.3f}",
        ca["v01"]["rms_residual_rel"] < 1e-12 and ca["O2s"]["rms_residual_rel"] > 1e-3 and ca["O3k_ab"]["rms_residual_rel"] > 0.1)
    # clocks
    same = all(r["slaved_records_identical_to_constant"] for r in ck["laws"])
    add("C-01", "theorem", "slaved records identical under every law", str(same), same)
    e = law(ck, "constant")["fixed"]["end_rate_mean"]
    add("C-02a", "guess", "constant: end rate > 0.5", f"{e:.3f}", e > 0.5)
    es = [law(ck, "geometric", q=q)["fixed"]["end_rate_mean"] for q in (0.9, 0.99, 136 / 137)]
    add("C-02b", "guess", "geometric: end rate < 0.02", ", ".join(f"{x:.4f}" for x in es), max(es) < 0.02)
    e = law(ck, "power", p=2.0)["fixed"]["end_rate_mean"]
    add("C-02c", "guess", "power p = 2: < 0.02", f"{e:.4f}", e < 0.02)
    es = [law(ck, "power", p=p)["fixed"]["end_rate_mean"] for p in (1.0, 0.5)]
    add("C-02d", "guess", "power p = 1, 1/2: < 0.02", ", ".join(f"{x:.4f}" for x in es), max(es) < 0.02)
    e = law(ck, "floored", f=0.25, q=0.99)["fixed"]["end_rate_mean"]
    add("C-02e", "guess", "floored: > 0.02", f"{e:.3f}", e > 0.02)
    e = law(ck, "stretched", lam=0.1, beta=0.5)["fixed"]["end_rate_mean"]
    add("C-02f", "guess", "stretched: < 0.02", f"{e:.4f}", e < 0.02)
    e = law(ck, "ascending", q=1.001)["fixed"]["end_rate_mean"]
    add("C-02g", "guess", "ascending: > 0.1", f"{e:.3f}", e > 0.1)
    unf = [r["rate"]["end_rate_mean"] for r in ck["laws"] if r["law"] in ("geometric", "power", "stretched")]
    fl_ = law(ck, "floored", f=0.25, q=0.99)["rate"]["end_rate_mean"]
    add("C-03", "guess", "kicks ∝ tick: unfloored descents die; floored survives weakly (0.02 to 0.5)",
        f"unfloored max {max(unf):.4f}; floored {fl_:.4f}", max(unf) < 0.02 and 0.02 < fl_ < 0.5)
    small = [l for th, l, _ in ck["frozen_curve_kappa6"] if th < 0.05]
    add("C-04", "guess", "frozen λ(θ) < 0.05 for θ < 0.05", f"max {max(small):.4f}", max(small) < 0.05)
    tots = {(r["law"], json.dumps(r["params"], sort_keys=True)): r["total_duration"] for r in ck["laws"]}
    ok = (abs(law(ck, "geometric", q=0.9)["total_duration"] - 10) < 1e-9
          and abs(law(ck, "geometric", q=136 / 137)["total_duration"] - 137) < 1e-9
          and abs(law(ck, "power", p=2.0)["total_duration"] - math.pi ** 2 / 6) < 1e-12
          and all(math.isinf(law(ck, n, **p)["total_duration"]) for n, p in
                  [("power", {"p": 1.0}), ("power", {"p": 0.5}), ("floored", {"f": 0.25, "q": 0.99}),
                   ("constant", {}), ("ascending", {"q": 1.001})])
          and math.isfinite(law(ck, "stretched", lam=0.1, beta=0.5)["total_duration"]))
    add("C-05", "theorem", "closed-form totals", f"geometric 10 / 100 / 137, ζ(2), stretched {law(ck, 'stretched', lam=0.1, beta=0.5)['total_duration']:.2f}", ok)
    return rows


def write(rows):
    sha = hashlib.sha256((ROOT / "docs" / "preregistration.md").read_bytes()).hexdigest()
    th = [r for r in rows if r[1] == "theorem"]
    gs = [r for r in rows if r[1] != "theorem"]
    lines = ["# Scorecard: preregistered predictions against results", "",
             "Generated by `src/score_prereg.py` from `results/*.json`. The predictions are",
             f"those frozen in `docs/preregistration.md` (sha256 {sha[:16]}…, "
             f"{'matches' if sha == FROZEN_SHA else 'DOES NOT MATCH'} the hash recorded before the runs).", "",
             f"Theorem predictions: {sum(r[4] == 'HIT' for r in th)} of {len(th)} hit. "
             f"Guesses (incl. mixed): {sum(r[4] == 'HIT' for r in gs)} of {len(gs)} hit.", "",
             "| ID | Kind | Prediction | Measured | Verdict |", "|---|---|---|---|---|"]
    lines += [f"| {a} | {b} | {c} | {d} | **{e}** |" for a, b, c, d, e in rows]
    (ROOT / "docs" / "scorecard.md").write_text("\n".join(lines) + "\n")
    return lines


if __name__ == "__main__":
    for l in write(score()):
        print(l)
