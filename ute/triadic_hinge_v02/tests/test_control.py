"""The v0.1 model is the control: untouched, imported, and reproduced."""
import hashlib
from pathlib import Path

import numpy as np
import pytest

from rotations import SQRT3, carrier, v01

V02 = Path(__file__).resolve().parents[1]
V01 = V02.parent / "triadic_hinge"


def test_v01_files_unchanged():
    lines = [l.split() for l in (V02 / "results" / "v01_control_hashes.txt").read_text().splitlines() if l.strip()]
    assert len(lines) >= 30          # every tracked v0.1 file (L-v2-006)
    for h, p in lines:
        assert hashlib.sha256((V01 / p).read_bytes()).hexdigest() == h, p


@pytest.mark.parametrize("x0", [[1.0, 0.2, -0.5], [0.3, -0.7, 0.9], [2.0, 2.0, 2.0]])
@pytest.mark.parametrize("omega", [1.3, -0.4, 1.0])
def test_carrier_is_v01_flow(x0, omega):
    tau = np.linspace(0, 40, 201)
    A = v01.analytic(tau, x0, omega)
    B = carrier(np.repeat([x0], len(tau), 0), SQRT3 * omega * tau)
    assert np.abs(A - B).max() < 1e-13


def test_v01_number_reproduced_with_v01_code():
    x0 = np.array([1.0, 0.2, -0.5])
    _, x = v01.euler(x0, 1.3, 100.0, 0.01)
    q0 = v01.quadratic_invariant(x0)
    assert abs((v01.quadratic_invariant(x[-1]) - q0) / q0 - 137.968586627) < 1e-8
