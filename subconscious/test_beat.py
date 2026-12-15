"""Tests for beat.py: standby's own signed beat in the record (15 Dec 2026)."""
from __future__ import annotations

import datetime as dt
import json
import shutil
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest

import beat
import standby as sbm
import totem
from hands import Hands
from os_body import OSBody

GIT = shutil.which("git")
needs_git = pytest.mark.skipif(GIT is None, reason="git not installed")
SECRET = bytes(range(32))
NOW = dt.datetime(2026, 12, 15, 14, 0).astimezone()


def git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, check=True).stdout


@pytest.fixture
def remote_and_clone(tmp_path):
    """A bare 'GitHub' and Sean's clone of it, with one commit on main."""
    remote = tmp_path / "remote.git"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(remote)], check=True)
    seed = tmp_path / "seed"
    subprocess.run(["git", "clone", "-q", str(remote), str(seed)], check=True, capture_output=True)
    (seed / "README.md").write_text("hi\n")
    git(seed, "-c", "user.name=t", "-c", "user.email=t@t", "add", ".")
    git(seed, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "seed")
    git(seed, "push", "-q", "origin", "HEAD:main")
    clone = tmp_path / "clone"
    subprocess.run(["git", "clone", "-q", str(remote), str(clone)], check=True, capture_output=True)
    return remote, seed, clone


def fake_sb(tmp_path, **over):
    data = tmp_path / "data"
    data.mkdir(exist_ok=True)
    totem.seal(data, secret=SECRET, sealed=(), by="test", now=NOW)
    sb = SimpleNamespace(
        data=data, ticks=290, last_mood="uneasy",
        gears=SimpleNamespace(gear=1),
        pool=SimpleNamespace(counts=lambda: {"plus": 1, "minus": 3, "held": 0, "dreams": 0}),
        top=SimpleNamespace(pending=None),
        last_body={"cpu_pct": 7.4, "memory_pct": 24.2, "disk_pct": 95.2, "backend": "windows",
                   "notes": ["G-Force.scr is new", r"C:\Users\geare\Documents"]},
        known_programs={"G-Force.scr", "secret-project.exe"},
    )
    for k, v in over.items():
        setattr(sb, k, v)
    return sb


# ---------------------------------------------------------------- what a beat holds
def test_record_holds_only_the_listed_fields(tmp_path):
    rec = beat.record(fake_sb(tmp_path), "every", NOW, "0.2.2")
    assert set(rec) == {"at", "why", "v", "ticks", "gear", "mood", "loops", "wake", "body", "totem"}
    assert rec["body"] == {"busy": 7, "memory": 24, "disk": 95}
    assert rec["totem"]["seals"] == 1 and rec["wake"] is None
    text = json.dumps(rec)
    for private in ("G-Force", "secret-project", "geare", "Documents", "windows"):
        assert private not in text


def test_record_names_a_waiting_wake_request_by_its_reason_word_only(tmp_path):
    sb = fake_sb(tmp_path, top=SimpleNamespace(pending={"top": "crossing", "briefing": {"why": "G-Force.scr"}}))
    rec = beat.record(sb, "ring", NOW, "0.2.2")
    assert rec["wake"] == "crossing" and "G-Force" not in json.dumps(rec)


def test_signed_beat_checks_and_any_change_breaks_it(tmp_path):
    line = beat.sign(beat.record(fake_sb(tmp_path), "first", NOW, "0.2.2"), SECRET)
    assert beat.check_one(line)
    assert line["key"] == totem.key_id(totem.public_key(SECRET))
    for field, value in (("mood", "calm"), ("ticks", 291), ("key", "0" * 12)):
        bad = dict(line, **{field: value})
        assert not beat.check_one(bad)
    other = bytes(range(1, 33))
    swapped = dict(line, pub=totem.public_key(other).hex())  # someone else's key, same name
    assert not beat.check_one(swapped)


def test_due():
    t0 = "2026-12-15T08:00:00"
    assert beat.due(None, dt.datetime(2026, 12, 15, 9), 6, False) == "first"
    assert beat.due(t0, dt.datetime(2026, 12, 15, 13, 59), 6, False) is None
    assert beat.due(t0, dt.datetime(2026, 12, 15, 14, 0), 6, False) == "every"
    assert beat.due(t0, dt.datetime(2026, 12, 15, 9), 6, True) == "ring"


# ---------------------------------------------------------------- committing and pushing
@needs_git
def test_beat_is_pushed_as_the_standby_with_only_its_own_file(remote_and_clone, tmp_path):
    remote, _, clone = remote_and_clone
    (clone / "README.md").write_text("Sean's own unsaved change\n")  # must not be committed
    line = beat.sign(beat.record(fake_sb(tmp_path), "first", NOW, "0.2.2"), SECRET)
    ok, what = beat.commit_and_push(clone, line, git=GIT)
    assert ok and what == "pushed"
    log = git(remote, "log", "-1", "--format=%an|%s", "main")
    assert log.startswith("Nearest Now standby|standby: beat 2026-12-15 14:00 (first)")
    assert git(remote, "show", "--name-only", "--format=", "main").split() == [beat.BEAT_FILE]
    assert "Sean's own unsaved change" in (clone / "README.md").read_text()
    assert beat.read(clone)[-1] == line


@needs_git
def test_main_moved_on_github_rebases_and_pushes(remote_and_clone, tmp_path):
    remote, seed, clone = remote_and_clone
    (seed / "other.md").write_text("pushed by a cloud session\n")
    git(seed, "-c", "user.name=t", "-c", "user.email=t@t", "add", ".")
    git(seed, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "cloud work")
    git(seed, "push", "-q", "origin", "HEAD:main")
    # the clone has an unpushed beat already, so its pull --ff-only can't help
    line1 = beat.sign(beat.record(fake_sb(tmp_path), "first", NOW, "0.2.2"), SECRET)
    ok, _ = beat.commit_and_push(clone, line1, git=GIT, push=False)
    assert ok
    (seed / "more.md").write_text("more cloud work\n")
    git(seed, "-c", "user.name=t", "-c", "user.email=t@t", "add", ".")
    git(seed, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "more")
    git(seed, "push", "-q", "origin", "HEAD:main")
    line2 = beat.sign(beat.record(fake_sb(tmp_path), "every", NOW + dt.timedelta(hours=6), "0.2.2"), SECRET)
    ok, what = beat.commit_and_push(clone, line2, git=GIT)
    assert ok, what
    subjects = git(remote, "log", "--format=%s", "main").splitlines()
    assert subjects[0].startswith("standby: beat") and "more" in subjects and "cloud work" in subjects


@needs_git
def test_push_waits_rather_than_touching_seans_changes(remote_and_clone, tmp_path):
    remote, seed, clone = remote_and_clone
    (seed / "other.md").write_text("cloud\n")
    git(seed, "-c", "user.name=t", "-c", "user.email=t@t", "add", ".")
    git(seed, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "cloud work")
    git(seed, "push", "-q", "origin", "HEAD:main")
    line1 = beat.sign(beat.record(fake_sb(tmp_path), "first", NOW, "0.2.2"), SECRET)
    beat.commit_and_push(clone, line1, git=GIT, push=False)
    (seed / "more.md").write_text("more cloud\n")  # main moves again, after the local beat
    git(seed, "-c", "user.name=t", "-c", "user.email=t@t", "add", ".")
    git(seed, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "more")
    git(seed, "push", "-q", "origin", "HEAD:main")
    (clone / "README.md").write_text("Sean is editing this\n")
    line2 = beat.sign(beat.record(fake_sb(tmp_path), "every", NOW, "0.2.2"), SECRET)
    ok, what = beat.commit_and_push(clone, line2, git=GIT)
    assert not ok and "push waits" in what
    assert (clone / "README.md").read_text() == "Sean is editing this\n"
    assert "README.md" in git(clone, "status", "--porcelain")


def test_no_git_still_writes_the_beat(tmp_path):
    repo = tmp_path / "zip-copy"
    repo.mkdir()
    line = beat.sign(beat.record(fake_sb(tmp_path), "first", NOW, "0.2.2"), SECRET)
    ok, what = beat.commit_and_push(repo, line, git=None) if beat.find_git() is None else \
        beat.commit_and_push(repo, line, git="git")
    assert not ok
    assert beat.read(repo)[-1] == line


def test_a_failing_git_never_raises(tmp_path):
    repo = tmp_path / "clone"
    (repo / ".git").mkdir(parents=True)

    def boom(*a, **k):
        raise subprocess.TimeoutExpired(cmd="git", timeout=60)
    line = beat.sign(beat.record(fake_sb(tmp_path), "first", NOW, "0.2.2"), SECRET)
    ok, what = beat.commit_and_push(repo, line, git="git", runner=boom)
    assert not ok and "not finished" in what


# ---------------------------------------------------------------- reading them
def test_report_checks_every_beat_and_flags_a_forgery(tmp_path):
    repo = tmp_path / "r"
    good = beat.sign(beat.record(fake_sb(tmp_path), "first", NOW, "0.2.2"), SECRET)
    beat.write(repo, good)
    forged = dict(good, mood="calm")
    beat.write(repo, forged)
    out = beat.report(repo, now=NOW + dt.timedelta(hours=2))
    assert "2 in the record, 1 signed and checked, 1 NOT CHECKED" in out
    assert "mood uneasy" in out and "disk 95%" in out
    assert "not that Sean was there" in out
    assert "none in the record" in beat.report(tmp_path / "empty")


def test_standby_commits_are_not_host_signs():
    import body_record
    assert "standby: " in body_record.PULSE_COMMIT_PREFIXES
    wake = (Path(__file__).resolve().parent.parent / "heartbeat" / "WAKE.md").read_text(encoding="utf-8")
    assert "--grep='^standby: '" in wake


# ---------------------------------------------------------------- inside the service
@needs_git
def test_service_beats_on_first_tick_then_waits(remote_and_clone, tmp_path):
    remote, _, clone = remote_and_clone
    m = sbm.FakeMachine()
    cfg = dict(sbm.DEFAULT_CONFIG, beats="push", repo=str(clone))
    sb = sbm.Standby(tmp_path / "home", cfg=cfg, body=OSBody(backend=m, name="made-up", ncpu=m.ncpu),
                     hands=Hands(mode="nudge", priority=sbm.FakePriority(m), self_pid=-1),
                     alive=lambda pid: True, console=None, dry_doorbell=True)
    t = dt.datetime(2026, 12, 15, 9, 0)
    sb.tick(t)
    assert sb.beat_note == "pushed"
    sb.tick(t + dt.timedelta(minutes=5))
    beats = beat.read(clone)
    assert len(beats) == 1 and beats[0]["why"] == "first" and beat.check_one(beats[0])
    assert beats[0]["key"] == totem.key_id(bytes.fromhex(
        (tmp_path / "home" / totem.PUBKEY).read_text().split()[-1]))
    sb.tick(t + dt.timedelta(hours=6, minutes=1))
    assert [b["why"] for b in beat.read(clone)] == ["first", "every"]
    assert "Beats: push" in sb.status(t + dt.timedelta(hours=6, minutes=2))
    assert len(git(remote, "log", "--format=%s", "main").splitlines()) == 3


def test_service_with_beats_off_writes_nothing(tmp_path):
    m = sbm.FakeMachine()
    clone = tmp_path / "clone"
    clone.mkdir()
    cfg = dict(sbm.DEFAULT_CONFIG, repo=str(clone))
    sb = sbm.Standby(tmp_path / "home", cfg=cfg, body=OSBody(backend=m, name="made-up", ncpu=m.ncpu),
                     hands=Hands(mode="nudge", priority=sbm.FakePriority(m), self_pid=-1),
                     alive=lambda pid: True, console=None, dry_doorbell=True)
    sb.tick(dt.datetime(2026, 12, 15, 9, 0))
    assert not (clone / beat.BEAT_FILE).exists()
    assert "Beats: off" in sb.status()


@needs_git
def test_setup_sets_config_and_refuses_a_zip_copy(remote_and_clone, tmp_path):
    _, _, clone = remote_and_clone
    data = tmp_path / "home"
    out = sbm.set_beats(data, "push", repo=clone)
    cfg = json.loads((data / "config.json").read_text())
    assert cfg["beats"] == "push" and cfg["repo"] == str(clone) and out[0].startswith("beats: push")
    zipcopy = tmp_path / "The-Nearest-Now--main"
    zipcopy.mkdir()
    out = sbm.set_beats(data, "push", repo=zipcopy)
    assert "not a git clone" in out[0]
    assert json.loads((data / "config.json").read_text())["repo"] == str(clone)
    sbm.set_beats(data, "off")
    assert json.loads((data / "config.json").read_text())["beats"] == "off"
