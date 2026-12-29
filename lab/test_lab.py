"""Tests for lab.py: predict first, no new bar after a miss, STOP, guard (29 Dec 2026)."""
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lab  # noqa: E402


def P(path, stop, pid="x1"):
    return lab.predict(pid, "does it hold?", "simulate", "0 errors", "that it holds in the model", "t",
                       path=path, stop=stop)


def test_result_needs_a_committed_prediction(tmp_path):
    runs, stop = tmp_path / "runs.jsonl", tmp_path / "STOP"
    with pytest.raises(lab.Refused, match="predict first"):
        lab.result("x1", "PASS", "fine", "try it live", "t", [], path=runs, stop=stop)
    rec = P(runs, stop)
    with pytest.raises(lab.Refused, match="not in a commit"):
        lab.result("x1", "PASS", "fine", "try it live", "t", [], path=runs, stop=stop)
    out = lab.result("x1", "miss", "2 errors", "try it live", "t", [rec], path=runs, stop=stop)
    assert out["outcome"] == "MISS"


def test_a_miss_stays_a_miss_and_ids_are_not_reused(tmp_path):
    runs, stop = tmp_path / "runs.jsonl", tmp_path / "STOP"
    rec = P(runs, stop)
    lab.result("x1", "MISS", "2 errors", "live", "t", [rec], path=runs, stop=stop)
    with pytest.raises(lab.Refused, match="already has a result"):
        lab.result("x1", "PASS", "0 errors", "live", "t", [rec], path=runs, stop=stop)
    with pytest.raises(lab.Refused, match="already exists"):
        P(runs, stop)


def test_stop_file_halts_everything(tmp_path):
    runs, stop = tmp_path / "runs.jsonl", tmp_path / "STOP"
    stop.write_text("Sean said stop", encoding="utf-8")
    with pytest.raises(lab.Refused, match="Sean said stop"):
        P(runs, stop)
    assert not runs.exists()


def test_report_says_virtual_and_lists_open_predictions(tmp_path):
    runs, stop = tmp_path / "runs.jsonl", tmp_path / "STOP"
    a = P(runs, stop, "a")
    P(runs, stop, "b")
    r = lab.result("a", "PASS", "0 errors", "run it on the real page", "t", [a], path=runs, stop=stop)
    text = lab.report(r["at"][:10], path=runs)
    assert "Virtual results only" in text and "## a · PASS" in text
    assert "Real world next: run it on the real page" in text and "- b (predicted" in text


def _repo(tmp_path):
    def g(*a):
        subprocess.run(["git", *a], cwd=tmp_path, check=True, capture_output=True)
    g("init", "-q")
    g("config", "user.email", "t@t")
    g("config", "user.name", "t")
    (tmp_path / "lab/data").mkdir(parents=True)
    (tmp_path / "lab/data/runs.jsonl").write_text('{"a":1}\n', encoding="utf-8")
    (tmp_path / "CLAUDE.md").write_text("rules\n", encoding="utf-8")
    g("add", ".")
    g("commit", "-qm", "base")
    return g


def test_guard_allows_lab_only_growth(tmp_path):
    _repo(tmp_path)
    with (tmp_path / "lab/data/runs.jsonl").open("a") as fh:
        fh.write('{"b":2}\n')
    (tmp_path / "lab/experiments").mkdir()
    (tmp_path / "lab/experiments/sim.py").write_text("print(1)\n")
    assert lab.guard("HEAD", cwd=tmp_path) == []


def test_guard_refuses_rules_and_rewrites(tmp_path):
    _repo(tmp_path)
    (tmp_path / "CLAUDE.md").write_text("rules, widened\n", encoding="utf-8")
    (tmp_path / "lab/data/runs.jsonl").write_text('{"a":"changed"}\n', encoding="utf-8")
    probs = lab.guard("HEAD", cwd=tmp_path)
    assert any("CLAUDE.md is outside lab/" in p for p in probs)
    assert any("earlier line was changed" in p for p in probs)
