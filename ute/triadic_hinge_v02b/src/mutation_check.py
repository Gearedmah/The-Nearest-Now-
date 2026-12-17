"""Planted-bug check: each mutation must make the test suite fail.

    python3 src/mutation_check.py
"""
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MUTATIONS = {"M1": "C3 given C1's turn", "M2": "tangent vectors from the state stream",
             "M3": "a step that is not a rotation", "M4": "reference observer denied its times"}


def main():
    out = {}
    base = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests"],
                          cwd=ROOT, capture_output=True, text=True)
    out["clean"] = {"returncode": base.returncode, "tail": base.stdout.strip().splitlines()[-1]}
    for m, what in MUTATIONS.items():
        env = dict(os.environ, UTE_V02B_MUTATION=m)
        r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests"],
                           cwd=ROOT, capture_output=True, text=True, env=env)
        failed = [ln.split("::")[1].split(" ")[0] for ln in r.stdout.splitlines() if ln.startswith("FAILED")]
        out[m] = {"what": what, "caught": r.returncode != 0, "failed_tests": failed,
                  "tail": r.stdout.strip().splitlines()[-1]}
        print(m, what, "caught" if r.returncode else "NOT CAUGHT", failed)
    print("clean:", out["clean"]["tail"])
    (ROOT / "results" / "mutation_check.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
