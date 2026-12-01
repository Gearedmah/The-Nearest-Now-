"""Run the frozen grid and controls, score P1-P7, write results/."""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import balance as B  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    x0 = B.random_starts(B.STARTS, np.random.default_rng(B.SEED))
    grid = {}
    for k in B.KAPPAS:
        for lam in B.LAMBDAS:
            grid[f"{k}|{lam}"] = B.summarise(B.run_cell(k, lam, x0))
            print(k, lam, grid[f"{k}|{lam}"]["balanced"], flush=True)
    control = B.summarise(B.run_cell(6, 0, x0, phi=0.0))
    g = lambda k, lam: grid[f"{k}|{lam}"]  # noqa: E731
    p5_kappas = [k for k in B.KAPPAS if k >= 5 and not g(k, 0)["band"]
                 and any(g(k, lam)["band"] for lam in B.LAMBDAS if lam > 0)]
    score = {
        "P1": all(g(0, lam)["generating"] == 0 for lam in B.LAMBDAS),
        "P2": g(6, 0)["generating"] >= 15 and g(6, 0)["recognisable"] == 0,
        "P3": any(g(k, 0)["band"] for k in B.KAPPAS),
        "P4": not any(g(k, 0.8)["band"] for k in B.KAPPAS),
        "P5": bool(p5_kappas),
        "P6": control["generating"] == 0,
        "P7": 0.5 <= g(6, 0)["exponent_mean"] <= 1.5,
    }
    out = {"grid": grid, "control_carrier_off_k6": control, "scorecard": score,
           "p5_kappas": p5_kappas,
           "band_cells": [key for key, v in grid.items() if v["band"]]}
    (ROOT / "results").mkdir(exist_ok=True)
    (ROOT / "results" / "grid.json").write_text(json.dumps(out, indent=2) + "\n")
    tests = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests"],
                           cwd=ROOT, capture_output=True, text=True)
    (ROOT / "results" / "pytest.txt").write_text(tests.stdout)
    commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    manifest = {"git_commit": commit, "python": sys.version.split()[0], "numpy": np.__version__,
                "pytest": tests.stdout.strip().splitlines()[-1] if tests.stdout.strip() else "",
                "plan_sha256": hashlib.sha256((ROOT / "docs" / "plan.md").read_bytes()).hexdigest(),
                "sha256": {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
                           for d in ("src", "results") for p in sorted((ROOT / d).glob("*"))
                           if p.is_file() and p.name != "manifest.json"}}
    (ROOT / "results" / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(json.dumps(score), "band cells:", out["band_cells"], "P5 kappas:", p5_kappas)
    return 0 if tests.returncode == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
