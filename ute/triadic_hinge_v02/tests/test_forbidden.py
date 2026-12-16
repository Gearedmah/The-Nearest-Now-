"""Brief item 6: no G and no Planck time (nor hbar or c) anywhere in the model code."""
import re
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src"
PATTERNS = [r"6\.67\d*\s*[eE]\s*-?\s*11", r"5\.39\d*\s*[eE]\s*-?\s*44", r"1\.05\d*\s*[eE]\s*-?\s*34",
            r"6\.62\d*\s*[eE]\s*-?\s*34", r"299792458", r"2\.99792\d*\s*[eE]\s*\+?8",
            r"scipy\.constants", r"from\s+scipy\s+import\s+constants",
            r"\b(hbar|G_newton|G_N|t_planck|planck_time|l_planck|gravitational_constant)\b"]


def test_no_forbidden_constants():
    files = sorted(SRC.glob("*.py"))
    assert len(files) >= 8
    for f in files:
        text = f.read_text()
        for p in PATTERNS:
            assert not re.search(p, text), f"{f.name}: {p}"
