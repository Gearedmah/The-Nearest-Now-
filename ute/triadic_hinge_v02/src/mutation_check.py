"""Planted-bug check: is the test suite able to fail?

Copies src/ to a sibling folder (so the read-only import of v0.1 still
resolves), plants one bug at a time, runs the suite against the copy, and
records whether it failed. Writes results/mutation_check.json.

    python3 src/mutation_check.py
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
MUT = ROOT / "_mutant_src"

MUTATIONS = [
    ("carrier turns the wrong way", "rotations.py", "return rotate(x, N_HAT, theta)", "return rotate(x, N_HAT, -theta)"),
    ("kicked tangent drops the shear term", "models.py", "w2 = w2 + np.cross(self.e, y2) * gw", "w2 = w2"),
    ("LZ76 count starts at 0", "novelty.py", "c, l, i, k, k_max = 1, 1, 0, 1, 1", "c, l, i, k, k_max = 0, 1, 0, 1, 1"),
    ("geometric total off by 1e-6", "descent.py", 'return 1.0 / (1.0 - p["q"])', 'return 1.0 / (1.0 - p["q"]) + 1e-6'),
    ("history stops checking the chain link", "history.py", "if r.index != i or r.prev != prev or", "if r.index != i or"),
    ("quantizer off-centre", "models.py", "return -1.0 + (i + 0.5) * 2.0 / levels", "return -1.0 + (i + 0.4) * 2.0 / levels"),
    ("tilt flow twists backwards", "models.py", "y = rotate(y, self.e, self.kappa * u * h)", "y = rotate(y, self.e, -self.kappa * u * h)"),
    ("seed collision restored (L-v2-005)", "novelty.py",
     "return np.random.default_rng(np.random.SeedSequence(seed, spawn_key=(0x7A,)))", "return np.random.default_rng(seed)"),
    ("FM receiver threshold flipped", "carrier.py", "return (adv > SQRT3 * omega * slot).astype(int)",
     "return (adv < SQRT3 * omega * slot).astype(int)"),
    ("memory relaxes a full step per half step", "models.py", "d = np.exp(-0.5 * h / self.mu)", "d = np.exp(-h / self.mu)"),
    ("decision rule tests the period backwards", "run_v02.py", "    if period is not None:\n        return \"REPEAT\"",
     "    if period is None:\n        return \"REPEAT\""),
    ("exact Rodrigues matrix wrong", "exact_checks.py", "(1 - c) * k[i] * k[j]", "(1 + c) * k[i] * k[j]"),
]


def run():
    results = []
    for name, fname, old, new in MUTATIONS:
        if MUT.exists():
            shutil.rmtree(MUT)
        shutil.copytree(SRC, MUT, ignore=shutil.ignore_patterns("__pycache__"))
        text = (MUT / fname).read_text()
        if text.count(old) != 1:
            results.append({"mutation": name, "applied": False, "caught": None})
            continue
        (MUT / fname).write_text(text.replace(old, new))
        env = dict(os.environ, UTE_V02_SRC=str(MUT))
        p = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", str(ROOT / "tests")],
                           env=env, capture_output=True, text=True, timeout=900)
        last = [l for l in p.stdout.strip().splitlines() if l.strip()][-1]
        results.append({"mutation": name, "file": fname, "applied": True, "caught": p.returncode != 0, "summary": last})
        print(f"{'CAUGHT' if p.returncode else 'MISSED'}  {name}: {last}", flush=True)
    shutil.rmtree(MUT, ignore_errors=True)
    (ROOT / "results" / "mutation_check.json").write_text(json.dumps(results, indent=1))
    return results


if __name__ == "__main__":
    run()
