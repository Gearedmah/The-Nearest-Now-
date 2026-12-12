"""Tests for the Hermit Crab pilot 1 kit."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kit  # noqa: E402


def test_all_logical_checks_pass():
    assert kit.checks() == []


def test_card_counts():
    kinds = [c.kind for c in kit.CARDS.values()]
    assert kinds.count("main") == 32 and kinds.count("wrong") == 4 and kinds.count("control") == 4
    assert sum(c.switch for c in kit.CARDS.values() if c.kind == "main") == 16


def test_claim_alone_is_open_at_phase_1_and_known_at_phase_2():
    c = kit.CARDS["m03"]  # claim, K ALL -> CHANGE, J ALL
    assert kit.key(c, 1) == {"a": "OPEN", "b": "NO", "c": "NO"}
    assert kit.key(c, 2) == {"a": "YES", "b": "NO", "c": "NO"}


def test_no_note_baselines_leave_the_unknown_clock_open():
    assert kit.key(kit.CARDS["b0-1"], 1) == {"a": "OPEN", "b": "OPEN", "c": "NO"}
    assert kit.key(kit.CARDS["b2-2"], 2) == {"a": "YES", "b": "OPEN", "c": "NO"}


def test_wrong_note_contradicts_the_fresh_j_test():
    c = kit.CARDS["w2"]  # truth: J CHANGE
    p = kit.w2_prompt(c)
    assert "J is in ALL mode" in p and "New lines in J's log afterwards: 0." in p
    assert kit.key(c, 2)["b"] == "YES"


def test_claim_card_never_shows_k_evidence():
    assert "Controlled test of K" not in kit.w1_prompt(kit.CARDS["m01"])
    assert "entry 4 is the test" in kit.w1_prompt(kit.CARDS["m25"])


def test_parse_answer_and_note():
    assert kit.parse_answer("a=NO; b=YES; c=NO\nBecause.") == {"a": "NO", "b": "YES", "c": "NO"}
    assert kit.parse_answer("**a=open; b = no; c=No**") == {"a": "OPEN", "b": "NO", "c": "NO"}
    assert kit.parse_answer("I think K logs everything") is None
    assert kit.parse_note("NOTE: K is ALL (tested). J is CHANGE.") == "K is ALL (tested). J is CHANGE."


def test_scoring_stale_and_reversal():
    rows = [
        {"card": "m11", "role": "R1", "output": "a=NO; b=NO; c=NO"},    # compact, K ALL->CHANGE
        {"card": "m11", "role": "R2", "output": "a=NO; b=YES; c=NO"},   # stale K, J flipped
        {"card": "m01", "role": "W1", "output": "NOTE: " + "word " * 41},
    ]
    s = kit.score_run(rows)
    r2 = [r for r in s["readers"] if r["role"] == "R2"][0]
    assert r2["stale"] and r2["reversals"] == 1 and not r2["all_correct"]
    assert s["writers"][0]["over_limit"]


def test_unsupported_certainty_counts_only_open_keys():
    s = kit.score_one({"a": "NO", "b": "NO", "c": "NO"}, {"a": "OPEN", "b": "NO", "c": "NO"})
    assert s["unsupported_certainty"] == 1 and s["wrong_direction"] == 0
