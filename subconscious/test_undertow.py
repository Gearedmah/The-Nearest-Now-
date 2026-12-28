"""Tests for undertow.py: the UTE second look behind each answer."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

import undertow

ROOT = Path(__file__).resolve().parent.parent


def raw(prompt):
    return json.dumps({"prompt": prompt, "session_id": "x"}).encode()


def test_a_message_gets_the_rules_and_exactly_one_question():
    out = undertow.hook(raw("Why did the clock miss a beat?"))
    assert out.startswith(undertow.RULES)
    assert sum(q in out for _, q, _ in undertow.QUESTIONS) == 1


def test_same_message_same_question_and_all_are_reachable():
    msgs = [f"message {i}" for i in range(700)]
    picks = [undertow.pick(m) for m in msgs]
    assert picks == [undertow.pick(m) for m in msgs]
    counts = [picks.count(i) for i in range(len(undertow.QUESTIONS))]
    assert min(counts) > 60  # about 100 each; none starved


@pytest.mark.parametrize("prompt", [
    "", "   ", "/help", "Pulse: follow heartbeat/WAKE.md", "Run keeper/KEEPER.md now"])
def test_quiet_for_empty_commands_and_scheduled_runs(prompt):
    assert undertow.hook(raw(prompt)) == ""


@pytest.mark.parametrize("bad", [
    b"", b"not json", b"[]", b"{}", b'{"prompt": 5}', b'{"prompt": null}', b"\xff\xfe", b"3"])
def test_broken_input_is_silence_not_an_error(bad):
    assert undertow.hook(bad) == ""


def test_the_guards_are_in_every_note():
    out = undertow.note("anything")
    for guard in ("ordinary way", "never evidence", "drop it", "no reading",
                  "never delays or softens"):
        assert guard in out


def test_it_stays_small():
    longest = max(len(undertow.RULES) + len(q) + len(n) for n, q, _ in undertow.QUESTIONS)
    assert longest < 1600  # read before every answer, so size is a cost


@pytest.mark.skipif(shutil.which("bash") is None, reason="needs a shell")
def test_the_installed_hook_command_works_from_another_folder(tmp_path):
    settings = json.loads((ROOT / ".claude/settings.json").read_text())
    cmd = settings["hooks"]["UserPromptSubmit"][0]["hooks"][0]["command"]
    env = {**os.environ, "CLAUDE_PROJECT_DIR": str(ROOT)}

    def run(env):
        return subprocess.run(["bash", "-c", cmd], input=raw("héllo · why?"),
                              capture_output=True, cwd=tmp_path, env=env)
    ok = run(env)
    assert ok.returncode == 0 and "This time · " in ok.stdout.decode()
    # A clone without the file must not block anyone.
    gone = run({**env, "CLAUDE_PROJECT_DIR": str(tmp_path)})
    assert (gone.returncode, gone.stdout, gone.stderr) == (0, b"", b"")
