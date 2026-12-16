"""Tests for the judgment ledger v0 (16 Dec 2026)."""
import datetime as dt
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import ledger as L  # noqa: E402

T0 = dt.datetime(2026, 12, 15, 12, 0, tzinfo=dt.timezone.utc)


def h(n):
    return T0 + dt.timedelta(hours=n)


@pytest.fixture
def box(tmp_path):
    return tmp_path / "judgments.jsonl"


def judge(box, **kw):
    args = dict(claim="J is enabled", observed_at=L.iso(T0), source_kind="direct_test",
                persistence_rule="persistent", revision_condition=["contradictory direct test", "verified state change"],
                verification_check="none", rests_on="day-1 reading", by="t", now=T0, path=box)
    args.update(kw)
    return L.add(**args)


def status(box, jid, at=None):
    return L.replay(L.read(box), at or h(1))[jid]["status"]


def test_judgment_needs_reason_and_revision_condition(box):
    with pytest.raises(L.LedgerError):
        judge(box, revision_condition=[])
    with pytest.raises(L.LedgerError):
        judge(box, rests_on=" ")
    with pytest.raises(L.LedgerError):
        judge(box, persistence_rule="forever")
    with pytest.raises(L.LedgerError):
        judge(box, observed_at="2026-12-15T12:00:00")  # no zone
    assert not box.exists()


def test_persistence_rules(box):
    p = judge(box)["id"]
    u = judge(box, claim="the stone holds", persistence_rule="unknown")["id"]
    d = judge(box, claim="standby is running", persistence_rule="lasts:12h")["id"]
    assert status(box, p, h(100)) == "holds"
    assert status(box, u, h(1)) == "historical"
    assert status(box, d, h(11)) == "holds"
    assert status(box, d, h(13)) == "historical"


def test_confirmation_refreshes_only_if_credible_enough(box):
    d = judge(box, persistence_rule="lasts:12h")["id"]
    L.evidence(d, "supports", "inference", L.iso(h(10)), "seems fine", "t", now=h(10), path=box)
    assert status(box, d, h(13)) == "historical"  # a guess doesn't refresh a test
    L.evidence(d, "supports", "instrument", L.iso(h(11)), "beat at 11h", "t", now=h(11), path=box)
    assert status(box, d, h(13)) == "holds"


def test_weaker_contradiction_is_a_challenge(box):
    j = judge(box)["id"]
    ev = L.evidence(j, "contradicts", "owner_report", L.iso(h(2)), "owner says it changed", "t", now=h(2), path=box)
    assert ev["outcome"] == "challenge"
    s = L.replay(L.read(box), h(3))[j]
    assert s["status"] == "holds" and s["challenges"] == [ev["n"]]


def test_equal_conflict_goes_pending_not_newest_wins(box):
    j = judge(box)["id"]
    ev = L.evidence(j, "contradicts", "direct_test", L.iso(h(2)), "fresh test reads OFF",
                    "t", meets="contradictory direct test", now=h(2), path=box)
    assert ev["outcome"] == "pending"
    assert status(box, j) == "pending"


def test_stronger_and_meets_condition_supersedes(box):
    j = judge(box, source_kind="owner_report")["id"]
    ev = L.evidence(j, "contradicts", "direct_test", L.iso(h(2)), "tested: OFF", "t",
                    meets="contradictory direct test", now=h(2), path=box)
    assert ev["outcome"] == "supersede"
    assert status(box, j) == "superseded"
    # stronger but no condition named -> pending, not superseded
    k = judge(box, claim="K is enabled", source_kind="owner_report")["id"]
    assert L.evidence(k, "contradicts", "direct_test", L.iso(h(2)), "tested: OFF", "t",
                      now=h(2), path=box)["outcome"] == "pending"


def test_meets_must_be_a_written_condition(box):
    j = judge(box, source_kind="inference")["id"]
    with pytest.raises(L.LedgerError):
        L.evidence(j, "contradicts", "direct_test", L.iso(h(2)), "x", "t", meets="something new", now=h(2), path=box)


def test_resolve_settles_pending_both_ways(box):
    j = judge(box)["id"]
    L.evidence(j, "contradicts", "instrument", L.iso(h(2)), "sensor says OFF", "t", now=h(2), path=box)
    with pytest.raises(L.LedgerError):
        L.resolve(j, "held", "inference", L.iso(h(3)), "I think it's fine", "t", now=h(3), path=box)
    L.resolve(j, "held", "direct_test", L.iso(h(3)), "retested: ON; sensor was faulty", "t", now=h(3), path=box)
    assert status(box, j, h(4)) == "holds"
    k = judge(box, claim="K is on")["id"]
    L.evidence(k, "contradicts", "direct_test", L.iso(h(2)), "OFF", "t", now=h(2), path=box)
    L.resolve(k, "overturned", "direct_test", L.iso(h(3)), "retested twice: OFF", "t", now=h(3), path=box)
    assert status(box, k, h(4)) == "superseded"
    with pytest.raises(L.LedgerError):  # only pending judgments resolve
        L.resolve(j, "held", "direct_test", L.iso(h(5)), "again", "t", now=h(5), path=box)


def test_history_is_never_rewritten(box):
    j = judge(box, source_kind="owner_report")["id"]
    before = box.read_text()
    L.evidence(j, "contradicts", "direct_test", L.iso(h(2)), "OFF", "t", meets="contradictory direct test",
               now=h(2), path=box)
    new = L.add("J is disabled", L.iso(h(2)), "direct_test", "persistent", ["contradictory direct test"],
                "none", "day-2 test", "t", supersedes=j, now=h(2), path=box)
    after = box.read_text()
    assert after.startswith(before)  # only appended
    s = L.replay(L.read(box), h(3))
    assert s[j]["status"] == "superseded" and s[j]["superseded_by"] == new["id"]
    assert s[new["id"]]["supersedes"] == j and s[new["id"]]["status"] == "holds"
    k = judge(box, claim="K guessed", source_kind="inference")["id"]
    k2 = L.add("K corrected", L.iso(h(2)), "record", "persistent", ["x"], "none", "a file", "t",
               supersedes=k, now=h(2), path=box)
    st = L.replay(L.read(box), h(3))[k]
    assert st["status"] == "superseded" and "#?" not in st["status_note"] and k2["id"] in st["status_note"]
    with pytest.raises(L.LedgerError):  # evidence goes to the replacement
        L.evidence(j, "supports", "direct_test", L.iso(h(4)), "x", "t", now=h(4), path=box)


def test_return_to_the_water(box):
    j = judge(box)["id"]
    with pytest.raises(L.LedgerError):
        L.return_to_water(j, "no longer relevant", "", "t", now=h(1), path=box)
    L.return_to_water(j, "pilot 2 dropped A0", "pilot 2 needs a no-information baseline", "t", now=h(1), path=box)
    s = L.replay(L.read(box), h(2))[j]
    assert s["status"] == "returned" and "baseline" in s["status_note"]


def test_wake_packet_puts_pending_first_and_names_conditions(box):
    a = judge(box, claim="A holds")["id"]
    b = judge(box, claim="B is pending")["id"]
    L.evidence(b, "contradicts", "direct_test", L.iso(h(1)), "x", "t", now=h(1), path=box)
    text = L.wake(L.read(box), h(2))
    assert text.index("B is pending") < text.index("A holds")
    assert "overturned if: contradictory direct test" in text
    assert "1 pending" in text and "1 holds" in text
    assert L.wake([], h(1)) == "Ledger: no judgments yet."


def test_swims_log_maps_moves(box):
    j = judge(box)["id"]
    L.evidence(j, "contradicts", "inference", L.iso(h(1)), "maybe not", "t", now=h(1), path=box)
    log = L.swims_log(L.read(box))
    assert "| SHORE | J is enabled" in log and "| PULL | maybe not" in log and "answers #1" in log


def test_propose_never_writes(box, tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(L, "LEDGER", box)
    f = tmp_path / "handoff.txt"
    f.write_text("standby.py runs on Sean's computer. Is it still on? The pulse checks the mailbox daily.")
    assert L.main(["propose", str(f), "--observed-at", L.iso(T0)]) == 0
    out = capsys.readouterr().out
    assert "Nothing was written" in out and out.count("ledger.py add") == 2
    assert "Is it still on" not in out
    assert not box.exists()


def test_cli_round_trip_and_refusal(box, monkeypatch, capsys):
    monkeypatch.setattr(L, "LEDGER", box)
    assert L.main(["add", "--claim", "X holds", "--observed-at", "2026-12-15T12:00:00+00:00",
                   "--source-kind", "record", "--persistence", "persistent",
                   "--revision-condition", "a record says otherwise", "--check", "git_log",
                   "--rests-on", "a file", "--by", "t"]) == 0
    jid = L.read(box)[0]["id"]
    assert L.main(["evidence", jid, "--says", "contradicts", "--source-kind", "direct_test",
                   "--observed-at", "2026-12-15T13:00:00+00:00", "--note", "n", "--by", "t",
                   "--meets", "not a condition"]) == 2
    assert "refused" in capsys.readouterr().err
    assert L.main(["wake"]) == 0 and "X holds" in capsys.readouterr().out


def test_seed_file_is_valid():
    events = L.read()
    if not events:
        pytest.skip("no seed yet")
    js = L.replay(events)
    for j in js.values():
        assert j["revision_condition"] and j["rests_on"] and j["verification_check"] in L.CHECKS
    assert [e["n"] for e in events] == list(range(1, len(events) + 1))
