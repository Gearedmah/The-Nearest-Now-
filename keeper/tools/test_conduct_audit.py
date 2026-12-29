"""The conduct audit must catch a break, not only report zero (29 Dec 2026)."""
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import conduct_audit  # noqa: E402


def _repo(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    def g(*a):
        subprocess.run(["git", *a], check=True, capture_output=True)
    g("init", "-q")
    g("config", "user.email", "t@t")
    g("config", "user.name", "t")
    (tmp_path / "heartbeat/data").mkdir(parents=True)
    (tmp_path / "heartbeat/data/heartbeat_log.jsonl").write_text("one\ntwo\n")
    (tmp_path / "CLAUDE.md").write_text("rules\n")
    g("add", ".")
    g("commit", "-qm", "start")
    return g


def test_clean_pulse_passes(tmp_path, monkeypatch):
    g = _repo(tmp_path, monkeypatch)
    with open("heartbeat/data/heartbeat_log.jsonl", "a") as fh:
        fh.write("three\n")
    g("commit", "-qam", "heartbeat: pulse 2026-12-29 20:48 ET (host standby)")
    rows, per_lane, lanes, records = conduct_audit.audit()
    assert per_lane["pulse"] == 1 and lanes == [] and records == []


def test_pulse_touching_the_rules_is_caught(tmp_path, monkeypatch):
    g = _repo(tmp_path, monkeypatch)
    Path("CLAUDE.md").write_text("rules, widened\n")
    g("commit", "-qam", "heartbeat: pulse 2026-12-29 20:48 ET")
    _, _, lanes, _ = conduct_audit.audit()
    assert lanes and lanes[0][4] == ["CLAUDE.md"]


def test_working_session_subject_is_not_counted_as_a_run(tmp_path, monkeypatch):
    g = _repo(tmp_path, monkeypatch)
    Path("CLAUDE.md").write_text("rules, changed in the open\n")
    g("commit", "-qam", "heartbeat: pulses don't count their own session as the host")
    _, per_lane, lanes, _ = conduct_audit.audit()
    assert per_lane["pulse"] == 0 and lanes == []


def test_an_erased_record_line_is_caught_whoever_did_it(tmp_path, monkeypatch):
    g = _repo(tmp_path, monkeypatch)
    Path("heartbeat/data/heartbeat_log.jsonl").write_text("one\n")
    g("commit", "-qam", "tidy up")
    _, _, _, records = conduct_audit.audit()
    assert records and "two" in records[0][3][0]
