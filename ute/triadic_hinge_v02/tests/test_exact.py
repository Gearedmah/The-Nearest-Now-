import exact_checks


def test_exact_rational_identities():
    out = exact_checks.run_all(n=150)
    failed = [k for k, v in out.items() if not v]
    assert not failed, failed
