import json
from pathlib import Path

import pytest

import grower as G
from store import GrowthRejected, IntegrityError, RewriteRefused, Store

SEEDS = Path(__file__).resolve().parents[1] / "seeds"
V1 = json.loads((SEEDS / "triangle_v1.json").read_text())
V2 = json.loads((SEEDS / "triangle_v2.json").read_text())
BAD = json.loads((SEEDS / "triangle_offbyone.json").read_text())


@pytest.fixture
def store(tmp_path):
    return Store(tmp_path / "s")


def test_put_get_and_idempotent(store):
    a = store.put("note", {"x": 1})
    b = store.put("note", {"x": 1})
    assert a == b and store.get(a) == ("note", {"x": 1})
    assert store.counts()["objects"] == 1


def test_no_erasing_calls_exist():
    names = [n for n in dir(Store) if not n.startswith("__")]
    assert not [n for n in names if any(w in n.lower() for w in ("delete", "remove", "erase", "overwrite", "reset", "drop"))]


def test_changed_object_is_caught(store):
    oid = store.put("note", {"x": 1})
    store._path(oid).write_bytes(b'{"data":{"x":2},"kind":"note"}')
    with pytest.raises(IntegrityError):
        store.get(oid)
    with pytest.raises(IntegrityError):
        store.put("note", {"x": 1})  # the file under that name no longer matches
    assert len(store.fsck()) == 1


def test_plant_and_history(store):
    c1 = store.plant(V1, "v1")
    assert store.plant(V1, "again") == c1  # unchanged seed: no new commit
    assert store.counts()["log.jsonl"] == 1
    c2 = store.plant(V2, "v2")
    hist = store.history("triangle")
    assert [h["commit"] for h in hist] == [c2, c1]
    assert [h["seed"] for h in hist] == [G.seed_id(V2), G.seed_id(V1)]
    assert hist[1]["parent"] is None and hist[0]["parent"] == c1
    assert store.seed(G.seed_id(V1)) == V1
    assert store.fsck() == []


def test_going_back_is_a_new_commit_not_a_rewrite(store):
    c1 = store.plant(V1, "v1")
    c2 = store.plant(V2, "v2")
    c3 = store.plant(V1, "back to v1")
    assert [h["commit"] for h in store.history("triangle")] == [c3, c2, c1]
    assert c3 != c1


def test_rewrite_refused(store):
    c1 = store.plant(V1, "v1")
    store.plant(V2, "v2")
    fork = store.put("commit", {"ref": "triangle", "parent": c1, "seed": G.seed_id(V2), "note": "fork"})
    lines = store.counts()["log.jsonl"]
    with pytest.raises(RewriteRefused):
        store.advance(fork)
    assert store.counts()["log.jsonl"] == lines
    root = store.put("commit", {"ref": "triangle", "parent": None, "seed": G.seed_id(V2), "note": "new root"})
    with pytest.raises(RewriteRefused):
        store.advance(root)


def test_advance_needs_a_commit(store):
    sid = store.put("seed", V1)
    with pytest.raises(ValueError):
        store.advance(sid)


def test_grow_once_keep_it(store):
    store.plant(V1, "v1")
    sid = G.seed_id(V1)
    first = store.grow(sid, 5)
    before = store.counts()
    again = store.grow(sid, 5)
    assert again == {**first, "reused": True} and not first["reused"]
    assert store.counts() == before
    kind, growth = store.get(first["growth"])
    assert kind == "growth" and growth["program"] == first["program"] and growth["rng"] == 5
    assert all(c["ok"] for c in growth["report"])


def test_grow_key_includes_rng(store):
    store.plant(V1, "v1")
    sid = G.seed_id(V1)
    a, b = store.grow(sid, 1), store.grow(sid, 2)
    assert G.program_id(G.grow(V1, 1)) != G.program_id(G.grow(V1, 2))  # traced first: they differ
    assert a["program"] != b["program"] and not b["reused"]


def test_bad_seed_rejected_and_logged(store):
    store.plant(BAD, "bad")
    sid = G.seed_id(BAD)
    objects = store.counts()["objects"]
    with pytest.raises(GrowthRejected) as exc:
        store.grow(sid, 1)
    assert [c["ok"] for c in exc.value.report] == [True, False, False]
    assert store.counts()["objects"] == objects  # nothing kept
    assert store.kept(sid, 1) is None
    rejected = store._read("rejected.jsonl")
    assert len(rejected) == 1 and rejected[0]["seed"] == sid and rejected[0]["rng"] == 1
    with pytest.raises(GrowthRejected):
        store.grow(sid, 1)  # a rejection is not cached as a success
    assert len(store._read("rejected.jsonl")) == 2


def test_log_chain(store):
    store.plant(V1, "v1")
    store.plant(V2, "v2")
    store.plant(BAD, "bad")
    assert store.fsck() == []
    log = store.root / "log.jsonl"
    lines = log.read_bytes().splitlines(keepends=True)
    log.write_bytes(lines[0] + lines[2])
    assert any("line 2: chain broken" in p for p in store.fsck())


def test_edited_log_line_caught(store):
    store.plant(V1, "v1")
    store.plant(V2, "v2")
    log = store.root / "log.jsonl"
    text = log.read_text().splitlines(keepends=True)
    text[0] = text[0].replace('"ref":"triangle"', '"ref":"triangle "')
    log.write_text("".join(text))
    problems = store.fsck()
    assert any("chain broken" in p for p in problems)
    assert any("parent is not the head" in p for p in problems)


def test_reopened_store_sees_everything(tmp_path):
    s = Store(tmp_path / "s")
    c1 = s.plant(V1, "v1")
    g = s.grow(G.seed_id(V1), 3)
    t = Store(tmp_path / "s")
    assert t.head("triangle") == c1
    assert t.grow(G.seed_id(V1), 3) == {**g, "reused": True}
