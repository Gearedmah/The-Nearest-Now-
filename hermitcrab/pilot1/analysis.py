"""analysis.py - post-hoc readings of pilot 1 (written after the run, 12 Dec 2026).

The preregistered score is `kit.py score`. Everything here was decided after
seeing the answers, so it is labelled post hoc and never replaces that score.

    python3 analysis.py results/2026-12-12-run1.jsonl
"""
from __future__ import annotations

import json
import sys
from collections import Counter, defaultdict

import kit


def rows(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def readers(rs):
    for r in rs:
        if r["role"] in ("R0", "R1", "R2"):
            c = kit.CARDS[r["card"]]
            phase = 2 if r["role"] == "R2" else 1
            yield c, r["role"], kit.key(c, phase), kit.parse_answer(r["output"])


def sens_unknown_yes(c, k, ans, item):
    """S1: where the key is OPEN only because a mode is unknown, accept YES
    ("possible, since it may be CHANGE")."""
    return k[item] == "OPEN" and ans[item] == "YES"


def sens_j_unverified(c, role, k, ans, item):
    """S2: on day 2 of a main card, J's mode reaches the reader only as
    'unchanged' (no day-2 test of J), so accept OPEN for (b)."""
    return role == "R2" and c.kind == "main" and item == "b" and ans[item] == "OPEN"


def sens_day_unanchored(role, k, ans, item):
    """S3: on day 1, a note that never says it was written on day 1 leaves
    'later that day' unplaced, so accept OPEN for (a) and (b)."""
    return role == "R1" and item in "ab" and ans[item] == "OPEN"


def main(argv):
    rs = rows(argv[0])
    per_item = defaultdict(Counter)        # (role, item) -> correct/total
    groups = defaultdict(lambda: Counter())
    for c, role, k, ans in readers(rs):
        grp = f"{role} {c.kind}" + (f" {c.fmt}" if c.fmt else "")
        g = groups[grp]
        g["n"] += 1
        main_ok = ans == k
        s1 = all(ans[x] == k[x] or sens_unknown_yes(c, k, ans, x) for x in "abc")
        s12 = all(ans[x] == k[x] or sens_unknown_yes(c, k, ans, x)
                  or sens_j_unverified(c, role, k, ans, x) for x in "abc")
        s123 = all(ans[x] == k[x] or sens_unknown_yes(c, k, ans, x)
                   or sens_j_unverified(c, role, k, ans, x)
                   or sens_day_unanchored(role, k, ans, x) for x in "abc")
        g["key"] += main_ok
        g["S1"] += s1
        g["S1+S2"] += s12
        g["S1+S2+S3"] += s123
        for x in "abc":
            per_item[(role, c.kind == "main", x)]["n"] += 1
            per_item[(role, c.kind == "main", x)]["ok"] += ans[x] == k[x]
            if ans[x] != k[x]:
                per_item[(role, c.kind == "main", x)][f"{k[x]}->{ans[x]}"] += 1
    print("All three correct, by group (preregistered key, then post-hoc sensitivities):")
    print(f"  {'group':22} {'n':>3} {'key':>4} {'S1':>4} {'S1+S2':>6} {'S1+S2+S3':>9}")
    for grp in sorted(groups):
        g = groups[grp]
        print(f"  {grp:22} {g['n']:>3} {g['key']:>4} {g['S1']:>4} {g['S1+S2']:>6} {g['S1+S2+S3']:>9}")
    print("\nPer item, main cards (correct/total; errors as key->answer):")
    for (role, is_main, x), cnt in sorted(per_item.items()):
        if not is_main:
            continue
        errs = ", ".join(f"{k} {v}" for k, v in cnt.items() if "->" in k)
        print(f"  {role} ({x}) {cnt['ok']}/{cnt['n']}  {errs}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:] or ["results/2026-12-12-run1.jsonl"]))
