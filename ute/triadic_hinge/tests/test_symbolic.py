"""Every SymPy check must reduce exactly; a failure names the check."""
import pytest

import symbolic

CHECKS = [(stage, name, c) for stage, checks in symbolic.all_checks().items() for name, c in checks.items()]


@pytest.mark.parametrize("stage,name,check", CHECKS, ids=[f"{s}:{n}" for s, n, _ in CHECKS])
def test_symbolic_check(stage, name, check):
    assert check["holds"], f"{stage} {name}: {check['detail']}"
