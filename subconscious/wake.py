"""
wake.py - the top self's doorbell: when to rise, and why.

The top self doesn't watch anything. It sleeps while the body regulates and
the middle self feels. This gate decides when it should rise, for one of five
reasons (the sketch's four, plus being called):

    trouble    the middle self passed up a vital sign: off normal, near a
               limit, drifting, dis-ease, or a rule that fired (a missed beat).
    called     someone came: a new sign that Sean was here since the last
               look. "When called upon, rise up to the higher self."
    curiosity  something new and interesting, but not wrong: a new note in
               the keeper's inbox, a letter from Sol waiting, an interest
               gone off its usual.
    routine    the regular check-in came round (the heartbeat pulse is this).
    creative   all's been well for a long stretch: free time, with a seed to
               play with (the open thread the latest save carries).
    crossing   (open loops v0.1, 11 Dec 2026) gear 3: a plus and a minus loop
               crossed strongly enough (a 3D object), or urgent trouble. The
               request carries a briefing: the loops, the crossings and why.

Rising is written as a wake request (one pending file) with the reasons, the
felt sense, the bias (how the body colours the thinking) and every signal
grouped by its source label. Whatever wakes Claude next (the pulse, a working
session, Sean) reads it with `report` and answers with `ack`.

Manners, so the doorbell isn't a nag:
    - Outside awake hours (7:00 to 23:00, the heartbeat's) a request waits for
      morning, unless it's urgent trouble, which always breaks through.
    - The same trouble doesn't ring twice within `cooldown_h`, unless it got
      clearly worse.
    - Reasons pile into one pending request instead of many.

The check-in interval is the top self's own to set (the sketch asked "can it
change that itself?"): it can set it when it acks, and the gate also moves it
on its own, shorter when unease is rising, back toward the usual when calm,
always inside [min_check_in_min, max_check_in_min].

Written by Claude (Claude Code session, 10 Dec 2026). Idea: Sean Battle.
"""
from __future__ import annotations

import datetime as dt
from dataclasses import dataclass, field
from typing import Any, Optional

from gut import GutReport

URGENCY = {"trouble": 3, "crossing": 3, "called": 2, "curiosity": 1, "routine": 1, "creative": 0}


@dataclass
class TopSelf:
    awake_from: int = 7
    awake_until: int = 23
    base_check_in_min: int = 1440
    min_check_in_min: int = 120
    max_check_in_min: int = 2880
    check_in_min: int = 1440
    cooldown_h: float = 6.0
    worse_by: float = 0.5
    creative_after_h: float = 20.0
    calm_streak_to_relax: int = 3
    last_wake: Optional[str] = None          # last time the top self actually rose (ack)
    born: Optional[str] = None               # first look; free time counts from here until a wake
    next_check_in: Optional[str] = None
    rung: dict[str, list[Any]] = field(default_factory=dict)  # trouble name -> [iso, funk]
    known_host_sign: Optional[str] = None
    known_inbox: Optional[float] = None
    known_letters: Optional[float] = None
    known_pending: Optional[float] = None
    calm_streak: int = 0
    pending: Optional[dict[str, Any]] = None

    # ---- clock helpers ----
    def awake_hours(self, now: dt.datetime) -> bool:
        return self.awake_from <= now.hour < self.awake_until

    def _morning(self, now: dt.datetime) -> dt.datetime:
        day = now if now.hour < self.awake_from else now + dt.timedelta(days=1)
        return day.replace(hour=self.awake_from, minute=0, second=0, microsecond=0)

    # ---- the decision ----
    def decide(
        self,
        now: dt.datetime,
        gut: GutReport,
        host_sign: Optional[dt.datetime] = None,
        host_via: str = "",
        seed: str = "",
        signals_by_label: Optional[dict[str, list[dict[str, Any]]]] = None,
    ) -> tuple[Optional[dict[str, Any]], list[str]]:
        """Returns (the pending request or None, notes on what changed)."""
        changes: list[str] = []
        if self.born is None:
            self.born = now.isoformat()
        if self.next_check_in is None:
            self.next_check_in = (now + dt.timedelta(minutes=self.check_in_min)).isoformat()
        reasons: list[dict[str, Any]] = []

        for p in gut.passed_up:
            if p.kind != "vital":
                reasons.append({"reason": "curiosity", "what": p.name, "detail": p.detail,
                                "label": p.label})
                continue
            prior = self.rung.get(p.name)
            if prior is not None:
                since = (now - dt.datetime.fromisoformat(prior[0])).total_seconds() / 3600
                if since < self.cooldown_h and p.funk < float(prior[1]) + self.worse_by:
                    continue
            self.rung[p.name] = [now.isoformat(), p.funk]
            reasons.append({"reason": "trouble", "what": p.name, "detail": p.detail,
                            "label": p.label, "urgent": p.urgent})
        # a ring is forgotten once its cooldown has passed
        for name in list(self.rung):
            since = (now - dt.datetime.fromisoformat(self.rung[name][0])).total_seconds() / 3600
            if since >= self.cooldown_h:
                del self.rung[name]
        rang_trouble = any(r["reason"] == "trouble" for r in reasons)

        if host_sign is not None:
            hs = host_sign.isoformat()
            if self.known_host_sign is not None and hs > self.known_host_sign:
                reasons.append({"reason": "called", "what": "host sign",
                                "detail": f"a new sign at {hs} ({host_via})", "label": "GUESS"})
            self.known_host_sign = max(hs, self.known_host_sign or hs)

        inbox = letters = pending_j = None
        for group in (signals_by_label or {}).values():
            for s in group:
                if s["name"] == "inbox_notes":
                    inbox = float(s["value"])
                elif s["name"] == "letters_waiting":
                    letters = float(s["value"])
                elif s["name"] == "judgments_pending":
                    pending_j = float(s["value"])
        if inbox is not None:
            if self.known_inbox is not None and inbox > self.known_inbox:
                reasons.append({"reason": "curiosity", "what": "inbox_notes",
                                "detail": f"{inbox - self.known_inbox:.0f} new note(s) in the keeper's inbox",
                                "label": "BODY"})
            self.known_inbox = inbox
        if letters is not None:
            if letters > (self.known_letters or 0.0):
                reasons.append({"reason": "curiosity", "what": "letters_waiting",
                                "detail": f"{letters:.0f} letter(s) to Thessik waiting in the "
                                          f"Sol/Thessik correspondence", "label": "BODY"})
            self.known_letters = letters
        if pending_j is not None:
            if pending_j > (self.known_pending or 0.0):
                reasons.append({"reason": "curiosity", "what": "judgments_pending",
                                "detail": f"{pending_j:.0f} judgment(s) in the ledger await verification",
                                "label": "BODY"})
            self.known_pending = pending_j

        if now >= dt.datetime.fromisoformat(self.next_check_in):
            reasons.append({"reason": "routine", "what": "check-in",
                            "detail": f"the regular check-in (every {self.check_in_min} min)",
                            "label": "KNOWLEDGE"})
            self.next_check_in = (now + dt.timedelta(minutes=self.check_in_min)).isoformat()

        if gut.all_well:
            self.calm_streak += 1
            since_wake = (now - dt.datetime.fromisoformat(self.last_wake or self.born)).total_seconds() / 3600
            if since_wake >= self.creative_after_h and seed \
                    and self.pending is None and not reasons:
                reasons.append({"reason": "creative", "what": "free time",
                                "detail": "all's been well; something to play with", "label": "MEMORY",
                                "seed": seed})
        else:
            self.calm_streak = 0

        changes += self._adapt_interval(now, gut, rang_trouble)

        if reasons:
            self._merge(now, gut, reasons, seed, signals_by_label or {})
            changes.append("wake request: " + ", ".join(sorted({r["reason"] for r in reasons})))
        return self.pending, changes

    def _adapt_interval(self, now: dt.datetime, gut: GutReport, rang_trouble: bool) -> list[str]:
        old = self.check_in_min
        if rang_trouble:  # check the pulse more often while something is wrong
            self.check_in_min = max(self.min_check_in_min, self.check_in_min // 2)
        elif self.calm_streak >= self.calm_streak_to_relax and self.check_in_min < self.base_check_in_min:
            self.check_in_min = min(self.base_check_in_min, self.check_in_min * 2)
        if self.check_in_min != old:
            nxt = now + dt.timedelta(minutes=self.check_in_min)
            if dt.datetime.fromisoformat(self.next_check_in) > nxt:
                self.next_check_in = nxt.isoformat()
            return [f"check-in every {old} -> {self.check_in_min} min ({gut.mood})"]
        return []

    def _merge(self, now: dt.datetime, gut: GutReport, reasons: list[dict[str, Any]],
               seed: str, by_label: dict[str, list[dict[str, Any]]]) -> None:
        urgent = any(r.get("urgent") for r in reasons)
        top = max(reasons, key=lambda r: URGENCY[r["reason"]])["reason"]
        deliver = now if (urgent or self.awake_hours(now)) else self._morning(now)
        if self.pending is None:
            self.pending = {"since": now.isoformat(), "reasons": [], "urgent": False}
        p = self.pending
        fresh = {(r["reason"], r["what"]) for r in reasons}
        p["reasons"] = [r for r in p["reasons"] if (r["reason"], r["what"]) not in fresh] + reasons
        p["urgent"] = p["urgent"] or urgent
        if URGENCY[top] >= URGENCY.get(p.get("top", "creative"), 0):
            p["top"] = top
        prev_deliver = p.get("deliver_after")
        if prev_deliver is None or deliver.isoformat() < prev_deliver:
            p["deliver_after"] = deliver.isoformat()
        p["updated"] = now.isoformat()
        p["mood"], p["felt_sense"], p["bias"] = gut.mood, gut.felt_sense, gut.bias
        p["signals_by_label"] = by_label
        if seed:
            p["seed"] = seed

    def ring_crossing(self, now: dt.datetime, gut: GutReport, briefing: dict[str, Any],
                      seed: str = "",
                      signals_by_label: Optional[dict[str, list[dict[str, Any]]]] = None
                      ) -> list[str]:
        """Gear 3 rings with a briefing. The same crossing doesn't ring twice within
        the cooldown; a request already waiting just gets the newer briefing."""
        for name in list(self.rung):
            since = (now - dt.datetime.fromisoformat(self.rung[name][0])).total_seconds() / 3600
            if since >= self.cooldown_h:
                del self.rung[name]
        crossings = briefing.get("crossings") or []
        key = "crossing:" + (crossings[0]["key"] if crossings else briefing.get("why", "gear 3"))
        if key in self.rung:
            if self.pending is not None and self.pending.get("top") == "crossing":
                self.pending["briefing"] = briefing
            return []
        self.rung[key] = [now.isoformat(), 0.0]
        top = crossings[0] if crossings else {}
        reason = {"reason": "crossing", "what": top.get("tag") or briefing.get("why", "gear 3"),
                  "detail": top.get("why") or briefing.get("why", ""), "label": "GUESS",
                  "urgent": bool(briefing.get("urgent"))}
        self._merge(now, gut, [reason], seed, signals_by_label or {})
        assert self.pending is not None
        self.pending["briefing"] = briefing
        return ["wake request: crossing"]

    def ready(self, now: dt.datetime) -> bool:
        return self.pending is not None and now >= dt.datetime.fromisoformat(self.pending["deliver_after"])

    def ack(self, now: dt.datetime, next_in_min: Optional[int] = None) -> Optional[dict[str, Any]]:
        """The higher self rose and took the request. It may set its own next check-in."""
        taken = self.pending
        self.pending = None
        self.last_wake = now.isoformat()
        if next_in_min is not None:
            self.check_in_min = max(self.min_check_in_min, min(self.max_check_in_min, int(next_in_min)))
        self.next_check_in = (now + dt.timedelta(minutes=self.check_in_min)).isoformat()
        return taken

    def to_dict(self) -> dict[str, Any]:
        keep = ("check_in_min", "last_wake", "born", "next_check_in", "rung", "known_host_sign",
                "known_inbox", "known_letters", "known_pending", "calm_streak", "pending")
        return {k: getattr(self, k) for k in keep}

    def load(self, d: dict[str, Any]) -> None:
        for k, v in (d or {}).items():
            if hasattr(self, k):
                setattr(self, k, v)
