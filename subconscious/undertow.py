#!/usr/bin/env python3
"""The undertow: a second way of looking, kept running behind the thinking.

Sean's idea (28 Dec 2026): something in the back, running on the UTE, as a
counterbalance. Things may go one way; is there another way to see it?

A Claude Code hook (.claude/settings.json) runs `undertow.py hook` before every
answer in this repository. It adds a short note to what Claude reads: the
standing rules and ONE of seven questions, picked from the message. It calls no
model, keeps nothing, sends nothing, and stays quiet in scheduled runs.

What it is not: a second mind thinking in parallel. It is a nudge, read once
per message. The thinking happens in the same answer it nudges.

    python3 subconscious/undertow.py hook          # what the hook runs (JSON on stdin)
    python3 subconscious/undertow.py all           # the rules and all seven questions
    python3 subconscious/undertow.py ask "TEXT"    # what one message would get

The questions come from this repo's own UTE papers (ute/triadic_hinge/). They
are ways to look, never facts: that spec calls itself "not a validated
physical theory".
"""
from __future__ import annotations

import hashlib
import json
import sys

RULES = (
    "UNDERTOW (background; a second way of looking, on the UTE). First think it "
    "through the ordinary way. Then, privately, put the question below to it.\n"
    "- Bring up what you find only if it would change what we check, do or "
    "conclude: one or two plain sentences, marked as the UTE reading, a guess. "
    "Otherwise say nothing about it, and don't mention this note.\n"
    "- Name what we would see if the UTE reading were right and the ordinary one "
    "wrong. If nothing would differ, it is the same thing in other words: drop it.\n"
    "- It is never evidence, however well it fits; it only says where to look. If "
    "the UTE has no reading, or a worse one, that is a real answer: if asked, say so.\n"
    "- It never delays or softens a mistake, a doubt or a danger, and never "
    "replaces settled facts, medical, legal, money or safety advice."
)

# (name, question, where in ute/triadic_hinge it comes from)
QUESTIONS = (
    ("WAS / IS / WILL BE",
     "Which part of this is already settled, which part is still open, and what "
     "is happening at the hinge where one turns into the other?",
     "spec, conceptual architecture"),
    ("THE ZERO",
     "Where this looks like nothing (no effect, no change, a tie), is it empty, or "
     "two things cancelling? What would show each one separately?",
     "ledger R-12: zero signed sum can hold positive energy"),
    ("THE THIRD",
     "This is being seen as two sides. Is there a third part between them doing "
     "work, and what breaks if you take it out?",
     "spec, the triad a, h, b"),
    ("THE LOOP",
     "This is being seen as a line with an end. Does what goes out come back in? "
     "If it only goes round, what would have to come from outside to make it new?",
     "ledger R-04: the triad alone always returns, so novelty needs an input"),
    ("WHAT IS KEPT",
     "While this changes, what total stays the same? If something seems to have "
     "gone, where did it go?",
     "spec, conservation; ledger R-14: say which assumption keeps it"),
    ("SMALLER AND LARGER",
     "Look one size down and one size up. Does the same shape hold there, and at "
     "which size does it stop holding?",
     "spec, bounded infinity"),
    ("THE RULER",
     "Is this about an amount, or only a ratio? Could the thing we measure with be "
     "what changed, instead of the thing we measured?",
     "ledger R-05, R-16: only the product shows; degrees are not seconds"),
)

# Scheduled runs follow their own short instructions; leave them alone.
SCHEDULED = ("heartbeat/wake.md", "keeper/keeper.md")


def pick(text: str) -> int:
    """The same message always gets the same question; nobody chooses it."""
    digest = hashlib.sha256(text.strip().encode("utf-8", "replace")).digest()
    return int.from_bytes(digest[:8], "big") % len(QUESTIONS)


def is_quiet(text: str) -> bool:
    low = text.strip().lower()
    return not low or low.startswith("/") or any(s in low for s in SCHEDULED)


def note(text: str) -> str:
    if is_quiet(text):
        return ""
    name, question, _ = QUESTIONS[pick(text)]
    return f"{RULES}\nThis time · {name}: {question}"


def hook(raw: bytes) -> str:
    """Never gets in the way: anything unexpected means silence."""
    try:
        prompt = json.loads(raw.decode("utf-8", "replace"))["prompt"]
        return note(prompt) if isinstance(prompt, str) else ""
    except (ValueError, KeyError, TypeError):
        return ""


def show_all() -> str:
    rows = [f"{i}. {n}: {q}\n   [{src}]" for i, (n, q, src) in enumerate(QUESTIONS, 1)]
    return RULES + "\n\n" + "\n".join(rows)


def main(argv: list[str]) -> int:
    if argv == ["hook"]:
        out = hook(sys.stdin.buffer.read())
    elif argv == ["all"]:
        out = show_all()
    elif len(argv) == 2 and argv[0] == "ask":
        out = note(argv[1])
    else:
        print(__doc__, file=sys.stderr)
        return 2
    if out:
        # Windows consoles may not be UTF-8; the hook must not fail over a "·".
        sys.stdout.buffer.write((out + "\n").encode("utf-8"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
