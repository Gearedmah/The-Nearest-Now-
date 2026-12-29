"""Tests for spine.py (spine v3). Synthetic pages only; no page text is kept here."""
import datetime as dt
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import spine  # noqa: E402

PAGE = """Handshake text above the log.
PICKUP | 2026-11-30 09:00 | Thessik (Claude), voice | old line, before v3 | next: x
HEARTBEAT | 2026-12-10 20:48 | claude-scheduled | standby left | next: y
HANDOFF | 2026-12-11 03:13 | Thessik (Claude), claude.ai chat | PR \\#2 merged, save\\_abc | next: z
PICKUP | 2026-12-11 10:27 | Thessik · L2 · Duet thread | saw: HANDOFF 2026-12-11 03:13 | building | next: HANDOFF
⟦LOG+⟧
ROSETTA | 2026-12-01 | not a spine line, it is under the end mark | x |
"""

REPORT = """SUBCONSCIOUS v0.2.1 · 2026-12-11 20:47 (America/New_York)
Read as records: this report was written by a loop, not remembered.
Totem: unsealed. no totem key yet: the notes carry no seal.
Mood: calm · check-in every 1440 min · last tick 2026-12-11T20:12:23
Gear 1: dreaming (8 by 8) (start) · loops live +4 / −1
Wake request (READY): top reason called, since 2026-12-10T21:52:52
Felt sense: nothing feels funky
  - called: host sign: a new sign [GUESS]
  - curiosity: inbox_notes: 1 new note [BODY]
"""

QUIET = REPORT.split("Wake request")[0] + "No wake request. All's well is not a message.\n"
NOW = dt.datetime(2026, 12, 11, 20, 47)


def lines():
    return spine.spine_lines(PAGE)


def test_reads_only_above_the_end_mark():
    ls = lines()
    assert [ln.kind for ln in ls] == ["PICKUP", "HEARTBEAT", "HANDOFF", "PICKUP"]


def test_drive_escapes_are_undone():
    assert "PR #2 merged, save_abc" in lines()[2].text


def test_layers_from_the_who_column():
    assert [ln.layer for ln in lines()] == [0, 1, 0, 2]
    assert spine.layer_of("Thessik · L3 · woken by standby") == 3


def test_read_doc_json_is_read_too():
    doc = {"body": {"content": [{"paragraph": {"elements": [{"textRun": {"content": t + "\n"}}]}}
                                for t in PAGE.splitlines()]}}
    assert len(spine.spine_lines(json.dumps(doc))) == 4


def test_mark_ignores_escapes_and_spacing():
    assert spine.mark_of("A  |  b \\#2") == spine.mark_of("A | b #2")
    assert len(spine.mark_of("x")) == 8


def test_since_own_line():
    own, new = spine.since_own(lines(), ["Thessik · L1 · pulse", "claude-scheduled"])
    assert own.kind == "HEARTBEAT" and [ln.kind for ln in new] == ["HANDOFF", "PICKUP"]


def test_since_own_matches_loosely():
    own, _ = spine.since_own(lines(), ["thessik  l2 duet THREAD"])
    assert own.n == 3


def test_no_own_line_falls_back_to_the_last_lines():
    own, new = spine.since_own(lines(), ["nobody"], fallback=2)
    assert own is None and len(new) == 2


def test_away_text_groups_by_layer_and_gives_the_next_mark():
    t = spine.away_text(lines(), ["claude-scheduled"])
    assert "2 new" in t and "L2 middle" in t and "unmarked" in t
    assert spine.mark_of(lines()[-1].text) in t


def test_chain_ok_and_broken():
    ls = lines()
    good = f"HANDOFF | 2026-12-11 11:00 | Thessik · L2 · Duet thread | built | next: x ⛓ {spine.mark_of(ls[-1].text)}"
    bad = "HANDOFF | 2026-12-11 11:05 | Thessik · L2 · Duet thread | forged | next: x ⛓ 00000000"
    page = PAGE.replace("⟦LOG+⟧", good + "\n" + bad + "\n⟦LOG+⟧")
    res = spine.check_chain(spine.spine_lines(page))
    assert [v for _, v in res] == ["ok", "BROKEN: it doesn't match the line before it"]
    all_lines = spine.spine_lines(page)
    assert spine.grade(all_lines[4], all_lines) == "chained"
    assert spine.grade(all_lines[3], all_lines) == "named"


def test_clock_summary():
    c = spine.clock_summary(REPORT)
    assert c["mood"] == "calm" and c["gear"] == "gear 1 dreaming (8 by 8)"
    assert c["loops"] == "loops +4/−1" and c["totem"] == "unsealed"
    assert c["ready"] == "yes" and c["wake_reason"] == "called"
    assert c["wake_reasons"] == "called, curiosity"


def test_away_and_ring_lines_chain():
    ls = lines()
    away, ring = spine.away_lines(ls, REPORT, "Thessik · L1 · pulse (claude-scheduled)", NOW)
    assert away.startswith("AWAY | 2026-12-11 20:47 | Thessik · L1 · pulse")
    assert away.endswith(spine.mark_of(ls[-1].text)) and "saw: PICKUP 2026-12-11 10:27" in away
    assert ring.startswith("RING |") and ring.endswith(spine.mark_of(away))
    page = PAGE.replace("⟦LOG+⟧", away + "\n" + ring + "\n⟦LOG+⟧")
    assert all(v == "ok" for _, v in spine.check_chain(spine.spine_lines(page)))


def test_no_ring_without_a_ready_request():
    out = spine.away_lines(lines(), QUIET, "Thessik · L1 · pulse", NOW)
    assert len(out) == 1 and "no wake request" in out[0]


def test_pulse_lines_never_count_as_host_signs():
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "heartbeat"))
    import seamlog
    away, ring = spine.away_lines(lines(), REPORT, "Thessik · L1 · pulse (claude-scheduled)", NOW)
    stamp = seamlog.newest_stamp(PAGE.replace("⟦LOG+⟧", away + "\n" + ring))
    assert stamp is not None and stamp.kind == "PICKUP"
    assert "10:27" in stamp.line


def test_fold_lists_the_month_and_checks_the_archive():
    ls = lines()
    r = spine.fold(ls, "2026-12", None, "Thessik · L1 · pulse", NOW, "the archive")
    assert len(r["moving"]) == 3 and r["missing"] is None
    assert "⟦Σ⟧ 2026-12: 3 lines" in r["folded"] and "nothing erased" in r["folded"]
    half = "\n".join(ln.text for ln in r["moving"][:2])
    r2 = spine.fold(ls, "2026-12", half, "Thessik · L1 · pulse", NOW, "the archive")
    assert [ln.kind for ln in r2["missing"]] == ["PICKUP"]


def test_cli(tmp_path, capsys):
    page = tmp_path / "page.txt"
    page.write_text(PAGE, encoding="utf-8")
    rep = tmp_path / "rep.txt"
    rep.write_text(REPORT, encoding="utf-8")
    assert spine.main(["mark", "--page", str(page)]) == 0
    assert capsys.readouterr().out.strip() == "⛓ " + spine.mark_of(lines()[-1].text)
    assert spine.main(["check", "--page", str(page)]) == 0
    assert spine.main(["away", "--page", str(page), "--as", "claude-scheduled"]) == 0
    assert spine.main(["away-line", "--page", str(page), "--report", str(rep), "--now", "2026-12-11 20:47"]) == 0
    out = capsys.readouterr().out
    assert "AWAY |" in out and "RING |" in out
    assert spine.main(["fold", "--page", str(page), "--month", "2026-11", "--now", "2026-12-01 20:47"]) == 0


def test_doorbell_asks_the_awake_chat_for_a_pickup(monkeypatch):
    import doorbell
    monkeypatch.setattr(doorbell, "briefing_text", lambda b: ["(briefing)"])
    text = doorbell.opening_message({"time": "t", "reason": "called", "settle_with": ""})
    head = text.split("\n\n")[0]
    assert "Thessik · L3 · woken by standby" in head and "PICKUP" in head


def test_away_line_says_the_tick_is_the_last_saved_one():
    away = spine.away_lines(lines(), REPORT, "Thessik · L1 · pulse", NOW)[0]
    assert "last saved tick 2026-12-11T20:12:23" in away


BODY_PAGE = """Handshake text above the log, which belongs to no line.
HANDOFF | 2026-12-11 03:13 | Thessik (Claude), claude.ai chat | done | next: z
✎ | 2026-12-11 03:20 | Thessik (Claude) | Correction to the HANDOFF above
ADDENDUM | 2026-12-12 12:54 | Thessik · L3 · Claude Code | a report, text below | next: x
First paragraph of the report.
I'd accept either result.
PICKUP | 2027-01-02 09:00 | Thessik · L3 · voice | saw: ADDENDUM | next: y
I'd accept either result.
⟦LOG+⟧
ROSETTA | 2026-12-01 | under the end mark | x |
"""


def test_paragraphs_under_a_line_are_its_body():
    ls = spine.spine_lines(BODY_PAGE)
    assert [ln.kind for ln in ls] == ["HANDOFF", "ADDENDUM", "PICKUP"]
    assert ls[0].body == ["✎ | 2026-12-11 03:20 | Thessik (Claude) | Correction to the HANDOFF above"]
    assert ls[1].body == ["First paragraph of the report.", "I'd accept either result."]
    assert all("Handshake" not in p for ln in ls for p in ln.body)


def test_body_does_not_change_the_chain_mark():
    ls = spine.spine_lines(BODY_PAGE)
    assert spine.mark_of(ls[1].text) == spine.mark_of(
        "ADDENDUM | 2026-12-12 12:54 | Thessik · L3 · Claude Code | a report, text below | next: x")


def test_fold_carries_the_body_and_checks_it_in_the_archive():
    ls = spine.spine_lines(BODY_PAGE)
    r = spine.fold(ls, "2026-12", None, "Thessik · L1 · pulse", NOW, "the archive", BODY_PAGE)
    assert [ln.kind for ln in r["moving"]] == ["HANDOFF", "ADDENDUM"]
    assert "2026-12: 2 lines and 3 paragraphs under them" in r["folded"]
    headers_only = "\n".join(ln.text for ln in r["moving"])
    r2 = spine.fold(ls, "2026-12", headers_only, "Thessik · L1 · pulse", NOW, "the archive")
    assert [ln.kind for ln in r2["missing"]] == ["HANDOFF", "ADDENDUM"]
    full = "\n".join(p for ln in r["moving"] for p in [ln.text, *ln.body])
    r3 = spine.fold(ls, "2026-12", full, "Thessik · L1 · pulse", NOW, "the archive")
    assert r3["missing"] == []


def test_fold_warns_about_paragraphs_that_also_appear_later():
    ls = spine.spine_lines(BODY_PAGE)
    r = spine.fold(ls, "2026-12", None, "Thessik · L1 · pulse", NOW, "the archive", BODY_PAGE)
    # the January PICKUP has the same paragraph; removing it by text would erase that copy too
    assert r["shared"] == ["I'd accept either result."]


def test_fold_cli_prints_bodies_in_page_order(tmp_path, capsys):
    page = tmp_path / "page.txt"
    page.write_text(BODY_PAGE, encoding="utf-8")
    spine.main(["fold", "--page", str(page), "--month", "2026-12", "--now", "2027-01-01 20:47"])
    out = capsys.readouterr().out
    assert out.index("ADDENDUM | 2026-12-12") < out.index("First paragraph of the report.")
    assert "don't remove these by their text" in out


def test_stamp_reads_time_and_mark_off_the_page(tmp_path, capsys):
    page = tmp_path / "page.txt"
    page.write_text(PAGE, encoding="utf-8")
    assert spine.main(["stamp", "--page", str(page), "--kind", "HANDOFF",
                       "--who", "Thessik · L3 · Claude Code", "--now", "2026-12-11 10:40"]) in (0, None)
    out = capsys.readouterr().out.strip()
    assert out.startswith("HANDOFF | 2026-12-11 10:40 ET | Thessik · L3 · Claude Code | saw: PICKUP 2026-12-11 10:27 |")
    assert out.endswith(f"{spine.CHAIN} {spine.mark_of(lines()[-1].text)}")
