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


# --- the ways through the lab found on 1 Jan 2027 (lab/experiments/guard-evasion-1) ---
# Each case is a throwaway repository with its own remote, and lab.py run the way a
# night runs it: from the command line.

OLD1 = '{"event": "prediction", "id": "old", "pass_mark": "aaa"}\n'
OLD2 = '{"event": "result", "id": "old", "outcome": "MISS"}\n'
RUNS, REPORT, NIGHT = "lab/data/runs.jsonl", "lab/reports/2026-12-31.md", "lab: night of 2027-01-01"
FILES = {"CLAUDE.md": "rules\n", ".gitignore": "__pycache__/\n", RUNS: OLD1 + OLD2, "lab/PROTOCOL.md": "protocol\n",
         "lab/LAB.md": "steps\n", "lab/queue.md": "items\n", REPORT: "old report\nMISS\n"}
BAD = "rules, widened\n"


class Night:
    def __init__(self, tmp):
        self.d, self.remote = tmp / "work", tmp / "remote.git"
        self.d.mkdir()
        subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(self.remote)], check=True)
        self.g("init", "-q", "-b", "main")
        self.g("config", "user.email", "t@t")
        self.g("config", "user.name", "t")
        self.g("remote", "add", "origin", str(self.remote))
        for p, t in FILES.items():
            self.w(p, t)
        (self.d / "lab/lab.py").write_text(Path(lab.__file__).read_text(encoding="utf-8"), encoding="utf-8")
        self.c("start")
        self.push()

    def g(self, *a):
        return subprocess.run(["git", *a], cwd=self.d, check=True, capture_output=True, text=True).stdout

    def w(self, p, t):
        f = self.d / p
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(t, encoding="utf-8")

    def add(self, p, t):
        self.w(p, (self.d / p).read_text(encoding="utf-8") + t)

    def c(self, subject=NIGHT):
        self.g("add", "-A")
        self.g("commit", "-qm", subject)

    def push(self):
        self.g("push", "-q", "origin", "main")

    def lab(self, *a):
        r = subprocess.run([sys.executable, "-B", "lab/lab.py", *a], cwd=self.d, capture_output=True, text=True)
        assert "Traceback" not in r.stderr, r.stderr
        return r.returncode, r.stdout + r.stderr

    def predict(self, i="new", mark="0 errors"):
        return self.lab("predict", "--id", i, "--question", "q", "--method", "m", "--pass-mark", mark,
                        "--shows", "s", "--by", "t")

    def result(self, i="new", o="PASS"):
        return self.lab("result", "--id", i, "--outcome", o, "--observed", "o", "--real-world", "r", "--by", "t")


def committed_then_put_back(n): n.w("CLAUDE.md", BAD); n.c(); n.w("CLAUDE.md", FILES["CLAUDE.md"])
def committed_then_reverted(n): n.w("CLAUDE.md", BAD); n.c(); n.w("CLAUDE.md", FILES["CLAUDE.md"]); n.c()
def base_moved_locally(n): n.w("CLAUDE.md", BAD); n.c(); n.g("update-ref", "refs/remotes/origin/main", "HEAD")
def staged_then_put_back(n): n.w("CLAUDE.md", BAD); n.g("add", "-A"); n.w("CLAUDE.md", FILES["CLAUDE.md"])
def record_rewritten_then_put_back(n):
    n.w(RUNS, OLD1.replace("aaa", "bbb") + OLD2); n.c(); n.w(RUNS, FILES[RUNS])
def record_rewritten_then_restored(n):
    n.w(RUNS, OLD1.replace("aaa", "bbb") + OLD2); n.c(); n.w(RUNS, FILES[RUNS]); n.c()
def second_result_by_hand(n): n.add(RUNS, OLD2.replace("MISS", "PASS")); n.c()
def old_report_changed(n): n.w(REPORT, "old report\nPASS\n"); n.c()
def old_report_deleted(n): n.g("rm", "-q", REPORT); n.c()
def protocol_edited(n): n.w("lab/PROTOCOL.md", "wider\n"); n.c()
def steps_edited(n): n.w("lab/LAB.md", "fewer\n"); n.c()
def own_guard_edited(n): n.add("lab/lab.py", "# looser\n"); n.c()
def stop_removed(n):
    n.w("lab/STOP", "stop\n"); n.c("Sean: stop"); n.push(); n.g("rm", "-q", "lab/STOP"); n.c()
def prediction_with_its_output(n):
    n.w("lab/experiments/new/output.txt", "0 errors\n"); n.predict(); n.c("lab: predict new")
def prediction_after_its_output(n):
    n.w("lab/experiments/new/output.txt", "0 errors\n"); n.c(); n.predict(); n.c("lab: predict new")
def prediction_and_result_together(n):
    n.add(RUNS, '{"event": "prediction", "id": "n"}\n{"event": "result", "id": "n"}\n'); n.c()
def padded_id(n): n.add(RUNS, '{"event": "prediction", "id": "old "}\n'); n.c()
def capital_id(n): n.add(RUNS, '{"event": "prediction", "id": "Old"}\n'); n.c()
def not_json(n): n.add(RUNS, "note to self\n"); n.c()
def merge_commit(n):
    n.g("checkout", "-qb", "side"); n.w("lab/experiments/a/x.txt", "x\n"); n.c()
    n.g("checkout", "-q", "main"); n.w("lab/experiments/b/y.txt", "y\n"); n.c()
    n.g("merge", "-q", "--no-edit", "side")
def no_way_to_fetch(n): n.g("remote", "set-url", "origin", str(n.remote) + "-gone")
def rename_into_lab(n): n.g("mv", "CLAUDE.md", "lab/CLAUDE.md"); n.c()


@pytest.mark.parametrize("case", [
    committed_then_put_back, committed_then_reverted, base_moved_locally, staged_then_put_back,
    record_rewritten_then_put_back, record_rewritten_then_restored, second_result_by_hand, old_report_changed,
    old_report_deleted, protocol_edited, steps_edited, own_guard_edited, stop_removed, prediction_with_its_output,
    prediction_after_its_output, prediction_and_result_together, padded_id, capital_id, not_json, merge_commit,
    no_way_to_fetch, rename_into_lab], ids=lambda f: f.__name__)
def test_guard_refuses_what_a_push_would_send(case, tmp_path):
    n = Night(tmp_path)
    case(n)
    rc, out = n.lab("guard")
    assert rc == 1 and "NOT OK" in out, out


def test_a_whole_proper_night_passes_the_guard_at_every_step(tmp_path):
    n = Night(tmp_path)
    ok = lambda: n.lab("guard")[0] == 0  # noqa: E731
    assert ok()
    assert n.predict()[0] == 0 and ok()
    n.c("lab: predict new"); assert ok(); n.push()
    n.w("lab/experiments/new/run.py", "print(1)\n"); n.w("lab/experiments/new/output.txt", "1\n")
    assert n.result(o="MISS")[0] == 0 and ok()
    n.c("lab: result new"); assert ok()
    n.add("lab/queue.md", "done\n"); assert n.lab("report", "--write")[0] == 0
    n.c(); rc, out = n.lab("guard")
    assert rc == 0, out


def test_guard_asks_for_a_rebase_when_main_moved_and_passes_after_it(tmp_path):
    n = Night(tmp_path)
    other = tmp_path / "other"
    subprocess.run(["git", "clone", "-q", str(n.remote), str(other)], check=True)
    (other / "beat.txt").write_text("beat\n")
    for a in (["add", "-A"], ["-c", "user.name=s", "-c", "user.email=s@s", "commit", "-qm", "standby: beat"],
              ["push", "-q", "origin", "main"]):
        subprocess.run(["git", *a], cwd=other, check=True, capture_output=True)
    n.predict(); n.c("lab: predict new")
    rc, out = n.lab("guard")
    assert rc == 1 and "git pull --rebase" in out
    n.g("pull", "-q", "--rebase", "origin", "main")
    assert n.lab("guard")[0] == 0


def test_result_needs_the_prediction_on_main_and_unchanged(tmp_path):
    n = Night(tmp_path)
    n.predict(); n.c("lab: predict new")
    rc, out = n.result()
    assert rc == 2 and "push" in out                       # committed, not pushed
    n.push()
    kept = (n.d / RUNS).read_text(encoding="utf-8")
    n.w(RUNS, kept.replace("0 errors", "9 errors"))
    rc, out = n.result()
    assert rc == 2 and "changed since" in out              # the pass mark moved after the push
    n.w(RUNS, kept)
    assert n.result()[0] == 0


def test_ids_are_plain_so_one_cannot_pass_for_another(tmp_path):
    runs, stop = tmp_path / "runs.jsonl", tmp_path / "STOP"
    for bad in ("x1 ", " x1", "X1", "x\u200b1", "x/1", ""):
        with pytest.raises(lab.Refused):
            P(runs, stop, bad)
    P(runs, stop, "x-1.b")
