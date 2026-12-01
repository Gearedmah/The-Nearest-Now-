"""UTE-T first test: same seed, same program; changing the seed keeps the old one.

Runs expectations E-1 to E-8 (docs/ledger.md) in fresh temporary stores and
writes results/first_test.json.

    python3 src/first_test.py                 # run everything, write results
    python3 src/first_test.py grow SEED RNG DIR   # one growth in a fresh store (used by E-1)
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))

import grower as G  # noqa: E402
import machine as M  # noqa: E402
from store import GrowthRejected, RewriteRefused, Store  # noqa: E402

PINNED = 20261201
UNPINNED = [PINNED + i for i in range(1, 21)]


def load_seed(name: str) -> dict:
    return json.loads((ROOT / "seeds" / f"{name}.json").read_text())


def grow_in_fresh_store(seed_path: str, rng: int, store_dir: str) -> dict:
    seed = json.loads(Path(seed_path).read_text())
    store = Store(store_dir)
    store.plant(seed, "planted for one growth")
    out = store.grow(G.seed_id(seed), rng)
    return {"seed": G.seed_id(seed), **out}


def grow_in_other_process(seed_name: str, rng: int, store_dir: Path) -> dict:
    cmd = [sys.executable, str(HERE / "first_test.py"), "grow",
           str(ROOT / "seeds" / f"{seed_name}.json"), str(rng), str(store_dir)]
    done = subprocess.run(cmd, capture_output=True, text=True, check=True)
    return json.loads(done.stdout)


def run(workdir: Path) -> dict:
    workdir = Path(workdir)
    v1, v2, bad = load_seed("triangle_v1"), load_seed("triangle_v2"), load_seed("triangle_offbyone")
    s1, s2 = G.seed_id(v1), G.seed_id(v2)
    r: dict = {"grower": G.GROWER, "pinned_rng": PINNED, "seeds": {"v1": s1, "v2": s2, "offbyone": G.seed_id(bad)}}

    # E-1: same seed, same program, in two separate stores and processes
    a = grow_in_other_process("triangle_v1", PINNED, workdir / "e1_store_a")
    b = grow_in_other_process("triangle_v1", PINNED, workdir / "e1_store_b")
    c = grow_in_fresh_store(str(ROOT / "seeds" / "triangle_v1.json"), PINNED, str(workdir / "e1_store_c"))
    r["E-1"] = {
        "fingerprints": [a["program"], b["program"], c["program"]],
        "pass": a["program"] == b["program"] == c["program"] and not a["reused"] and not b["reused"],
    }
    v1_fp = a["program"]

    # Main store for E-2 to E-8
    store = Store(workdir / "main_store")
    counts = [("start", store.counts())]
    c1 = store.plant(v1, "triangle v1")
    counts.append(("planted v1", store.counts()))
    first = store.grow(s1, PINNED)
    counts.append(("grew v1 pinned", store.counts()))

    # E-2: unpinned growth differs; every version passes the seed's tests
    fps, rejected = [], 0
    for rng in UNPINNED:
        try:
            fps.append(store.grow(s1, rng)["program"])
        except GrowthRejected:
            rejected += 1
    counts.append(("grew v1 with 20 other random seeds", store.counts()))
    r["E-2"] = {"distinct": len(set(fps)), "of": len(UNPINNED), "rejected": rejected,
                "pass": len(set(fps)) >= 10 and rejected == 0}

    # E-3: grow once, keep it
    before = store.counts()
    again = store.grow(s1, PINNED)
    after = store.counts()
    r["E-3"] = {"reused": again["reused"], "same_program": again["program"] == first["program"],
                "counts_before": before, "counts_after": after,
                "pass": again["reused"] and again["program"] == first["program"] and before == after}

    # E-4: change the seed; the old one stays
    c2 = store.plant(v2, "triangle v2: output 0 for negative n")
    counts.append(("planted v2", store.counts()))
    grown2 = store.grow(s2, PINNED)
    counts.append(("grew v2 pinned", store.counts()))
    hist = store.history("triangle")
    regrow = grow_in_fresh_store(str(ROOT / "seeds" / "triangle_v1.json"), PINNED, str(workdir / "e4_regrow"))
    monotonic = all(
        all(later[k] >= earlier[k] for k in earlier)
        for (_, earlier), (_, later) in zip(counts, counts[1:])
    )
    r["E-4"] = {
        "history": [{"commit": h["commit"], "seed": h["seed"], "note": h["note"]} for h in hist],
        "v1_seed_unchanged": store.seed(s1) == v1,
        "v1_program_still_kept": store.kept(s1, PINNED) is not None,
        "v1_regrown_fingerprint": regrow["program"],
        "counts": counts,
        "pass": [h["commit"] for h in hist] == [c2, c1]
        and [h["seed"] for h in hist] == [s2, s1]
        and store.seed(s1) == v1
        and store.kept(s1, PINNED) is not None
        and regrow["program"] == v1_fp == first["program"]
        and monotonic,
    }

    # E-5: the change did something
    p1 = G.image_of(store.program(first["program"]))
    p2 = G.image_of(store.program(grown2["program"]))
    out1, out2 = M.run_image(p1, [-3]), M.run_image(p2, [-3])
    r["E-5"] = {"v1_on_-3": out1.status, "v2_on_-3": out2.outputs,
                "pass": out1.status == "step-limit" and out2.ok and out2.outputs == [0]}

    # E-7: a rewrite is refused (before E-6, which damages a copy)
    log_before = store.counts()["log.jsonl"]
    fork = store.put("commit", {"ref": "triangle", "parent": c1, "seed": s2, "note": "rewrite attempt"})
    try:
        store.advance(fork)
        refused = False
    except RewriteRefused:
        refused = True
    r["E-7"] = {"refused": refused, "log_lines_unchanged": store.counts()["log.jsonl"] == log_before,
                "head_still_v2": store.head("triangle") == c2,
                "pass": refused and store.counts()["log.jsonl"] == log_before and store.head("triangle") == c2}

    # E-8: a seed whose body does not do what its tests say is not kept
    store.plant(bad, "off by one, on purpose")
    sb = G.seed_id(bad)
    try:
        store.grow(sb, PINNED)
        bad_kept = True
        report = None
    except GrowthRejected as exc:
        bad_kept = False
        report = exc.report
    rejected_lines = store._read("rejected.jsonl")
    r["E-8"] = {"kept": bad_kept, "failed_cases": [c for c in (report or []) if not c["ok"]],
                "rejection_logged": any(x["seed"] == sb for x in rejected_lines),
                "not_in_grown_index": store.kept(sb, PINNED) is None,
                "pass": not bad_kept and any(x["seed"] == sb for x in rejected_lines) and store.kept(sb, PINNED) is None}

    r["main_store_fsck"] = store.fsck()
    r["main_store_counts"] = store.counts()

    # E-6: tampering is caught (on a copy, so the main store stays sound)
    damaged = workdir / "e6_damaged_copy"
    shutil.copytree(store.root, damaged)
    dstore = Store(damaged)
    path = dstore._path(s1)
    raw = bytearray(path.read_bytes())
    i = raw.index(b"1 + 2")
    raw[i] = ord("2")  # "1 + 2 + ..." becomes "2 + 2 + ..."
    path.write_bytes(bytes(raw))
    try:
        dstore.seed(s1)
        read_refused = False
    except Exception as exc:  # IntegrityError
        read_refused = type(exc).__name__ == "IntegrityError"
    object_problems = dstore.fsck()
    # and a removed middle line of the log breaks the chain
    logpath = damaged / "log.jsonl"
    lines = logpath.read_bytes().splitlines(keepends=True)
    logpath.write_bytes(b"".join(lines[:1] + lines[2:]))
    chain_problems = [p for p in dstore.fsck() if "log.jsonl" in p]
    r["E-6"] = {"read_refused": read_refused, "fsck_after_byte_flip": object_problems,
                "fsck_after_line_removed": chain_problems,
                "pass": read_refused and len(object_problems) == 1 and any("chain broken" in p for p in chain_problems)}

    r["all_pass"] = all(r[k]["pass"] for k in ("E-1", "E-2", "E-3", "E-4", "E-5", "E-6", "E-7", "E-8")) and not r["main_store_fsck"]
    return r


def main(argv: list[str]) -> int:
    if argv[:1] == ["grow"]:
        _, seed_path, rng, store_dir = argv
        print(json.dumps(grow_in_fresh_store(seed_path, int(rng), store_dir)))
        return 0
    with tempfile.TemporaryDirectory() as tmp:
        result = run(Path(tmp))
    (ROOT / "results").mkdir(exist_ok=True)
    out = ROOT / "results" / "first_test.json"
    out.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    for k in ("E-1", "E-2", "E-3", "E-4", "E-5", "E-6", "E-7", "E-8"):
        print(k, "PASS" if result[k]["pass"] else "FAIL")
    print("main store fsck:", result["main_store_fsck"] or "sound")
    print("all pass:", result["all_pass"])
    return 0 if result["all_pass"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
