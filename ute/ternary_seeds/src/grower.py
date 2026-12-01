"""CEDES seeds and the stand-in grower.

A seed is a small JSON record:

    {"cedes": "0.1", "name": ..., "intent": one plain sentence,
     "cells": {name: initial value}, "body": [symbolic assembly lines],
     "tests": [{"in": [...], "out": [...]}]}

The grower turns a seed into a program image (address -> word) for the
machine. It is a stand-in for an AI grower, not an AI: an assembler that
makes two kinds of random but equivalent choices, drawn from a pinned random
source:

  1. where each named data cell goes (any distinct negative addresses);
  2. whether each SUB x is written as SUB x, or as NEG, ADD x, NEG
     (ACC - x == -(-ACC + x); balanced ternary negation never overflows,
     and |-ACC + x| == |ACC - x|, so both forms overflow on the same inputs).

So the same seed can grow into different programs that behave the same,
which is the one property of an AI grower this test needs.
"""

from __future__ import annotations

import machine as M
import trits as T
from canon import HashRng, object_id

GROWER = "ute-t-stand-in-grower 0.1"
SEED_FORMAT = "0.1"
SEED_KEYS = {"cedes", "name", "intent", "cells", "body", "tests"}


class SeedError(ValueError):
    pass


def check_seed(seed: dict) -> None:
    if not isinstance(seed, dict) or set(seed) != SEED_KEYS:
        raise SeedError(f"a seed has exactly the keys {sorted(SEED_KEYS)}")
    if seed["cedes"] != SEED_FORMAT:
        raise SeedError(f"unknown seed format {seed['cedes']!r}")
    for key in ("name", "intent"):
        if not isinstance(seed[key], str) or not seed[key].strip():
            raise SeedError(f"{key} must be a non-empty string")
    cells = seed["cells"]
    if not isinstance(cells, dict):
        raise SeedError("cells must be an object")
    for name, value in cells.items():
        if not name.isidentifier():
            raise SeedError(f"bad cell name {name!r}")
        try:
            T.to_trits(value)
        except (OverflowError, TypeError) as exc:
            raise SeedError(f"cell {name!r}: {exc}") from None
    if len(cells) > -M.MEM_LO:
        raise SeedError("more cells than data memory")
    if not isinstance(seed["body"], list) or not seed["body"]:
        raise SeedError("body must be a non-empty list of lines")
    if not isinstance(seed["tests"], list) or not seed["tests"]:
        raise SeedError("a seed must carry at least one test")
    for case in seed["tests"]:
        if set(case) != {"in", "out"}:
            raise SeedError("each test has exactly 'in' and 'out'")


def seed_id(seed: dict) -> str:
    """The seed's fingerprint: the id it gets as a stored object."""
    return object_id("seed", seed)


def parse_body(seed: dict) -> list[tuple[str | None, str, str | None]]:
    """Lines 'label: OP arg' -> (label, op, arg). Checks names and labels."""
    lines = []
    labels = set()
    for raw in seed["body"]:
        text = raw.strip()
        label = None
        if ":" in text:
            label, text = (part.strip() for part in text.split(":", 1))
            if not label.isidentifier() or label in labels:
                raise SeedError(f"bad or repeated label {label!r}")
            labels.add(label)
        parts = text.split()
        if not parts or len(parts) > 2:
            raise SeedError(f"cannot read line {raw!r}")
        op, arg = parts[0], (parts[1] if len(parts) == 2 else None)
        if op not in M.OPS:
            raise SeedError(f"unknown instruction {op!r}")
        if (op in M.NO_ADDRESS) != (arg is None):
            raise SeedError(f"wrong operand for {op} in {raw!r}")
        lines.append((label, op, arg))
    for _, op, arg in lines:
        if op in M.MEMORY_OPS and arg not in seed["cells"]:
            raise SeedError(f"{op} names unknown cell {arg!r}")
        if op in M.JUMP_OPS and arg not in labels:
            raise SeedError(f"{op} names unknown label {arg!r}")
    return lines


def grow(seed: dict, rng_seed: int) -> list[list]:
    """Grow a seed into a program image, as a sorted list of [address, word text].

    Only nonzero words are listed: empty memory is zero, and zero is HALT.
    """
    check_seed(seed)
    lines = parse_body(seed)
    rng = HashRng(rng_seed)

    names = sorted(seed["cells"])
    homes = dict(zip(names, rng.sample(range(M.MEM_LO, 0), len(names))))

    expanded: list[tuple[str, str | None]] = []
    label_at: dict[str, int] = {}
    for label, op, arg in lines:
        if label is not None:
            label_at[label] = len(expanded)
        if op == "SUB" and rng.below(2) == 1:
            expanded += [("NEG", None), ("ADD", arg), ("NEG", None)]
        else:
            expanded.append((op, arg))
    if len(expanded) > M.MEM_HI + 1:
        raise SeedError(f"program needs {len(expanded)} words; code space holds {M.MEM_HI + 1}")

    image: dict[int, tuple] = {}
    for pc, (op, arg) in enumerate(expanded):
        if op in M.MEMORY_OPS:
            addr = homes[arg]
        elif op in M.JUMP_OPS:
            addr = label_at[arg]
        else:
            addr = 0
        image[pc] = M.encode(op, addr)
    for name in names:
        image[homes[name]] = T.to_trits(seed["cells"][name])
    return [[a, T.to_str(w)] for a, w in sorted(image.items()) if any(w)]


def program_id(program: list[list]) -> str:
    """The program's fingerprint: the id it gets as a stored object."""
    return object_id("program", program)


def image_of(program: list[list]) -> dict:
    return {a: T.from_str(text) for a, text in program}


def run_tests(seed: dict, program: list[list], step_limit: int = M.STEP_LIMIT) -> list[dict]:
    image = image_of(program)
    report = []
    for case in seed["tests"]:
        result = M.run_image(image, case["in"], step_limit)
        report.append({
            "in": case["in"],
            "expected": case["out"],
            "got": result.outputs,
            "status": result.status,
            "steps": result.steps,
            "ok": result.ok and result.outputs == case["out"],
        })
    return report
