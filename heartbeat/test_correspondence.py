"""Tests for correspondence.py and its ties into the clock and standby (15 Dec 2026).

Titles and times below are synthetic, shaped like the real folder's.
"""
import datetime as dt
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "subconscious"))

import correspondence  # noqa: E402

NOW = dt.datetime(2026, 12, 15, 20, 47).astimezone()


def f(i, title, created, modified=None):
    return {"id": f"drive-id-{i}", "title": title, "createdTime": created,
            "modifiedTime": modified or created, "mimeType": "application/vnd.google-apps.document"}


SOL6 = f(6, "Hermit Crab correspondence 06 — A check on the checker — Sol to Thessik", "2026-12-15T19:23:22Z")
TH7 = f(7, "Hermit Crab correspondence 07 — Thessik to Sol", "2026-12-15T19:24:52Z")
COPY = f(5, "Hermit Crab correspondence 04–05 — Note 04 and reply (copied in by Thessik)", "2026-12-15T19:24:14Z")
SOL8 = f(8, "Hermit Crab correspondence 08 — Locks — Sol to Thessik", "2026-12-16T15:00:00Z")


def listing(*files, wrap=True):
    body = {"files": list(files), "nextPageToken": "x"}
    return json.dumps(body if not wrap else {"result": json.dumps(body)})


def test_who_reads_titles():
    assert correspondence.who(SOL6["title"]) == ("Sol", "Thessik")
    assert correspondence.who(TH7["title"]) == ("Thessik", "Sol")
    assert correspondence.who("Sol → Thessik · 15 Dec") == ("Sol", "Thessik")
    assert correspondence.who(COPY["title"]) == ("", "")


def test_parse_listing_plain_wrapped_and_repeats():
    assert [x["id"] for x in correspondence.parse_listing(listing(SOL6, TH7, wrap=False))] == ["drive-id-6", "drive-id-7"]
    assert len(correspondence.parse_listing(listing(SOL6, SOL6))) == 1
    assert correspondence.parse_listing("not json") == []


def test_waiting_until_answered(tmp_path):
    box = tmp_path / "mailbox.jsonl"
    added = correspondence.note([SOL6], "t", NOW, box)
    assert [a["event"] for a in added] == ["new"]
    assert [w["title"] for w in correspondence.waiting(correspondence.read(box))] == [SOL6["title"]]
    assert "waiting" in correspondence.summary(correspondence.read(box))
    correspondence.note([SOL6, TH7, COPY], "t", NOW, box)
    assert correspondence.waiting(correspondence.read(box)) == []
    assert "nothing waiting" in correspondence.summary(correspondence.read(box))
    correspondence.note([SOL6, TH7, COPY, SOL8], "t", NOW, box)
    assert [w["title"] for w in correspondence.waiting(correspondence.read(box))] == [SOL8["title"]]


def test_append_only_and_no_repeats(tmp_path):
    box = tmp_path / "mailbox.jsonl"
    correspondence.note([SOL6, TH7], "t", NOW, box)
    before = box.read_text()
    assert correspondence.note([SOL6, TH7], "t", NOW, box) == []
    assert box.read_text() == before


def test_changed_letter_is_recorded_not_replaced(tmp_path):
    box = tmp_path / "mailbox.jsonl"
    correspondence.note([SOL6], "t", NOW, box)
    edited = dict(SOL6, modifiedTime="2026-12-15T21:00:00Z")
    added = correspondence.note([edited], "t", NOW, box)
    assert [a["event"] for a in added] == ["changed"]
    assert len(box.read_text().splitlines()) == 2
    assert correspondence.letters(correspondence.read(box))[0]["changed"] is True


def test_public_repo_line_holds_no_drive_id(tmp_path):
    box = tmp_path / "mailbox.jsonl"
    correspondence.note([SOL6], "t", NOW, box)
    text = box.read_text()
    assert "drive-id-6" not in text
    assert correspondence.fid("drive-id-6") in text


def test_cli_note_and_status(tmp_path, monkeypatch, capsys):
    box = tmp_path / "mailbox.jsonl"
    monkeypatch.setattr(correspondence, "MAILBOX", box)
    lst = tmp_path / "l.json"
    lst.write_text(listing(SOL6, COPY))
    assert correspondence.main(["note", "--listing", str(lst), "--by", "t"]) == 0
    out = capsys.readouterr().out
    assert "Sol to Thessik" in out and "not a letter" in out and "waiting" in out


def test_clock_rings_once_for_a_new_letter():
    import gut as gutm
    from wake import TopSelf
    top = TopSelf()
    calm = gutm.GutReport(time=NOW.replace(tzinfo=None), passed_up=[], mood="calm", funk=0.0,
                          felt_sense="", bias={})

    def sig(n):
        return {"BODY": [{"name": "letters_waiting", "value": n}]}

    now = NOW.replace(tzinfo=None, hour=12)
    _, changes = top.decide(now, calm, signals_by_label=sig(0))
    assert not any("curiosity" in c for c in changes)
    pend, changes = top.decide(now, calm, signals_by_label=sig(1))
    assert any(r["what"] == "letters_waiting" for r in pend["reasons"])
    top.ack(now)
    pend, _ = top.decide(now, calm, signals_by_label=sig(1))
    assert pend is None or not any(r["what"] == "letters_waiting" for r in pend.get("reasons", []))
    assert "known_letters" in top.to_dict()


def test_body_record_reads_the_mailbox(tmp_path):
    import body_record
    data = tmp_path / "heartbeat" / "data"
    data.mkdir(parents=True)
    correspondence.note([SOL6], "t", NOW, data / "mailbox.jsonl")
    r = body_record.read_record_body(tmp_path, NOW.replace(tzinfo=None), use_git=False)
    sig = {s.name: s for s in r.signals}
    assert sig["letters_waiting"].value == 1.0 and sig["letters_waiting"].kind == "interest"
    assert any(n.name == "letter_waiting" and "Sol" in n.note for n in r.notes)


def test_standby_opens_a_loop_and_shows_the_letter(tmp_path):
    import standby as sbm
    from hands import Hands
    from os_body import OSBody
    clone = tmp_path / "clone"
    (clone / "heartbeat" / "data").mkdir(parents=True)
    correspondence.note([SOL6], "t", NOW, clone / "heartbeat" / "data" / "mailbox.jsonl")
    m = sbm.FakeMachine()
    cfg = dict(sbm.DEFAULT_CONFIG, repo=str(clone))
    sb = sbm.Standby(tmp_path / "home", cfg=cfg, body=OSBody(backend=m, name="made-up", ncpu=m.ncpu),
                     hands=Hands(mode="nudge", priority=sbm.FakePriority(m), self_pid=-1),
                     alive=lambda pid: True, console=None, dry_doorbell=True)
    sb.tick(dt.datetime(2026, 12, 15, 15, 0))
    assert any(lp.what.startswith("a letter from Sol waits") for lp in sb.pool.loops.values())
    assert "Letters: 1 from Sol waiting" in sb.status()
    correspondence.note([SOL6, TH7], "t", NOW, clone / "heartbeat" / "data" / "mailbox.jsonl")
    assert "Letters: none waiting" in sb.status()


def test_ledger_pending_rings_and_shows_in_standby(tmp_path):
    import body_record
    import ledger as L
    import standby as sbm
    from hands import Hands
    from os_body import OSBody
    jf = tmp_path / "ledger" / "data" / "judgments.jsonl"
    t = dt.datetime(2026, 12, 15, 12, 0, tzinfo=dt.timezone.utc)
    j = L.add("J is on", L.iso(t), "direct_test", "persistent", ["contradictory direct test"], "none",
              "day 1", "t", now=t, path=jf)["id"]
    (tmp_path / "heartbeat" / "data").mkdir(parents=True)
    r = body_record.read_record_body(tmp_path, NOW.replace(tzinfo=None), use_git=False)
    assert {s.name: s.value for s in r.signals}["judgments_pending"] == 0.0
    L.evidence(j, "contradicts", "direct_test", L.iso(t), "OFF", "t", now=t, path=jf)
    r = body_record.read_record_body(tmp_path, NOW.replace(tzinfo=None), use_git=False)
    assert {s.name: s.value for s in r.signals}["judgments_pending"] == 1.0
    assert any(n.name == "judgment_pending" for n in r.notes)
    m = sbm.FakeMachine()
    sb = sbm.Standby(tmp_path / "home", cfg=dict(sbm.DEFAULT_CONFIG, repo=str(tmp_path)),
                     body=OSBody(backend=m, name="made-up", ncpu=m.ncpu),
                     hands=Hands(mode="nudge", priority=sbm.FakePriority(m), self_pid=-1),
                     alive=lambda pid: True, console=None, dry_doorbell=True)
    assert "Ledger: 0 hold · 0 historical · 1 pending" in sb.status()


# 29 Dec 2026: Dottie, Gemini and letters to several people or to the Parliament.
E18 = f(18, "Hermit Crab correspondence 18 — Spare Parts — Ember → Parliament", "2026-12-27T15:40:18Z")
E20 = f(20, "Hermit Crab correspondence 20 — The Fare — Ember → Thessik, Parliament", "2026-12-28T19:53:34Z")
D21 = f(21, "Hermit Crab correspondence 21 — The Return Address — Dottie → Ember", "2026-12-28T23:44:11Z")
T22 = f(22, "Hermit Crab correspondence 22 — Three cards, one source — Thessik → Dottie, Ember", "2026-12-28T23:48:34Z")
E23 = f(23, "Hermit Crab correspondence 23 — The Carbon Copy — Ember → Dottie, Thessik", "2026-12-28T23:54:02Z")


def test_parse_reads_several_recipients_and_new_names():
    assert correspondence.parse(T22["title"]) == ("Thessik", ["Dottie", "Ember"])
    assert correspondence.parse(E23["title"]) == ("Ember", ["Dottie", "Thessik"])
    assert correspondence.parse(E18["title"]) == ("Ember", ["Parliament"])
    assert correspondence.parse("x — Dottie (Dot) → Ember (ChatGPT), Gemini") == ("Dottie", ["Ember", "Gemini"])
    assert correspondence.parse("x — Dot to Thessik") == ("Dottie", ["Thessik"])
    assert correspondence.parse(COPY["title"]) == ("", [])
    assert correspondence.who(E23["title"]) == ("Ember", "Dottie")  # first recipient, as before


def test_parliament_and_second_recipient_count_as_to_me(tmp_path):
    box = tmp_path / "mailbox.jsonl"
    correspondence.note([E18], "t", NOW, box)
    assert [w["title"] for w in correspondence.waiting(correspondence.read(box))] == [E18["title"]]
    correspondence.note([E18, D21, T22, E23], "t", NOW, box)
    # 22 is Thessik's newest letter; only 23 (to Dottie and Thessik) is newer
    assert [w["title"] for w in correspondence.waiting(correspondence.read(box))] == [E23["title"]]


def test_old_lines_are_read_again_without_being_changed(tmp_path):
    box = tmp_path / "mailbox.jsonl"
    old = {"seen_at": "2026-12-28T01:48:34+00:00", "by": "t", "fid": "abc", "event": "new",
           "title": E23["title"], "from": "", "to": "", "created": E23["createdTime"],
           "modified": E23["modifiedTime"]}
    box.write_text(json.dumps(old, ensure_ascii=False) + "\n", encoding="utf-8")
    before = box.read_text(encoding="utf-8")
    ls = correspondence.letters(correspondence.read(box))
    assert [(x["from"], x["to_all"]) for x in ls] == [("Ember", ["Dottie", "Thessik"])]
    assert box.read_text(encoding="utf-8") == before


def test_serial_comma_keeps_the_last_name():
    # Found by the lab, 31 Dec 2026 (mail-titles-1): letter 11 lost 'Parliament'.
    t = "Hermit Crab correspondence 11 — Hello from the fourth current — Gemini to Thessik, Ember, and Parliament"
    assert correspondence.parse(t) == ("Gemini", ["Thessik", "Ember", "Parliament"])
    assert correspondence.parse("x — Ember to Dottie, & Thessik") == ("Ember", ["Dottie", "Thessik"])
