"""Append-only history (the spec's information layer, A_{n+1} = T(A_n, u_n)).

Records are kept in order, never edited or removed. Each record carries a
sha256 chained to the previous one, so any edit to an earlier record breaks
verification. This is the WAS block of the model as a data structure: it
grows by one record per observation. Growing is not the same as gaining
information; `novelty.py` measures the difference.

Records are kept separately from the model energy, as the spec asks.
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass

import numpy as np

GENESIS = "0" * 64


@dataclass(frozen=True)
class Record:
    index: int
    time: float
    symbol: int
    prev: str
    digest: str


def _digest(prev: str, index: int, time: float, symbol: int) -> str:
    payload = f"{prev}|{index}|{time!r}|{symbol}".encode()
    return hashlib.sha256(payload).hexdigest()


class History:
    """Ordered, append-only, hash-chained records. No method edits or deletes."""

    def __init__(self) -> None:
        self._records: list[Record] = []
        self._grams: dict[int, dict[tuple, int]] = {}

    def append(self, symbol: int, time: float) -> Record:
        prev = self._records[-1].digest if self._records else GENESIS
        i = len(self._records)
        rec = Record(i, float(time), int(symbol), prev, _digest(prev, i, float(time), int(symbol)))
        self._records.append(rec)
        return rec

    def __len__(self) -> int:
        return len(self._records)

    def __getitem__(self, i: int) -> Record:
        return self._records[i]

    @property
    def head(self) -> str:
        return self._records[-1].digest if self._records else GENESIS

    def symbols(self) -> np.ndarray:
        return np.array([r.symbol for r in self._records], dtype=np.int64)

    def times(self) -> np.ndarray:
        return np.array([r.time for r in self._records], dtype=float)

    def verify(self) -> bool:
        prev = GENESIS
        for i, r in enumerate(self._records):
            if r.index != i or r.prev != prev or r.digest != _digest(prev, i, r.time, r.symbol):
                return False
            prev = r.digest
        return True

    def last_pattern_seen_before(self, L: int) -> bool:
        """Has the pattern made by the last L symbols occurred earlier in the
        history (ending at an earlier position)? The verifier observer's test.
        Updates its index of L-grams as a side effect (an index, not a record)."""
        n = len(self._records)
        if n < L:
            return False
        idx = self._grams.setdefault(L, {})
        # bring the index up to date, excluding the newest position
        start = getattr(self, f"_gram_upto_{L}", L - 1)
        for end in range(start, n - 1):
            key = tuple(r.symbol for r in self._records[end - L + 1:end + 1])
            idx.setdefault(key, end)
        setattr(self, f"_gram_upto_{L}", n - 1)
        key = tuple(r.symbol for r in self._records[n - L:n])
        return key in idx
