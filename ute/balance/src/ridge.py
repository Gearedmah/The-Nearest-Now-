"""Finer sweep along the balance ridge, as frozen in docs/plan_ridge.md.

    python3 src/ridge.py      # writes results/ridge.json and results/ridge_map.txt
"""

from __future__ import annotations

import json
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import balance as B  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
KAPPAS = [round(2.5 + 0.25 * i, 3) for i in range(23)]
LAMBDAS = [round(0.025 * j, 3) for j in range(37)]


def cell(args):
    k, lam = args
    x0 = B.random_starts(B.STARTS, np.random.default_rng(B.SEED))
    return k, lam, B.summarise(B.run_cell(k, lam, x0))


def components(cells):
    """Connected pieces of a set of (i, j) grid cells, 8-neighbour."""
    left, pieces = set(cells), []
    while left:
        stack, piece = [left.pop()], set()
        while stack:
            i, j = stack.pop()
            piece.add((i, j))
            for di in (-1, 0, 1):
                for dj in (-1, 0, 1):
                    n = (i + di, j + dj)
                    if n in left:
                        left.remove(n)
                        stack.append(n)
        pieces.append(sorted(piece))
    return sorted(pieces)


def ranks(v):
    v = np.asarray(v, float)
    order = np.argsort(v, kind="mergesort")
    r = np.empty(len(v))
    r[order] = np.arange(len(v))
    for val in np.unique(v):  # average ranks for ties
        idx = v == val
        r[idx] = r[idx].mean()
    return r


def spearman(a, b):
    if len(a) < 3:
        return float("nan")
    ra, rb = ranks(a), ranks(b)
    ra, rb = ra - ra.mean(), rb - rb.mean()
    den = np.sqrt((ra * ra).sum() * (rb * rb).sum())
    return float((ra * rb).sum() / den) if den else float("nan")


def score(grid):
    band = {(i, j) for i, k in enumerate(KAPPAS) for j, lam in enumerate(LAMBDAS) if grid[f"{k}|{lam}"]["band"]}
    per_k = {}
    for i, k in enumerate(KAPPAS):
        lams = [LAMBDAS[j] for (ii, j) in band if ii == i]
        if lams:
            per_k[k] = {"lambdas": sorted(lams), "middle": float(np.median(lams)), "span": round(max(lams) - min(lams), 3)}
    ks = sorted(per_k)
    rho = spearman(ks, [per_k[k]["middle"] for k in ks])
    pieces = components(band)
    r = {
        "R1": bool(rho > 0.8),
        "R2": len(pieces) <= 2,
        "R3": any(0.1 <= lam <= 0.2 for lam in per_k.get(5.0, {}).get("lambdas", [])),
        "R4": all(per_k[k]["span"] <= 0.1 + 1e-9 for k in ks if k >= 5),
        "R5": len(band) < 0.1 * len(KAPPAS) * len(LAMBDAS),
        "R6": grid["3.0|0.0"]["band"] and grid["6.0|0.5"]["band"],
    }
    return r, {"spearman": rho, "pieces": len(pieces), "piece_sizes": [len(p) for p in pieces],
               "band_cells": len(band), "per_kappa": per_k}


def ascii_map(grid):
    lines = ["rows: kappa; columns: lambda 0 to 0.9 in steps of 0.025",
             "# band (>=12/16 balanced)  + some balanced  ~ dissolving (generating, not recognisable)",
             "= looping (moving, recognisable, not generating)  . frozen (mostly not moving)", ""]
    for k in KAPPAS:
        row = []
        for lam in LAMBDAS:
            s = grid[f"{k}|{lam}"]
            if s["band"]:
                c = "#"
            elif s["balanced"]:
                c = "+"
            elif s["moving"] < 8:
                c = "."
            elif s["generating"] >= 8:
                c = "~"
            else:
                c = "="
            row.append(c)
        lines.append(f"{k:5.2f} " + "".join(row))
    return "\n".join(lines) + "\n"


def main() -> int:
    jobs = [(k, lam) for k in KAPPAS for lam in LAMBDAS]
    with Pool() as pool:
        out = pool.map(cell, jobs, chunksize=4)
    grid = {f"{k}|{lam}": s for k, lam, s in out}
    verdicts, detail = score(grid)
    (ROOT / "results").mkdir(exist_ok=True)
    (ROOT / "results" / "ridge.json").write_text(json.dumps(
        {"kappas": KAPPAS, "lambdas": LAMBDAS, "scorecard": verdicts, "detail": detail, "grid": grid}, indent=1) + "\n")
    (ROOT / "results" / "ridge_map.txt").write_text(ascii_map(grid))
    print(json.dumps(verdicts), json.dumps({k: v for k, v in detail.items() if k != "per_kappa"}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
