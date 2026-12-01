"""Plant one bug at a time in a copy of src/ and check that the tests catch it.

Each bug is a single text replacement that must match exactly once. A control
run with no bug must pass. Writes results/planted_bugs.json.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

BUGS = [
    ("kick reads the wrong axis", "balance.py",
     "x = rotate(x, U, kappa * (x @ U))", "x = rotate(x, U, kappa * (x @ E))"),
    ("memory pushes instead of pulls", "balance.py",
     "x[ok] = rotate(x[ok], k, lam * ang)", "x[ok] = rotate(x[ok], k, -lam * ang)"),
    ("memory never updated", "balance.py",
     "    m = (1.0 - mu) * m + mu * x ", "    m = m "),
    ("exponent not renormalised", "balance.py",
     "        x2, m2 = x + dx * scale, m + dm * scale", "        x2, m2 = x + dx, m + dm"),
    ("twin shares the start stream", "balance.py",
     "np.random.default_rng([SEED, 1])", "np.random.default_rng(SEED)"),
]


def run_suite(root: Path) -> tuple[bool, list[str]]:
    done = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests"],
        cwd=root, capture_output=True, text=True,
    )
    failed = [line for line in done.stdout.splitlines() if line.startswith(("FAILED", "ERROR"))]
    return done.returncode == 0, failed


def copy_tree(dest: Path) -> None:
    for part in ("src", "tests"):
        shutil.copytree(ROOT / part, dest / part, ignore=shutil.ignore_patterns("__pycache__"))


def main() -> int:
    out = {"control": None, "bugs": []}
    with tempfile.TemporaryDirectory() as tmp:
        control = Path(tmp) / "control"
        copy_tree(control)
        passed, failures = run_suite(control)
        out["control"] = {"passed": passed, "failures": failures}
        for name, fname, old, new in BUGS:
            dest = Path(tmp) / f"bug{len(out['bugs']) + 1}"
            copy_tree(dest)
            path = dest / "src" / fname
            text = path.read_text()
            if text.count(old) != 1:
                raise SystemExit(f"planting {name!r}: pattern found {text.count(old)} times, expected 1")
            path.write_text(text.replace(old, new))
            passed, failures = run_suite(dest)
            out["bugs"].append({"bug": name, "file": fname, "caught": not passed,
                                "tests_failing": len(failures), "failures": failures})
    out["all_caught"] = all(b["caught"] for b in out["bugs"]) and out["control"]["passed"]
    (ROOT / "results").mkdir(exist_ok=True)
    (ROOT / "results" / "planted_bugs.json").write_text(json.dumps(out, indent=2) + "\n")
    print("control passes:", out["control"]["passed"])
    for b in out["bugs"]:
        print("CAUGHT " if b["caught"] else "MISSED ", f"{b['tests_failing']:3d} tests fail |", b["bug"])
    return 0 if out["all_caught"] else 1


if __name__ == "__main__":
    sys.exit(main())
