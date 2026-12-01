"""The store: a small GitHub-type program where nothing is erased.

On disk:
    objects/ab/abcdef...   write-once objects, named by the SHA-256 of their bytes
    log.jsonl              append-only: every move of a seed's head
    grown.jsonl            append-only: kept programs, by (seed, grower, random seed)
    rejected.jsonl         append-only: growths that failed their seed's tests

Every log line carries the SHA-256 of the line before it, so a changed or
removed line in the middle breaks the chain. (Removing the last line cannot
be seen from inside the store; that needs an outside anchor.)

There is no call that deletes or changes an object, and no mutable branch
file: a seed's head is the last line for its name in log.jsonl. A new commit
must name the current head as its parent, or it is refused.
"""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

import grower as G
from canon import canonical, object_bytes


class IntegrityError(Exception):
    pass


class RewriteRefused(Exception):
    pass


class GrowthRejected(Exception):
    def __init__(self, report):
        super().__init__("grown program failed its seed's tests")
        self.report = report


LOGS = ("log.jsonl", "grown.jsonl", "rejected.jsonl")


class Store:
    def __init__(self, root):
        self.root = Path(root)
        (self.root / "objects").mkdir(parents=True, exist_ok=True)
        for name in LOGS:
            (self.root / name).touch(exist_ok=True)

    # ---- objects -------------------------------------------------------
    def _path(self, oid: str) -> Path:
        return self.root / "objects" / oid[:2] / oid

    def put(self, kind: str, data) -> str:
        raw = object_bytes(kind, data)
        oid = hashlib.sha256(raw).hexdigest()
        path = self._path(oid)
        path.parent.mkdir(exist_ok=True)
        try:
            with open(path, "xb") as fh:  # exclusive create: never overwrite
                fh.write(raw)
                fh.flush()
                os.fsync(fh.fileno())
        except FileExistsError:
            if path.read_bytes() != raw:
                raise IntegrityError(f"object {oid} on disk does not match its name") from None
        return oid

    def get(self, oid: str):
        path = self._path(oid)
        if not path.exists():
            raise KeyError(oid)
        raw = path.read_bytes()
        if hashlib.sha256(raw).hexdigest() != oid:
            raise IntegrityError(f"object {oid} has been changed")
        obj = json.loads(raw)
        return obj["kind"], obj["data"]

    def has(self, oid: str) -> bool:
        return self._path(oid).exists()

    def object_ids(self) -> list[str]:
        return sorted(p.name for p in (self.root / "objects").glob("*/*"))

    # ---- append-only logs ---------------------------------------------
    def _lines(self, name: str) -> list[bytes]:
        return (self.root / name).read_bytes().splitlines()

    def _read(self, name: str) -> list[dict]:
        return [json.loads(line) for line in self._lines(name)]

    def _append(self, name: str, record: dict) -> None:
        lines = self._lines(name)
        prev = hashlib.sha256(lines[-1]).hexdigest() if lines else None
        line = canonical({**record, "prev": prev})
        with open(self.root / name, "ab") as fh:
            fh.write(line + b"\n")
            fh.flush()
            os.fsync(fh.fileno())

    def counts(self) -> dict:
        return {"objects": len(self.object_ids()), **{n: len(self._lines(n)) for n in LOGS}}

    # ---- seeds and their history --------------------------------------
    def head(self, name: str) -> str | None:
        heads = [r["commit"] for r in self._read("log.jsonl") if r["ref"] == name]
        return heads[-1] if heads else None

    def plant(self, seed: dict, note: str) -> str:
        """Store a seed (new or changed) as the next commit on its name."""
        G.check_seed(seed)
        name = seed["name"]
        sid = self.put("seed", seed)
        parent = self.head(name)
        if parent is not None and self.get(parent)[1]["seed"] == sid:
            return parent  # unchanged seed: nothing new to record
        commit = {"ref": name, "parent": parent, "seed": sid, "note": note}
        cid = self.put("commit", commit)
        self.advance(cid)
        return cid

    def advance(self, cid: str) -> None:
        kind, commit = self.get(cid)
        if kind != "commit":
            raise ValueError(f"{cid} is a {kind}, not a commit")
        current = self.head(commit["ref"])
        if commit["parent"] != current:
            raise RewriteRefused(
                f"commit's parent {commit['parent']} is not the head {current}; history is not rewritten"
            )
        self._append("log.jsonl", {"ref": commit["ref"], "commit": cid, "parent": commit["parent"]})

    def history(self, name: str) -> list[dict]:
        """Commits for a name, newest first, following parent links."""
        out = []
        cid = self.head(name)
        while cid is not None:
            kind, commit = self.get(cid)
            out.append({"commit": cid, **commit})
            cid = commit["parent"]
        return out

    def seed(self, sid: str) -> dict:
        kind, data = self.get(sid)
        if kind != "seed":
            raise ValueError(f"{sid} is a {kind}, not a seed")
        return data

    # ---- growing: grow once, keep it ----------------------------------
    def kept(self, sid: str, rng_seed: int) -> dict | None:
        for r in self._read("grown.jsonl"):
            if r["seed"] == sid and r["grower"] == G.GROWER and r["rng"] == rng_seed:
                return r
        return None

    def grow(self, sid: str, rng_seed: int) -> dict:
        """Return the kept program for (seed, grower, rng); grow and keep it if new.

        A grown program is kept only if it passes every test in its seed.
        """
        hit = self.kept(sid, rng_seed)
        if hit is not None:
            return {"program": hit["program"], "growth": hit["growth"], "reused": True}
        seed = self.seed(sid)
        program = G.grow(seed, rng_seed)
        report = G.run_tests(seed, program)
        key = {"seed": sid, "grower": G.GROWER, "rng": rng_seed}
        if not all(case["ok"] for case in report):
            self._append("rejected.jsonl", {**key, "program": G.program_id(program), "report": report})
            raise GrowthRejected(report)
        pid = self.put("program", program)
        gid = self.put("growth", {**key, "program": pid, "report": report})
        self._append("grown.jsonl", {**key, "program": pid, "growth": gid})
        return {"program": pid, "growth": gid, "reused": False}

    def program(self, pid: str) -> list:
        kind, data = self.get(pid)
        if kind != "program":
            raise ValueError(f"{pid} is a {kind}, not a program")
        return data

    # ---- checking -----------------------------------------------------
    def fsck(self) -> list[str]:
        """Re-hash every object, check every log chain and reference. [] means sound."""
        problems = []
        for oid in self.object_ids():
            try:
                self.get(oid)
            except IntegrityError as exc:
                problems.append(str(exc))
        for name in LOGS:
            prev = None
            for i, line in enumerate(self._lines(name)):
                try:
                    record = json.loads(line)
                except ValueError:
                    problems.append(f"{name} line {i + 1} is not JSON")
                    prev = hashlib.sha256(line).hexdigest()
                    continue
                if record.get("prev") != prev:
                    problems.append(f"{name} line {i + 1}: chain broken")
                prev = hashlib.sha256(line).hexdigest()
        heads: dict[str, str | None] = {}
        for i, r in enumerate(self._read_safe("log.jsonl")):
            if not self.has(r.get("commit", "")):
                problems.append(f"log.jsonl line {i + 1}: commit missing")
            if r.get("parent") != heads.get(r.get("ref")):
                problems.append(f"log.jsonl line {i + 1}: parent is not the head before it")
            heads[r.get("ref")] = r.get("commit")
        for i, r in enumerate(self._read_safe("grown.jsonl")):
            for key in ("seed", "program", "growth"):
                if not self.has(r.get(key, "")):
                    problems.append(f"grown.jsonl line {i + 1}: {key} missing")
        return problems

    def _read_safe(self, name: str) -> list[dict]:
        out = []
        for line in self._lines(name):
            try:
                out.append(json.loads(line))
            except ValueError:
                out.append({})
        return out
