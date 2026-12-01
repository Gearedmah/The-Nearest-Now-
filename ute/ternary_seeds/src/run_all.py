"""Run everything and write results/: the pytest log, the first test, the
planted bugs, and a manifest (versions, git commit, SHA-256 of every input
and output).

    python3 src/run_all.py
"""

from __future__ import annotations

import hashlib
import json
import platform
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def git_commit() -> str:
    try:
        return subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True,
                              text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def main() -> int:
    RESULTS.mkdir(exist_ok=True)
    tests = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests"],
                           cwd=ROOT, capture_output=True, text=True)
    (RESULTS / "pytest.txt").write_text(tests.stdout)
    first = subprocess.run([sys.executable, "src/first_test.py"], cwd=ROOT, capture_output=True, text=True)
    bugs = subprocess.run([sys.executable, "src/planted_bugs.py"], cwd=ROOT, capture_output=True, text=True)
    import pytest  # noqa: PLC0415  (only for its version)

    manifest = {
        "git_commit": git_commit(),
        "python": sys.version.split()[0],
        "pytest": pytest.__version__,
        "platform": platform.platform(),
        "exit_codes": {"pytest": tests.returncode, "first_test": first.returncode, "planted_bugs": bugs.returncode},
        "summaries": {
            "pytest": tests.stdout.strip().splitlines()[-1] if tests.stdout.strip() else "",
            "first_test": first.stdout.strip().splitlines(),
            "planted_bugs": bugs.stdout.strip().splitlines(),
        },
        "sha256": {
            str(p.relative_to(ROOT)): sha(p)
            for folder in ("src", "seeds", "results")
            for p in sorted((ROOT / folder).glob("*"))
            if p.is_file() and p.name != "manifest.json"
        },
    }
    (RESULTS / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(json.dumps(manifest["exit_codes"]), manifest["summaries"]["pytest"])
    return 0 if not any(manifest["exit_codes"].values()) else 1


if __name__ == "__main__":
    sys.exit(main())
