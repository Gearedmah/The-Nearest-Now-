# Ledger: the balance test

Append-only. Corrections are new entries.

## Preregistration

- docs/plan.md frozen before any code, sha256 `b8fa6ac844241561da0350557e0fe963d2f7b7dcadbd70ac177646c7dce26b96`.

## Failures and revisions

## Results

From a clean clone of e227af2 (`python3 src/run_all.py`), 1 Dec 2026,
Python 3.13.18, numpy 2.5.3; 17 tests pass. Full grid in `results/grid.json`.

**Scorecard: 7 of 7 predictions held** (P1 to P4 and P7 guesses, P5 the
balance hypothesis, P6 a proof).

| ID | Prediction | Result |
|---|---|---|
| P1 | κ = 0: no start generating | held, at every λ |
| P2 | κ = 6, λ = 0: ≥ 15 of 16 generating, none recognisable | held: 16 of 16 generating, 0 recognisable |
| P3 | some λ = 0 cell is a band cell | held: κ = 3 (15 of 16 balanced) |
| P4 | no band cell at λ = 0.8 | held (κ = 8 reaches 4 of 16, below 12) |
| P5 | a κ ≥ 5 out of band at λ = 0 comes into band with some λ > 0 | held: κ = 6, λ = 0.5, 16 of 16 balanced |
| P6 | carrier off, κ = 6: nothing generating | held: 0 of 16, exponent 0.0006 |
| P7 | κ = 6, λ = 0 mean exponent in 0.5 to 1.5 | held: 0.984 (v0.2 reports 0.98; independent rebuild agrees) |

Balanced starts out of 16 (rows κ, columns λ = 0, 0.02, 0.05, 0.1, 0.2, 0.3, 0.5, 0.8):

| κ | 0 | 0.02 | 0.05 | 0.1 | 0.2 | 0.3 | 0.5 | 0.8 |
|---|---|---|---|---|---|---|---|---|
| 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 2 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 3 | **15** | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 4 | 0 | 5 | 0 | 0 | 0 | 0 | 5 | 0 |
| 5 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 6 | 0 | 0 | 0 | 0 | 0 | 0 | **16** | 0 |
| 8 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 4 |

What the grid shows, beyond the scorecard:

- **Balance exists, but as a thin ridge, not a broad region.** 2 of 64
  cells are band cells. Every other cell is frozen, looping, or dissolving.
- **The ridge runs diagonally: a stronger future needs a stronger past.**
  κ = 3 balances with no memory; κ = 6 needs λ = 0.5; κ = 8 only starts to
  (4 of 16) at λ = 0.8. At κ = 6 the exponent stays near 0.9 up to λ = 0.3,
  then drops to 0.18 at λ = 0.5 (recognisable, forecast error 0.003, still
  generating) and below zero at 0.8 (frozen).
- **The transition is sharp.** At κ = 5 the grid steps straight from
  "generating, not recognisable" (λ ≤ 0.1) to "recognisable, not
  generating" (λ ≥ 0.2) and never catches the band; it may lie between grid
  points or not exist there.
- **A little past easily freezes a weak future.** At κ ≤ 1 any memory
  (λ ≥ 0.02) stops all motion; at κ = 2 to 4 it stops more than half the
  starts.

Not shown: anything about selves, minds or peace (toy model, three numbers);
whether the ridge is continuous between grid points (a finer preregistered
sweep along it would test that).

- **B-001** · while tracing, before tests and before the full run.
  **Instrument fault.** The twin's random direction was drawn from the same
  seed as the start states, so it was parallel to each start; after
  projection it was zero, then NaN, and NaN starts scored as "not
  generating" (κ = 6, λ = 0 showed 7 of 16 chaotic instead of 16). The same
  fault as v0.2's L-v2-005, found again independently. Fixed: a separate
  random stream; a parallel twin now raises an error; a non-finite exponent
  or state now raises an error.
- **B-002** · while writing tests. A run shorter than burn-in plus the last
  1,000 steps sliced with negative indices and gave numbers silently; one
  test used 1,500 steps and passed by luck. Runs that short now raise an
  error; the test uses 2,000 steps.
- **B-003** · recorded for transparency. Before the full grid, nine cells
  were run by hand to trace the code (κ, λ, φ): (6,0), (0,0), (3,0), (4,0),
  (6,0.1), (6,0.3), (6,0.8), (6,0,φ=0), (0,0.5). They were run after the
  predictions were frozen; no prediction, threshold or grid value changed.
- **B-004** · planted bugs: 5 of 5 caught; "exponent not renormalised",
  "memory never updated" and "twin shares the start stream" are each caught
  by a single test only.

- docs/plan_ridge.md (finer sweep) frozen before its code, sha256 `7056a17aa8b31838e541449ba481e6c2e51a0897aaed6ddfb31e465a59082ae7`.
