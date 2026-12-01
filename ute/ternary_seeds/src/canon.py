"""Canonical bytes and content fingerprints, shared by the grower and the store."""

from __future__ import annotations

import hashlib
import json


def canonical(obj) -> bytes:
    """JSON with sorted keys, no spaces, UTF-8. Same object, same bytes."""
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def object_bytes(kind: str, data) -> bytes:
    return canonical({"kind": kind, "data": data})


def object_id(kind: str, data) -> str:
    """The fingerprint of a stored object: SHA-256 of its canonical bytes."""
    return hashlib.sha256(object_bytes(kind, data)).hexdigest()


class HashRng:
    """A small random source built on SHA-256, so the same seed gives the same
    choices on every Python version (random.Random makes no such promise for
    sample/shuffle)."""

    def __init__(self, seed: int):
        if not isinstance(seed, int) or isinstance(seed, bool):
            raise TypeError("random seed must be an int")
        self.seed = seed
        self.n = 0

    def below(self, k: int) -> int:
        if k <= 0:
            raise ValueError("k must be positive")
        h = hashlib.sha256(f"{self.seed}:{self.n}".encode()).digest()
        self.n += 1
        return int.from_bytes(h[:8], "big") % k

    def sample(self, items, k: int) -> list:
        pool = list(items)
        if k > len(pool):
            raise ValueError("sample larger than pool")
        for i in range(k):  # partial Fisher-Yates
            j = i + self.below(len(pool) - i)
            pool[i], pool[j] = pool[j], pool[i]
        return pool[:k]
