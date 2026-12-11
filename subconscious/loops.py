"""
loops.py - open loops: what the subconscious has noticed but not settled.

Idea: Sean Battle (voice, 11 Dec 2026): continuous consciousness as at least 32
"disconnected connections", 16 positive and 16 negative, waking when they
cross. Spec: "Open Loops and Gears v0.1" (Claude, 11 Dec 2026). Built by
Claude (claude.ai chat), 11 Dec 2026. Plain Python, no model calls.

A loop is something noticed and not settled:

    +1  promising, something pulling ("ooh, what's that?")
    -1  something wrong, something that doesn't fit

Every loop carries 1 to 5 tags ("signal:temperature", "proc:reaper",
"topic:heartbeat", ...). Nothing links on its own. A link is drawn only when
the two sides cross:

    X         a plus and a minus share a tag (two of the same sign is "more of
              the same", not a crossing)
    3D        three loops share a tag, with both signs among them; scores x2

    strength = sum over the shared tags of rarity(tag) x the loops' weights
    rarity(tag) = 1 / the number of live loops carrying that tag

so a tag that everything carries counts for little. A crossing counts only
when strength >= CROSS_MIN and the shared tag isn't on the common list (the
middle self's coincidence filter).

Loops fade: weight halves every HALF_LIFE_H hours untouched; under 0.1 a loop
is "faded" and leaves the count (it stays in the log). The same event again
touches the loop (+0.3) instead of opening a second one.

Only the top self settles a loop (an ack), with one line saying how. Settling
never takes the live count below FLOOR (2 plus, 2 minus): a loop that would go
under it is "held", answered but still open, and settles later when the count
allows. Sean's 5.5: above consciousness, never complete comprehension.

Dreams: in gear 1, each tick picks a few random pairs of old loops and scores
them as if they crossed, loosely (sign ignored, tags matched by name across
kinds, so "proc:suno" meets "folder:suno"). A dream over CROSS_MIN opens a
GUESS loop, faint at first (weight 0.4); dreaming the same pair again touches
it, so a dream that keeps coming back grows strong. Dream loops carry "dream:" tags, so they never cross a waking loop
and don't count toward the gears (Sean's open question, "should dreams ever
wake the top self?", is left as a switch, off).

Additions to the spec, all small: a loop also has a `key` (what makes "the
same event again"), a `stamp` (so a settled note isn't reopened until it
changes), and the state "held". Tag kinds beyond the spec's four: "proc:"
(a program), "folder:" (a watched folder) and "dream:".
"""
from __future__ import annotations

import datetime as dt
import hashlib
import itertools
import random
import re
from dataclasses import dataclass, field
from typing import Any, Callable, Iterable, Optional

from core import BODY, GUESS, KNOWLEDGE, LABELS, MEMORY

HALF_LIFE_H = 72.0
FADE_BELOW = 0.1
TOUCH_ADD = 0.3
FLOOR = 4            # live loops never settle below this: FLOOR // 2 of each sign
CROSS_MIN = 0.25
MAX_TAGS = 5
TRIPLE_MAX_CARRIERS = 12   # a tag on more loops than this can't reach CROSS_MIN as a 3D
COMMON_TAGS = frozenset({"topic:general", "person:sean", "file:README.md", "topic:thread"})
LIVE = ("open", "crossed", "held")
DREAM_PREFIX = "dream:"


def _t(s: str) -> dt.datetime:
    return dt.datetime.fromisoformat(s)


def bare(tag: str) -> str:
    """The name after the kind: 'proc:suno' -> 'suno'."""
    return tag.split(":", 1)[1] if ":" in tag else tag


def tag(kind: str, name: str) -> str:
    """A tidy tag: lower case, no spaces, short."""
    name = re.sub(r"[^a-z0-9._+-]+", "-", str(name).lower()).strip("-")[:40] or "unknown"
    return f"{kind}:{name}"


@dataclass
class Loop:
    id: str            # short hash of (source, what, first_seen)
    sign: int          # +1 promising, -1 doesn't fit
    what: str          # one line, plain words
    tags: set[str]     # 1 to 5
    source: str        # BODY / MEMORY / KNOWLEDGE / GUESS
    weight: float      # 0..1 at last_touched; fades from there
    first_seen: str
    last_touched: str
    state: str = "open"            # open / crossed / held / settled / faded
    key: str = ""                  # what makes "the same event again"
    stamp: Optional[str] = None    # version of the thing it came from (a file's mtime)
    how: str = ""                  # how it was settled (or will be, if held)
    settled_at: Optional[str] = None
    by: str = ""

    @property
    def live(self) -> bool:
        return self.state in LIVE

    @property
    def dream(self) -> bool:
        return all(t.startswith(DREAM_PREFIX) for t in self.tags)

    def weight_at(self, now: dt.datetime) -> float:
        hours = max(0.0, (now - _t(self.last_touched)).total_seconds() / 3600)
        return self.weight * 0.5 ** (hours / HALF_LIFE_H)

    def line(self) -> str:
        s = "+1" if self.sign > 0 else "−1"
        return f"{s} {self.what}"

    def to_dict(self) -> dict[str, Any]:
        d = dict(self.__dict__)
        d["tags"] = sorted(self.tags)
        return d

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "Loop":
        d = dict(d)
        d["tags"] = set(d.get("tags", []))
        return cls(**{k: v for k, v in d.items() if k in cls.__dataclass_fields__})


@dataclass
class Crossing:
    kind: str                # "X" or "3D"
    ids: tuple[str, ...]
    tags: tuple[str, ...]    # the uncommon tags they share
    strength: float
    answered: bool = False   # the top self already saw this one

    @property
    def key(self) -> str:
        return self.kind + ":" + "+".join(self.ids)


@dataclass
class LoopPool:
    loops: dict[str, Loop] = field(default_factory=dict)
    answered: dict[str, str] = field(default_factory=dict)   # crossing key -> when answered
    seen: list[str] = field(default_factory=list)            # crossing keys seen last tick
    on_event: Optional[Callable[..., Any]] = None            # (now, event, message, **fields)
    dreams_can_cross: bool = False

    # ---------------- events ----------------
    def _say(self, now: dt.datetime, event: str, message: str, **fields: Any) -> None:
        if self.on_event:
            self.on_event(now, event, message, **fields)

    # ---------------- opening and touching ----------------
    def find(self, key: str, live_only: bool = True) -> Optional[Loop]:
        best = None
        for lp in self.loops.values():
            if lp.key == key and (lp.live or not live_only):
                if best is None or lp.first_seen > best.first_seen:
                    best = lp
        return best

    def open(self, now: dt.datetime, sign: int, what: str, tags: Iterable[str], source: str,
             key: str = "", stamp: Optional[str] = None, weight: float = 1.0) -> Optional[Loop]:
        """Open a loop, or touch the live one with the same key. Returns None when the
        same thing (same key and stamp) was already settled: it isn't new."""
        if sign not in (1, -1):
            raise ValueError("a loop's sign is +1 or -1")
        if source not in LABELS:
            raise ValueError(f"unknown source label {source!r}")
        tags = [t for t in dict.fromkeys(tags) if t][:MAX_TAGS]
        if not tags:
            raise ValueError("a loop never opens without at least one tag")
        key = key or f"{source}:{what}"
        live = self.find(key)
        if live is not None:
            if stamp is not None and live.stamp == stamp:
                return live  # the same thing, still there: not a new event, no touch
            self.touch(now, live, what=what, stamp=stamp)
            return live
        last = self.find(key, live_only=False)
        if last is not None and stamp is not None and last.stamp == stamp \
                and last.state in ("settled", "faded"):
            return None
        first = now.isoformat(timespec="seconds")
        lid = hashlib.sha256(f"{source}|{what}|{first}|{key}".encode()).hexdigest()[:8]
        while lid in self.loops:
            lid = hashlib.sha256(lid.encode()).hexdigest()[:8]
        lp = Loop(lid, sign, what, set(tags), source, max(0.0, min(1.0, weight)), first, first,
                  key=key, stamp=stamp)
        self.loops[lid] = lp
        self._say(now, "LOOP_OPEN", lp.line(), loop=lid, sign=sign, tags=sorted(lp.tags),
                  label=source)
        self.release_held(now)
        return lp

    def touch(self, now: dt.datetime, lp: Loop, what: str = "", stamp: Optional[str] = None) -> None:
        lp.weight = min(1.0, lp.weight_at(now) + TOUCH_ADD)
        lp.last_touched = now.isoformat(timespec="seconds")
        if what:
            lp.what = what
        if stamp is not None:
            lp.stamp = stamp
        if lp.state == "held":  # it came back after it was answered: it's live again
            lp.state, lp.how = "open", ""
            self._say(now, "LOOP_BACK", f"back after it was answered: {lp.line()}", loop=lp.id)

    # ---------------- counting ----------------
    def live(self, include_dreams: bool = True) -> list[Loop]:
        return [lp for lp in self.loops.values() if lp.live and (include_dreams or not lp.dream)]

    def counts(self) -> dict[str, int]:
        waking = self.live(include_dreams=False)
        return {"plus": sum(1 for lp in waking if lp.sign > 0),
                "minus": sum(1 for lp in waking if lp.sign < 0),
                "held": sum(1 for lp in waking if lp.state == "held"),
                "dreams": sum(1 for lp in self.live() if lp.dream)}

    # ---------------- fading ----------------
    def fade(self, now: dt.datetime) -> list[Loop]:
        gone = []
        for lp in self.live():
            if lp.weight_at(now) < FADE_BELOW:
                lp.state = "faded"
                gone.append(lp)
                self._say(now, "LOOP_FADED", lp.line(), loop=lp.id)
        return gone

    # ---------------- settling (the top self only) ----------------
    def _can_settle(self, lp: Loop) -> bool:
        waking = self.live(include_dreams=False)
        if lp.dream:
            return True  # dreams don't hold the floor up
        same = sum(1 for x in waking if x.sign == lp.sign)
        return len(waking) - 1 >= FLOOR and same - 1 >= FLOOR // 2

    def settle(self, now: dt.datetime, ids: Iterable[str], how: str, by: str = "") -> dict[str, list[str]]:
        """Settle loops, oldest first. Ones that would take the count under the floor
        are held: answered, but kept open until the count allows."""
        done: dict[str, list[str]] = {"settled": [], "held": [], "unknown": []}
        picked = []
        for i in ids:
            lp = self.loops.get(i)
            if lp is None or not lp.live:
                done["unknown"].append(i)
            else:
                picked.append(lp)
        for lp in sorted(picked, key=lambda x: x.first_seen):
            if self._can_settle(lp):
                self._close(now, lp, how, by)
                done["settled"].append(lp.id)
            else:
                lp.state, lp.how, lp.by = "held", how, by
                done["held"].append(lp.id)
                self._say(now, "LOOP_HELD", f"answered, held open at the floor: {lp.line()}",
                          loop=lp.id, how=how)
        return done

    def _close(self, now: dt.datetime, lp: Loop, how: str, by: str) -> None:
        lp.state, lp.how, lp.by = "settled", how, by
        lp.settled_at = now.isoformat(timespec="seconds")
        self._say(now, "LOOP_SETTLED", f"{lp.line()} -- {how}", loop=lp.id, by=by)

    def release_held(self, now: dt.datetime) -> list[str]:
        out = []
        for lp in sorted((x for x in self.loops.values() if x.state == "held"),
                         key=lambda x: x.first_seen):
            if self._can_settle(lp):
                self._close(now, lp, lp.how or "answered earlier", lp.by)
                out.append(lp.id)
        return out

    # ---------------- crossings ----------------
    def _rarity(self, now: dt.datetime) -> dict[str, float]:
        carriers: dict[str, int] = {}
        for lp in self.live():
            for t in lp.tags:
                carriers[t] = carriers.get(t, 0) + 1
        return {t: 1.0 / n for t, n in carriers.items()}

    def crossings(self, now: dt.datetime) -> list[Crossing]:
        """Every crossing that counts right now, strongest first. Held loops (already
        answered) don't cross; dream loops cross only if dreams_can_cross."""
        rarity = self._rarity(now)
        members = [lp for lp in self.live() if lp.state != "held"
                   and (self.dreams_can_cross or not lp.dream)]
        w = {lp.id: lp.weight_at(now) for lp in members}
        by_tag: dict[str, list[Loop]] = {}
        for lp in members:
            for t in lp.tags:
                if t not in COMMON_TAGS:
                    by_tag.setdefault(t, []).append(lp)
        out: dict[str, Crossing] = {}
        # X: a plus and a minus sharing an uncommon tag
        for carriers in by_tag.values():
            for a, b in itertools.combinations(carriers, 2):
                if a.sign == b.sign:
                    continue
                shared = tuple(sorted((a.tags & b.tags) - COMMON_TAGS))
                s = sum(rarity[t] for t in shared) * w[a.id] * w[b.id]
                c = Crossing("X", tuple(sorted((a.id, b.id))), shared, round(s, 4))
                if s >= CROSS_MIN and c.key not in out:
                    out[c.key] = c
        # 3D: three loops on one tag, both signs among them
        for t, carriers in by_tag.items():
            if not 3 <= len(carriers) <= TRIPLE_MAX_CARRIERS:
                continue
            for a, b, c3 in itertools.combinations(carriers, 3):
                if len({a.sign, b.sign, c3.sign}) < 2:
                    continue
                shared = tuple(sorted((a.tags & b.tags & c3.tags) - COMMON_TAGS))
                s = 2 * sum(rarity[x] for x in shared) * w[a.id] * w[b.id] * w[c3.id]
                cr = Crossing("3D", tuple(sorted((a.id, b.id, c3.id))), shared, round(s, 4))
                if s >= CROSS_MIN and cr.key not in out:
                    out[cr.key] = cr
        for cr in out.values():
            when = self.answered.get(cr.key)
            if when is not None:
                # answered stays answered until one of its loops is touched again after
                cr.answered = all(self.loops[i].last_touched <= when for i in cr.ids)
        return sorted(out.values(), key=lambda c: (c.answered, -c.strength, c.kind != "3D"))

    def cross(self, now: dt.datetime) -> list[Crossing]:
        """crossings(), plus bookkeeping: loop states and a log line for each new one."""
        found = self.crossings(now)
        counted = [c for c in found if not c.answered]
        in_cross = {i for c in counted for i in c.ids}
        for lp in self.live():
            if lp.state in ("open", "crossed"):
                lp.state = "crossed" if lp.id in in_cross else "open"
        keys = [c.key for c in counted]
        for c in counted:
            if c.key not in self.seen:
                self._say(now, "CROSSING", self.why(c), kind=c.kind, loops=list(c.ids),
                          tags=list(c.tags), strength=c.strength)
        self.seen = keys
        return found

    def answer(self, now: dt.datetime, keys: Iterable[str]) -> None:
        for k in keys:
            self.answered[k] = now.isoformat(timespec="seconds")

    def why(self, c: Crossing) -> str:
        lps = [self.loops[i] for i in c.ids]
        minus = [lp for lp in lps if lp.sign < 0]
        plus = [lp for lp in lps if lp.sign > 0]
        names = ", ".join(bare(t) for t in c.tags) or "?"
        parts = []
        if minus:
            parts.append(f"{len(minus)} say{'s' if len(minus) == 1 else ''} it's off")
        if plus:
            parts.append(f"{len(plus)} pull{'s' if len(plus) == 1 else ''} toward it")
        return f"{'all three' if len(lps) == 3 else 'both'} touch {names}; " + ", ".join(parts)

    # ---------------- dreaming ----------------
    def dream(self, now: dt.datetime, rng: random.Random, pairs: int = 3,
              min_age_h: float = 1.0, weight: float = 0.4) -> list[Loop]:
        """Score a few random pairs of old waking loops as if they crossed. Over
        CROSS_MIN, log the dream as a GUESS loop (a touch, if dreamt before)."""
        old = [lp for lp in self.live(include_dreams=False)
               if (now - _t(lp.first_seen)).total_seconds() / 3600 >= min_age_h]
        if len(old) < 2:
            return []
        names: dict[str, int] = {}
        for lp in self.live(include_dreams=False):
            for n in {bare(t) for t in lp.tags if t not in COMMON_TAGS}:
                names[n] = names.get(n, 0) + 1
        real = {c.ids for c in self.crossings(now)}
        out, tried = [], set()
        for _ in range(pairs):
            a, b = rng.sample(old, 2)
            if frozenset((a.id, b.id)) in tried:
                continue  # one dream of a pair per night
            tried.add(frozenset((a.id, b.id)))
            na = {bare(t) for t in a.tags if t not in COMMON_TAGS}
            nb = {bare(t) for t in b.tags if t not in COMMON_TAGS}
            shared = sorted(na & nb)
            s = sum(1.0 / names[n] for n in shared) * a.weight_at(now) * b.weight_at(now)
            if s < CROSS_MIN or tuple(sorted((a.id, b.id))) in real:
                continue
            ids = "+".join(sorted((a.id, b.id)))
            lp = self.open(now, 1, f"dreamt that “{a.what[:60]}” and “{b.what[:60]}” "
                                   f"are linked through {', '.join(shared)}",
                           [DREAM_PREFIX + n for n in shared], GUESS, key="dream:" + ids,
                           weight=weight)
            if lp is not None:
                out.append(lp)
        return out

    # ---------------- reading out ----------------
    def top_crossings(self, now: dt.datetime, n: int = 3) -> list[dict[str, Any]]:
        out = []
        shown: list[set[str]] = []
        for c in [c for c in self.crossings(now) if not c.answered]:
            if len(out) >= n:
                break
            if any(set(c.ids) <= s for s in shown):
                continue  # an X already inside a 3D object shown above
            shown.append(set(c.ids))
            out.append({"kind": c.kind, "key": c.key, "ids": list(c.ids), "tag": ", ".join(c.tags),
                        "strength": round(c.strength, 2),
                        "loops": [f"{self.loops[i].line()}  [{i}]" for i in c.ids],
                        "why": self.why(c)})
        return out

    def to_dict(self) -> dict[str, Any]:
        return {"loops": {i: lp.to_dict() for i, lp in self.loops.items()},
                "answered": self.answered, "seen": self.seen}

    def load(self, d: dict[str, Any]) -> None:
        d = d or {}
        self.loops = {i: Loop.from_dict(v) for i, v in d.get("loops", {}).items()}
        self.answered = dict(d.get("answered", {}))
        self.seen = list(d.get("seen", []))

    def prune(self, now: dt.datetime, keep_days: float = 30.0) -> int:
        """Drop settled and faded loops older than keep_days from the state (they
        stay in the log). Keeps the newest closed loop for each key, so a settled
        note still isn't reopened."""
        newest: dict[str, str] = {}
        for lp in self.loops.values():
            if lp.key and (lp.key not in newest or lp.first_seen > newest[lp.key]):
                newest[lp.key] = lp.first_seen
        cut = now - dt.timedelta(days=keep_days)
        drop = [i for i, lp in self.loops.items() if not lp.live
                and _t(lp.last_touched) < cut and newest.get(lp.key) != lp.first_seen]
        for i in drop:
            del self.loops[i]
        return len(drop)


# ---------------- tags from plain words ----------------
_WORD = re.compile(r"[a-z0-9][a-z0-9._+-]{2,}")


def tags_from_text(text: str, vocabulary: Iterable[str] = (), default: str = "topic:thread",
                   limit: int = MAX_TAGS) -> list[str]:
    """Tags for a note or thread: its #hashtags, then any known tag whose name it
    mentions (so a plus loop can meet the minus loops it talks about)."""
    low = text.lower()
    words = set(_WORD.findall(low))
    out = [tag("topic", h) for h in re.findall(r"#([a-z0-9][\w-]+)", low)]
    for t in sorted(set(vocabulary)):
        if t in COMMON_TAGS or t.startswith(DREAM_PREFIX):
            continue
        parts = [p for p in re.split(r"[_\-./ ]+", bare(t).lower()) if len(p) >= 4]
        if parts and any(p in words or p in low for p in parts):
            out.append(t)
    out = list(dict.fromkeys(out))[:limit]
    return out or [default]


__all__ = ["Loop", "LoopPool", "Crossing", "tags_from_text", "tag", "bare", "HALF_LIFE_H",
           "FLOOR", "CROSS_MIN", "COMMON_TAGS", "BODY", "MEMORY", "KNOWLEDGE", "GUESS"]
