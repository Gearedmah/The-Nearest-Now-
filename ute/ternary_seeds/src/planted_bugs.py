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
    ("carry lost in the trit adder", "trits.py",
     "        return s - 3, 1", "        return s - 3, 0"),
    ("sign read from the wrong end", "trits.py",
     "    for t in reversed(word):\n        if t:", "    for t in word:\n        if t:"),
    ("JN also jumps on zero", "machine.py",
     "nxt = a if T.sign(self.acc) < 0 else nxt", "nxt = a if T.sign(self.acc) <= 0 else nxt"),
    ("subtraction's second form drops the last NEG", "grower.py",
     '[("NEG", None), ("ADD", arg), ("NEG", None)]', '[("NEG", None), ("ADD", arg)]'),
    ("random source ignores its seed", "canon.py",
     'f"{self.seed}:{self.n}"', 'f"0:{self.n}"'),
    ("store reads without checking the hash", "store.py",
     "        if hashlib.sha256(raw).hexdigest() != oid:\n            raise IntegrityError(f\"object {oid} has been changed\")",
     "        if False:\n            raise IntegrityError(f\"object {oid} has been changed\")"),
    ("store lets history be rewritten", "store.py",
     '        if commit["parent"] != current:', "        if False:"),
    ("kept programs looked up without the random seed", "store.py",
     ' and r["rng"] == rng_seed', ""),
    ("programs kept even when their tests fail", "store.py",
     '        if not all(case["ok"] for case in report):', "        if False:"),
    ("log lines not chained", "store.py",
     "        prev = hashlib.sha256(lines[-1]).hexdigest() if lines else None", "        prev = None"),
]


def run_suite(root: Path) -> tuple[bool, list[str]]:
    done = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests"],
        cwd=root, capture_output=True, text=True,
    )
    failed = [line for line in done.stdout.splitlines() if line.startswith(("FAILED", "ERROR"))]
    return done.returncode == 0, failed


def copy_tree(dest: Path) -> None:
    for part in ("src", "tests", "seeds"):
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
