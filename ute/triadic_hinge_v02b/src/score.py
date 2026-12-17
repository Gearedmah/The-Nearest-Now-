"""Score the frozen predictions B-00 .. B-12 against results/clock_test.json.

Writes results/scorecard.json and prints one line per prediction. Each check
uses the numbers and thresholds frozen in docs/preregistration.md and
docs/config.json. Where the preregistration gave no number (B-12's finite
totals), the criterion used here was chosen after the run and is marked
"post_freeze" (ledger L-B-002).
"""
from __future__ import annotations

import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
V02 = ROOT.parent / "triadic_hinge_v02"
CFG = json.loads((ROOT / "docs" / "config.json").read_text())
TH = CFG["thresholds"]
FROZEN_QUARTER, FROZEN_HALF = 0.2762, 0.6527     # v0.2 frozen curve, kappa 6, a-b axis


def key(law, params):
    return (law, json.dumps(params, sort_keys=True))


def load():
    res = json.loads((ROOT / "results" / "clock_test.json").read_text())
    runs = {(r["law"], json.dumps(r["params"], sort_keys=True), r["arm"], r["axis"]): r
            for r in res["runs"]}
    c0 = {ax: res["control"][ax] for ax in res["control"]}
    return res, runs, c0


def score():
    res, runs, c0 = load()
    laws = sorted({(r[0], r[1]) for r in runs})
    finite = [l for l in laws if not math.isinf(runs[l + ("C1", "ab")]["total_duration"])]
    unfloored = [l for l in laws if l[0] != "floored"]
    axes = ("ab", "h")
    out = {}

    def put(pid, ok, detail, kind="frozen"):
        out[pid] = {"holds": bool(ok), "detail": detail, "criterion": kind}

    # B-00: C1 a-b against v0.2 clocks.json (fixed kick, free carrier)
    v = json.loads((V02 / "results" / "clocks.json").read_text())["laws"]
    rows, ok = [], True
    for rec in v:
        k = (rec["law"], json.dumps(rec["params"], sort_keys=True), "C1", "ab")
        if k not in runs:
            continue
        mine = runs[k]["per_kick"]
        same = (mine["end_lyap_tangent_mean"] == rec["fixed"]["end_rate_mean"]
                and mine["generated_bits_mean"] == rec["fixed"]["generated_bits_mean"])
        ok &= same
        rows.append({"law": rec["law"], "params": rec["params"], "bit_identical": same})
    put("B-00", ok and len(rows) == 8, {"laws_compared": len(rows), "rows": rows})

    # B-01 and B-03: C3 identical to C0; internal AUC 0.5; no new dynamics
    c3 = [r for k, r in runs.items() if k[2] == "C3"]
    b01 = all(r["states_identical_to_C0"] and r["readings_identical_to_C0"]
              and r["internal_auc_vs_C0"] == 0.5
              and r["per_kick"]["end_lyap_tangent_mean"] == c0[r["axis"]]["per_kick"]["end_lyap_tangent_mean"]
              and r["per_kick"]["end_lyap_twin_mean"] == c0[r["axis"]]["per_kick"]["end_lyap_twin_mean"]
              for r in c3)
    put("B-01", b01, {"runs": len(c3)})
    put("B-03", all(not r["changed_dynamics"] for r in c3), {"runs": len(c3)})

    # B-02: C3 per-time = C0 per-kick / mean tick in window
    worst = 0.0
    for r in c3:
        mean_tick = r["window_time_stretch"] / CFG["window_stretch"]
        want = c0[r["axis"]]["per_kick"]["end_lyap_tangent_mean"] / mean_tick
        got = r["per_time"]["end_lyap_tangent_mean"]
        worst = max(worst, abs(got - want) / abs(want))
    put("B-02", worst < 1e-12, {"worst_relative_gap": worst,
                                "note": "exact up to the order of floating-point sums"})

    # B-04: reference tells every descending arm (AUC 1)
    desc = [r for k, r in runs.items()]
    put("B-04", all(r["reference_auc_vs_C0"] == 1.0 for r in desc),
        {"runs": len(desc), "min_auc": min(r["reference_auc_vs_C0"] for r in desc)})

    # B-05: C1 starves under unfloored laws, both axes
    vals = {f"{l[0]} {l[1]} {ax}": runs[l + ("C1", ax)]["per_kick"]["end_bits_tangent_mean"]
            for l in unfloored for ax in axes}
    put("B-05", all(x < TH["starved_bits_per_kick"] for x in vals.values()),
        {"max_bits_per_kick": max(vals.values())})

    # B-06: internal tells C1 from C0 under unfloored laws
    a = {f"{l[0]} {l[1]} {ax}": runs[l + ("C1", ax)]["internal_auc_vs_C0"]
         for l in unfloored for ax in axes}
    put("B-06", all(x >= TH["tells_apart_auc"] or x <= 1 - TH["tells_apart_auc"] for x in a.values()),
        {"auc_range": [min(a.values()), max(a.values())]})

    # B-07: C2 whole-run bits > C1 (all descending laws), C2 end < 0.1 nats (unfloored)
    more = {f"{l[0]} {l[1]} {ax}": (runs[l + ("C2", ax)]["per_kick"]["generated_bits_mean"],
                                   runs[l + ("C1", ax)]["per_kick"]["generated_bits_mean"])
            for l in laws for ax in axes}
    c2_end = {f"{l[0]} {l[1]} {ax}": runs[l + ("C2", ax)]["per_kick"]["end_lyap_tangent_mean"]
              for l in unfloored for ax in axes}
    fails = [k for k, (c2, c1) in more.items() if not c2 > c1]
    put("B-07", not fails and all(x < 0.1 for x in c2_end.values()),
        {"c2_not_above_c1": fails, "max_c2_end_unfloored": max(c2_end.values())})

    # B-08: floored arms near the frozen curve
    fl = [l for l in laws if l[0] == "floored"][0]
    parts = {}
    for arm, target in (("C1", FROZEN_QUARTER), ("C2", FROZEN_HALF)):
        for ax in axes:
            x = runs[fl + (arm, ax)]["per_kick"]["end_lyap_tangent_mean"]
            parts[f"{arm} {ax}"] = {"end": x, "target": target, "ratio": x / target,
                                    "within": abs(x / target - 1) <= TH["floor_match_rel"]}
    put("B-08", all(p["within"] for p in parts.values()), parts)

    # B-09 drift; B-10 twin agreement
    allruns = list(runs.values()) + list(c0.values())
    put("B-09", all(r["drift_max"] < TH["drift"] for r in allruns),
        {"max_drift": max(r["drift_max"] for r in allruns)})
    put("B-10", all(r["twin_agree_count"] >= 60 for r in allruns),
        {"min_agree": min(r["twin_agree_count"] for r in allruns)})

    # B-11: nobody above C0 + 0.02 nats per kick
    over = [f"{k}" for k, r in runs.items()
            if r["per_kick"]["end_lyap_tangent_mean"] > c0[k[3]]["per_kick"]["end_lyap_tangent_mean"] + 0.02]
    put("B-11", not over, {"over": over})

    # B-12: finite horizon
    rows, ok = [], True
    for l in finite:
        for ax in axes:
            r3 = runs[l + ("C3", ax)]
            before_zeno = r3["elapsed"] < r3["total_duration"]
            ratio = r3["per_time"]["end_lyap_tangent_mean"] / c0[ax]["per_kick"]["end_lyap_tangent_mean"]
            tails = {arm: runs[l + (arm, ax)]["tail_share_last_quarter"] for arm in ("C1", "C2")}
            settled = all(t < 0.05 for t in tails.values())
            ok &= before_zeno and ratio > 1e3 and settled
            rows.append({"law": l[0], "params": json.loads(l[1]), "axis": ax,
                         "c3_before_zeno": before_zeno, "c3_per_time_over_c0_per_kick": ratio,
                         "last_quarter_share": tails})
    put("B-12", ok, {"rows": rows,
                     "post_freeze": "per-time rate counted as 'growing without bound' when the end window "
                                    "runs over 1000x C0's per-kick rate; a finite total counted when the "
                                    "last quarter of kicks adds under 5% of the run's bits"},
        kind="frozen for C3's Zeno point; post_freeze thresholds for the rest (L-B-002)")

    held = sum(v["holds"] for v in out.values())
    card = {"held": held, "of": len(out), "predictions": out,
            "config_sha256": res["config_sha256"], "prereg_sha256": res["prereg_sha256"]}
    (ROOT / "results" / "scorecard.json").write_text(json.dumps(card, indent=1) + "\n")
    for pid, v in out.items():
        print(f"{pid}  {'HOLDS' if v['holds'] else 'FAILS'}")
    print(f"{held}/{len(out)}")
    return card


if __name__ == "__main__":
    score()
