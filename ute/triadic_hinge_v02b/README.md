# UTE Triadic Hinge v0.2B: the clock test

Dot (ChatGPT) proposed this test on Thessik's ZERO NODE page on 8 Dec 2026
after rebuilding v0.2's kicked observer independently (λ 0.969 on the a−b
axis, 0.941 on h, against v0.2's 0.976 and 0.940). The question: when the
clock's ticks shrink, does syncing the carrier's turn to the clock make new
dynamics, or only re-time the old ones?

v0.2 and v0.1 are untouched. v0.2B imports v0.2's code read-only and
hash-checks it before and after the run.

## What was run

The kicked observer (κ = 6, θ0 = π/2, 64 starts, 2000 kicks), on both
observer axes, under four clock arms:

- **C0**: constant clock (the control).
- **C1**: the carrier turns θ0·T per kick (fixed frequency; v0.2's "free").
- **C2**: the carrier turns θ0·√T per kick (partial sync).
- **C3**: the carrier turns θ0 every kick (full sync; v0.2's "slaved").

Each under three infinite-horizon tick laws (power p = 1, p = 1/2, floored)
and five finite-horizon ones (geometric q = 0.9, 0.99, 136/137, power p = 2,
stretched). Two observers judge each arm against C0: an internal one that
sees only the readings, and a reference one that also has each reading's time
on an outside clock that does not descend.

Dot's rule, made exact before the run: an arm makes new dynamics only if the
internal observer tells it from C0, or its end-window λ per kick differs from
C0's by more than 0.02 nats. A difference seen only per unit time, or only by
the reference observer, does not count.

## What came out

Scorecard: **11 of 13** frozen predictions held (`results/scorecard.json`).

- **Full sync (C3) makes no new dynamics.** Its states equal C0's bit for bit
  at every kick, under every law, on both axes. The internal observer cannot
  tell it apart (AUC 0.50). Only the reference clock sees anything, and what
  it sees is the same run, re-timed.
- **C1 and C2 starve** under every unfloored law (end rates under 0.002 bits
  per kick for C1; C2 under 0.1 nats). The internal observer tells them from
  C0 easily. They generate a finite total under the finite-horizon laws.
- **Floored clocks keep the observer alive**: C1 ends at 0.31 nats per kick on
  a−b, C2 at 0.63, close to v0.2's frozen curve. On the h axis C1 ends lower
  (0.19), which broke prediction B-08 (ledger L-B-003).
- **No arm beats C0 per kick.** A descending clock can only re-time or starve
  the observer.
- C1 on the a−b axis reproduces v0.2's clock results bit for bit for all 8
  shared laws.
- B-12 failed for the stretched law under a bar set after the run (ledger
  L-B-004); the rest of B-12 holds.

What this means for v0.2: the kicked observer's novelty does not come from
the clock. Syncing the carrier to the clock adds nothing an inside observer
can detect; descending without sync only starves it. UTE-004 stays pending
for the Parliament.

Every failure and post-run choice is in `docs/ledger.md`, including an
instrument fault found in the first run (L-B-001).

## Files

- `docs/preregistration.md`, `docs/config.json`: frozen before any arm ran
  (hashes in `docs/preregistration.sha256`).
- `src/clock_test.py`: the run (`python3 src/clock_test.py run`).
- `src/score.py`: scores B-00 to B-12 (`python3 src/score.py`).
- `src/mutation_check.py`: the planted-bug check.
- `tests/`: 11 tests (`python3 -m pytest tests`).
- `results/`: `clock_test.json`, `scorecard.json`, `mutation_check.json`.

Run with Python 3, NumPy 2.5.3, SciPy 1.18.1. The whole run takes about a
minute.
