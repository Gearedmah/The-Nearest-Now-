"""The fold guard (archive review, 13 Dec 2026).

The first archive check compared a set of paragraphs, so an archive with two
entries' paragraphs swapped, entries reordered, paragraphs reversed inside an
entry, or a repeated paragraph copied once all passed it, and the fold said
"Safe to remove". The page was then to be cleared with replaceAllText, which
removes every match, including the same words inside longer paragraphs that
stay. These tests pin the two guards that replace that: an ordered copy check,
and removal by position from read_doc's JSON, pinned to the revision read.

All pages here are made up; nothing from the live page is in this repo.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import spine  # noqa: E402

SPINE = HERE / "spine.py"
WHO = "Thessik · L1 · pulse"
NOW = "2027-01-01 09:00"
END = "⟦LOG+⟧"

A = "HANDOFF | 2026-12-03 09:00 | Thessik · L2 · Duet | built the fold | next: x"
B = "PICKUP | 2026-12-04 09:00 | Thessik · L3 · voice | saw: HANDOFF 2026-12-03 09:00 | next: y"
OLD = "HANDOFF | 2026-11-20 09:00 | Thessik · L2 · Duet | an older month | next: z"
JAN = "PICKUP | 2027-01-02 09:00 | Thessik · L3 · voice | saw: PICKUP 2026-12-04 09:00 | next: w"
HEAD = "Handshake text above the log."
UNDER = "ROSETTA | 2026-12-01 | under the end mark | x |"


def page(*paras: str) -> list[str]:
    return [HEAD, *paras, END, UNDER]


def text(paras: list[str]) -> str:
    return "\n".join(paras) + "\n"


def archive(*paras: str, before=(OLD, "Older body paragraph.")) -> str:
    return text(["ZERO NODE · seam log archive", *before, *paras])


PLAIN = page(A, "A first.", "A second.", B, "B only.", JAN)
SHARED = page(A, "Shared paragraph.", "A second.", B, "Shared paragraph.", JAN)


# --- read_doc's JSON, made up, with real UTF-16 positions --------------------

def u16(s: str) -> int:
    return len(s.encode("utf-16-le")) // 2


def doc(items: list, rev: str = "rev-1", tab: str | None = "t.0", runs: int = 1) -> str:
    """read_doc-shaped JSON. A str is a paragraph; ("table", [[cell paragraphs]]) a table."""
    content: list[dict] = [{"endIndex": 1, "sectionBreak": {}}]
    idx = 1

    def para(t: str) -> dict:
        nonlocal idx
        t = t + "\n"
        cut = len(t) // 2 if runs > 1 else 0           # styled text comes in several runs
        parts = [x for x in (t[:cut], t[cut:]) if x]
        els, at = [], idx
        for x in parts:
            els.append({"startIndex": at, "endIndex": at + u16(x), "textRun": {"content": x}})
            at += u16(x)
        e = {"startIndex": idx, "endIndex": at, "paragraph": {"elements": els}}
        idx = at
        return e

    for it in items:
        if isinstance(it, str):
            content.append(para(it))
        else:
            start = idx
            idx += 1
            rows = []
            for row in it[1]:
                idx += 1
                cells = []
                for cell in row:
                    idx += 1
                    cells.append({"content": [para(p) for p in cell]})
                rows.append({"tableCells": cells})
            content.append({"startIndex": start, "endIndex": idx, "table": {"tableRows": rows}})
    body = {"content": content}
    d = {"documentId": "doc-1", "revisionId": rev}
    if tab:
        d["tabs"] = [{"tabProperties": {"tabId": tab}, "documentTab": {"body": body}}]
    else:
        d["body"] = body
    return json.dumps({"content": d}, ensure_ascii=False)


def apply(doc_json: str, batch: dict) -> str:
    """What Docs would leave, as text, after the batch; raises where Docs would refuse
    or where a deletion would cut into a paragraph or a table."""
    d = json.loads(doc_json)["content"]
    assert batch["writeControl"]["requiredRevisionId"] == d["revisionId"], "stale revision: Docs refuses"
    content = (d["tabs"][0]["documentTab"]["body"] if "tabs" in d else d["body"])["content"]
    units: list = [None]                    # position 0 is the section break
    starts, ends = set(), set()
    for e in content[1:]:
        if "paragraph" in e:
            t = "".join(r.get("textRun", {}).get("content", "") for r in e["paragraph"]["elements"])
            assert u16(t) == e["endIndex"] - e["startIndex"]
            b = t.encode("utf-16-le")
            units += [b[i:i + 2] for i in range(0, len(b), 2)]
            starts.add(e["startIndex"])
            ends.add(e["endIndex"])
        else:
            units += ["TABLE"] * (e["endIndex"] - e["startIndex"])
    folded_once = False
    last = None
    for req in batch["requests"]:
        if "deleteContentRange" in req:
            r = req["deleteContentRange"]["range"]
            s, e = r["startIndex"], r["endIndex"]
            assert last is None or e <= last, "deletes must run from the end backwards"
            assert s in starts and e in ends, "a deletion would cut into a paragraph"
            assert "TABLE" not in units[s:e], "a deletion would cut into a table"
            del units[s:e]
            last = s
        else:
            rep = req["replaceAllText"]
            s = b"".join(u for u in units if isinstance(u, bytes)).decode("utf-16-le")
            assert s.count(rep["containsText"]["text"]) == 1
            folded_once = True
            units = [None] + [c for c in _units(s.replace(rep["containsText"]["text"], rep["replaceText"]))]
    assert folded_once
    return b"".join(u for u in units if isinstance(u, bytes)).decode("utf-16-le")


def _units(s: str) -> list[bytes]:
    b = s.encode("utf-16-le")
    return [b[i:i + 2] for i in range(0, len(b), 2)]


# --- the CLI, as the pulse runs it -------------------------------------------

def run_fold(tmp_path, page_raw: str, archive_raw: str | None, *extra):
    p = tmp_path / "page.txt"
    p.write_text(page_raw, encoding="utf-8")
    args = [sys.executable, "-I", "-B", str(SPINE), "fold", "--page", str(p), "--month", "2026-12", "--now", NOW]
    if archive_raw is not None:
        a = tmp_path / "archive.txt"
        a.write_text(archive_raw, encoding="utf-8")
        args += ["--archive", str(a)]
    return subprocess.run(args + list(extra), capture_output=True, text=True)


# name: (page, archive, exit code wanted). The first six are the review's cases.
CASES = {
    "exact_copy": (PLAIN, archive(A, "A first.", "A second.", B, "B only."), 0),
    "one_paragraph_missing": (PLAIN, archive(A, "A first.", B, "B only."), 1),
    "entries_exchange_paragraphs": (PLAIN, archive(A, "B only.", B, "A first.", "A second."), 1),
    "shared_paragraph_copied_once": (SHARED, archive(A, "Shared paragraph.", "A second.", B), 1),
    "entry_order_reversed": (PLAIN, archive(B, "B only.", A, "A first.", "A second."), 1),
    "two_paragraphs_reversed": (PLAIN, archive(A, "A second.", "A first.", B, "B only."), 1),
    # more found while fixing it
    "last_paragraph_cut_short": (PLAIN, archive(A, "A first.", "A second.", B, "B on"), 1),
    "append_stopped_halfway": (PLAIN, archive(A, "A first."), 1),
    "extra_paragraph_inside_copy": (PLAIN, archive(A, "A first.", "Visitor.", "A second.", B, "B only."), 1),
    "paragraph_changed": (PLAIN, archive(A, "A first.", "A second!", B, "B only."), 1),
    "header_changed": (PLAIN, archive(A.replace("09:00", "09:01"), "A first.", "A second.", B, "B only."), 1),
    "repeated_paragraph_copied_twice": (SHARED, archive(A, "Shared paragraph.", "A second.", B,
                                                        "Shared paragraph."), 0),
    "drive_escapes_read_back": (page(A, "A first \\#1.", B, "B only.", JAN),
                                archive(A, "A first #1.", B, "B only."), 0),
    "empty_archive": (PLAIN, "", 1),
}


@pytest.mark.parametrize("name", list(CASES))
def test_archive_check_cases(name, tmp_path):
    pg, arch, want = CASES[name]
    r = run_fold(tmp_path, text(pg), arch)
    assert r.returncode == want, r.stdout + r.stderr
    if want == 0:
        assert "Archive copy verified" in r.stdout and "NOT SAFE" not in r.stdout
    else:
        assert "NOT SAFE to remove" in r.stdout
    # without a removal plan, nothing ever says it is safe to remove
    assert "Safe to remove" not in r.stdout


def test_the_reviews_minimal_case(tmp_path):
    pg = ["ADDENDUM | 2026-12-01 09:00 | Sample A | first", "Green.",
          "ADDENDUM | 2026-12-02 09:00 | Sample B | second", "Green.", END]
    r = run_fold(tmp_path, text(pg), text(pg[:3]))
    assert r.returncode == 1 and "NOT SAFE" in r.stdout and "fewer times" in r.stdout


def test_the_loose_view_alone_would_have_passed_the_reorders():
    for name in ("entries_exchange_paragraphs", "entry_order_reversed", "two_paragraphs_reversed",
                 "shared_paragraph_copied_once"):
        pg, arch, _ = CASES[name]
        r = spine.fold(spine.spine_lines(text(pg)), "2026-12", arch, WHO, spine.dt.datetime(2027, 1, 1), "x")
        assert r["missing"] == [] and r["verified"] is False and r["problems"], name


def test_a_copy_anywhere_in_the_archive_counts_and_a_second_append_is_harmless():
    twice = archive(A, "A first.", "A second.", B, "B only.", A, "A first.", "A second.", B, "B only.")
    r = spine.fold(spine.spine_lines(text(PLAIN)), "2026-12", twice, WHO, spine.dt.datetime(2027, 1, 1), "x")
    assert r["verified"] is True


def test_a_month_with_nothing_to_move_is_verified_trivially():
    r = spine.fold(spine.spine_lines(text(PLAIN)), "2026-10", archive(), WHO, spine.dt.datetime(2027, 1, 1), "x")
    assert r["moving"] == [] and r["verified"] is True


# --- removal by position -------------------------------------------------------

SHORT = "Done."
TRAP = page(
    f"Handshake line two: {SHORT} is also said here, inside a longer paragraph that stays.",
    A, SHORT, "A second.",
    JAN, f"The January text says {SHORT} inside itself.", SHORT,
    B, "B only. \U0001F980 (a crab outside the BMP, two UTF-16 units)",
)
TRAP_ARCHIVE = archive(A, SHORT, "A second.", B, "B only. \U0001F980 (a crab outside the BMP, two UTF-16 units)")


def plan_for(items, arch, tmp_path, **kw):
    dj = doc(items, **kw)
    out = tmp_path / "plan.json"
    r = run_fold(tmp_path, dj, arch, "--plan-removal", str(out))
    return dj, r, out


def test_removal_by_position_leaves_the_same_words_elsewhere(tmp_path):
    dj, r, out = plan_for(TRAP, TRAP_ARCHIVE, tmp_path)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "Safe to remove from the page, by position only" in r.stdout
    batch = json.loads(out.read_text(encoding="utf-8"))
    assert batch["writeControl"] == {"requiredRevisionId": "rev-1"} and batch["documentId"] == "doc-1"
    assert all("replaceAllText" not in q or q["replaceAllText"]["containsText"]["text"] == END
               for q in batch["requests"])            # never by text, except the end mark itself
    after = apply(dj, batch).split("\n")
    # the December blocks are gone, the FOLDED line sits above the end mark
    assert A not in after and B not in after and "A second." not in after
    assert after[-4].startswith("FOLDED | 2027-01-01 09:00") and after[-3] == END and after[-2] == UNDER
    # everything else is exactly as it was, in order: the handshake, January, under the mark
    kept = [p for p in TRAP if p not in (A, "A second.", B) and not p.startswith("B only.")]
    kept.remove(SHORT)                                 # December's own copy of "Done." went
    assert [p for p in after if p and not p.startswith("FOLDED |")] == kept
    assert f"The January text says {SHORT} inside itself." in after and after.count(SHORT) == 1


def test_what_replaceAllText_would_have_done_to_the_same_page():
    """The old WAKE.md step, for the record: removing "Done." by its text also cuts it
    out of the handshake and the January paragraph, which stay mangled."""
    s = text(TRAP).replace(SHORT, "")
    assert "Handshake line two:  is also said here" in s and "The January text says  inside" in s


def test_blocks_apart_from_each_other_are_both_removed(tmp_path):
    dj, r, out = plan_for(page(A, "A first.", JAN, "Jan body.", B, "B only."),
                          archive(A, "A first.", B, "B only."), tmp_path)
    assert r.returncode == 0, r.stdout
    after = [p for p in apply(dj, json.loads(out.read_text(encoding="utf-8"))).split("\n") if p]
    assert after[:3] == [HEAD, JAN, "Jan body."] and A not in after and B not in after


def test_no_plan_when_the_copy_is_wrong(tmp_path):
    for name in ("entries_exchange_paragraphs", "two_paragraphs_reversed", "last_paragraph_cut_short"):
        pg, arch, _ = CASES[name]
        dj, r, out = plan_for(pg, arch, tmp_path)
        assert r.returncode == 1 and not out.exists() and "Safe to remove" not in r.stdout, name


def test_no_plan_from_a_text_export(tmp_path):
    out = tmp_path / "plan.json"
    r = run_fold(tmp_path, text(PLAIN), CASES["exact_copy"][1], "--plan-removal", str(out))
    assert r.returncode == 1 and not out.exists() and "read_doc's JSON" in r.stdout


def test_no_plan_without_an_archive(tmp_path):
    out = tmp_path / "plan.json"
    r = run_fold(tmp_path, doc(PLAIN), None, "--plan-removal", str(out))
    assert r.returncode == 1 and not out.exists()


def test_no_plan_without_a_revision(tmp_path):
    dj = json.loads(doc(PLAIN))
    del dj["content"]["revisionId"]
    out = tmp_path / "plan.json"
    r = run_fold(tmp_path, json.dumps(dj), CASES["exact_copy"][1], "--plan-removal", str(out))
    assert r.returncode == 1 and not out.exists() and "revisionId" in r.stdout


def test_no_plan_when_a_table_sits_inside_a_block(tmp_path):
    items = page(A, "A first.", ("table", [[["cell text"]]]), "A second.", B, "B only.", JAN)
    arch = archive(A, "A first.", "cell text", "A second.", B, "B only.")
    dj, r, out = plan_for(items, arch, tmp_path)
    assert r.returncode == 1 and not out.exists() and "table" in r.stdout


def test_no_plan_when_the_end_mark_appears_twice(tmp_path):
    items = [HEAD, A, "A first.", f"a paragraph that quotes {END}", B, "B only.", END, UNDER]
    # the log stops at the first mark, so the copy itself checks out; the plan still refuses
    dj, r, out = plan_for(items, archive(A, "A first.", "a paragraph that quotes"), tmp_path)
    assert "Archive copy verified" in r.stdout
    assert r.returncode == 1 and not out.exists() and "end mark appears 2 times" in r.stdout


def test_no_plan_when_two_lines_share_one_docs_paragraph(tmp_path):
    """A literal backslash-n inside one Docs paragraph reads as two lines; deleting
    that paragraph would take January's line with December's."""
    items = [HEAD, A, "A first.\\n" + JAN, "Jan body.", END, UNDER]
    dj, r, out = plan_for(items, archive(A, "A first."), tmp_path)
    assert r.returncode == 1 and not out.exists(), r.stdout


def test_no_plan_when_the_block_runs_into_the_end_mark(tmp_path):
    items = [HEAD, A, "A first. " + END, UNDER]
    dj, r, out = plan_for(items, archive(A, "A first."), tmp_path)
    assert r.returncode == 1 and not out.exists(), r.stdout


def test_a_page_changed_after_the_read_is_refused_by_docs():
    batch = spine.removal_plan(doc(PLAIN, rev="rev-1"), spine.spine_lines(doc(PLAIN)),
                               "FOLDED | x | y | z")
    with pytest.raises(AssertionError, match="stale revision"):
        apply(doc(PLAIN, rev="rev-2"), batch)


def test_a_month_with_nothing_to_move_only_adds_the_folded_line(tmp_path):
    dj = doc(PLAIN)
    out = tmp_path / "plan.json"
    p = tmp_path / "page.json"
    p.write_text(dj, encoding="utf-8")
    a = tmp_path / "a.txt"
    a.write_text(archive(), encoding="utf-8")
    assert spine.main(["fold", "--page", str(p), "--month", "2026-10", "--now", NOW,
                       "--archive", str(a), "--plan-removal", str(out)]) == 0
    batch = json.loads(out.read_text(encoding="utf-8"))
    assert [list(q) for q in batch["requests"]] == [["replaceAllText"]]
    assert "FOLDED | 2027-01-01 09:00" in apply(dj, batch)


def test_a_document_without_tabs_works_too(tmp_path):
    dj, r, out = plan_for(PLAIN, CASES["exact_copy"][1], tmp_path, tab=None)
    assert r.returncode == 0, r.stdout
    batch = json.loads(out.read_text(encoding="utf-8"))
    assert all("tabId" not in q["deleteContentRange"]["range"] for q in batch["requests"]
               if "deleteContentRange" in q)
    assert A not in apply(dj, batch)


def test_tab_ids_are_carried_into_the_ranges(tmp_path):
    dj, r, out = plan_for(PLAIN, CASES["exact_copy"][1], tmp_path)
    batch = json.loads(out.read_text(encoding="utf-8"))
    dels = [q["deleteContentRange"]["range"] for q in batch["requests"] if "deleteContentRange" in q]
    assert len(dels) == 2 and all(d["tabId"] == "t.0" for d in dels)
    assert dels[0]["startIndex"] > dels[1]["startIndex"]       # from the end backwards
    assert batch["requests"][-1]["replaceAllText"]["tabsCriteria"] == {"tabIds": ["t.0"]}


def test_paragraphs_in_several_styled_runs(tmp_path):
    dj, r, out = plan_for(TRAP, TRAP_ARCHIVE, tmp_path, runs=2)
    assert r.returncode == 0, r.stdout
    after = apply(dj, json.loads(out.read_text(encoding="utf-8")))
    assert A not in after and f"The January text says {SHORT} inside itself." in after


# --- older months first (the Keeper's catch, 30 Dec 2026) ----------------------
# The fold took only "last month", so a month from before the fold existed, or one
# whose fold was refused, would have stayed on the page for good while the FOLDED
# line said anything older was in the archive.

def test_months_lists_every_past_month_oldest_first(tmp_path, capsys):
    p = tmp_path / "page.txt"
    p.write_text(text(page(OLD, A, B, JAN)), encoding="utf-8")
    assert spine.main(["months", "--page", str(p), "--now", "2027-01-15 20:47"]) == 0
    assert capsys.readouterr().out.split() == ["2026-11", "2026-12"]
    assert spine.main(["months", "--page", str(p), "--now", "2027-02-01 20:47"]) == 0
    assert capsys.readouterr().out.split() == ["2026-11", "2026-12", "2027-01"]


def test_months_prints_nothing_when_only_this_month_is_left(tmp_path, capsys):
    p = tmp_path / "page.txt"
    p.write_text(text(page(JAN)), encoding="utf-8")
    assert spine.main(["months", "--page", str(p), "--now", "2027-01-15 20:47"]) == 0
    assert capsys.readouterr().out == ""


def test_a_month_is_not_removed_while_an_older_one_is_on_the_page(tmp_path):
    out = tmp_path / "plan.json"
    dj = doc(page(OLD, A, "A first.", B, JAN))
    r = run_fold(tmp_path, dj, archive(A, "A first.", B), "--plan-removal", str(out))
    assert r.returncode == 1 and "NOT SAFE" in r.stdout and "2026-11" in r.stdout
    assert not out.exists()


def test_a_whole_copy_of_the_page_serves_as_the_archive_for_every_month(tmp_path):
    # a quote and a backslash: in JSON both are written with a backslash in front, and
    # until 1 Jan 2027 the archive reader took that off before reading the JSON, so an
    # archive saved as read_doc's JSON never matched
    paras = page(OLD, "Older \"quoted\" body, and a \\_.", A, "A first.", B, "B only.", JAN)
    copied = doc(["ARCHIVE COPY"] + [p.replace(END, "⟦ LOG CLOSED ⟧") for p in paras], rev="copy")
    cur, out = doc(paras), tmp_path / "plan.json"
    for month in ("2026-11", "2026-12"):
        pg, ar = tmp_path / "page.json", tmp_path / "archive.json"
        pg.write_text(cur, encoding="utf-8")
        ar.write_text(copied, encoding="utf-8")
        assert spine.main(["fold", "--page", str(pg), "--month", month, "--now", NOW, "--archive", str(ar),
                           "--archive-name", "the copy", "--plan-removal", str(out)]) == 0
        cur = doc(apply(cur, json.loads(out.read_text(encoding="utf-8"))).rstrip("\n").split("\n"), rev=month)
    left = spine.page_text(cur).split("\n")
    assert left[:2] == [HEAD, JAN] and left[4] == END
    assert all(x.startswith("FOLDED |") and "moved to the copy" in x for x in left[2:4])
