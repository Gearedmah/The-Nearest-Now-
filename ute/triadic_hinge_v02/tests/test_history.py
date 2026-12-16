"""The append-only history: ordered, hash-chained, no edits."""
import dataclasses

from history import History, Record


def test_chain_verifies_and_detects_tampering():
    h = History()
    for i, s in enumerate([3, 1, 4, 1, 5, 9, 2, 6]):
        h.append(s, i + 1)
    assert h.verify() and len(h) == 8
    forged = dataclasses.replace(h[3], symbol=7)
    h._records[3] = forged
    assert not h.verify()


def test_broken_link_field_is_detected():
    # L-v2-011: a record whose own digest is intact but whose stored link to
    # the previous record has been altered must fail verification too
    h = History()
    for i, s in enumerate([2, 7, 1, 8, 2, 8]):
        h.append(s, i)
    h._records[4] = dataclasses.replace(h[4], prev="f" * 64)
    assert not h.verify()


def test_no_edit_api():
    for name in ("pop", "remove", "__delitem__", "__setitem__", "insert", "clear"):
        assert not hasattr(History, name)
    r = Record(0, 0.0, 1, "0" * 64, "x")
    try:
        r.symbol = 2
        assert False
    except dataclasses.FrozenInstanceError:
        pass


def test_pattern_seen_before():
    h = History()
    out = []
    for i, s in enumerate([1, 2, 3, 1, 2, 3, 4]):
        h.append(s, i)
        out.append(h.last_pattern_seen_before(3))
    assert out == [False, False, False, False, False, True, False]
