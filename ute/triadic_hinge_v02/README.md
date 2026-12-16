# UTE Triadic Hinge v0.2: carrier, observer, novelty, descending clocks

An exploratory mathematical model, not a physical theory. v0.2 carries out
the Parliament's brief of 2026-11-29, relayed by Sean, after the Parliament
accepted v0.1's results (UTE-001 to UTE-003, `../triadic_hinge/`, merge commit
af26630). It stops for review before UTE-004.

The brief: (1) the difference between a repetitive carrier and evolving
information; (2) observer feedback and state-dependent coupling with energy
conserved; (3) the original model kept as a control; (4) tests for genuine
novelty, not just historical accumulation; (5) a comparison of descending
clock laws; (6) no G or Planck time; (7) independent tests, every failure
documented.

## What came out

Statuses and full statements: `docs/ledger.md`, `docs/scorecard.md`,
`docs/derivations.md`. The findings report for the Parliament is a separate doc.

- **Carrier versus information.** v0.1 is pure carrier (residual 2.6e−13).
  A 64-bit message rides on its rate with 0 errors while every state stays on
  v0.1's circle. Read by the carrier's own clock, different messages give
  identical records: information on a carrier needs a reference clock that
  does not ride with it. A large deviation from the carrier is not
  information: O2s deviates by 0.32 and is exactly periodic.
- **Feedback with energy conserved.** Every coupling turns the state, so
  a² + h² + b² is conserved exactly for any rule (drift: rounding only). Only
  couplings that re-time the carrier also keep a + h + b. *Proved within model.*
- **Genuine novelty.** Only observation in discrete events whose twist depends
  smoothly on what is read generates new information (the kicked top: 64 of
  64 starts chaotic, λ ≈ 0.98 per observation, 1.77 bits per observation).
  Continuous memoryless coupling cannot (Poincaré–Bendixson; proved/cited);
  an observer acting on its coarse record cannot (piecewise isometry, Buzzi
  2001); rigid feedback, an observer aligned with the carrier, and outside
  coins add nothing of their own; continuous memory feedback locked every
  start onto a still point (observed in 12 of 12 settings). History grows by
  one record per observation, but the information in it grows by ~0.006 bits
  per record for the passive recorder.
- **Descending clocks.** With the carrier on its own rate, every law whose
  ticks shrink toward zero stops generating (end rate below 0.002 bits per
  tick, against 1.37 for a constant clock); a floor keeps it alive (0.44).
  A carrier slaved to the clock makes every law leave the same record, bit for
  bit: a descent is visible only against a rate that does not descend.
- **Scorecard.** 28 of 30 preregistered predictions hit (10 of 10 theorem-based,
  18 of 20 guesses). Misses: memory feedback (predicted to generate; it locks)
  and the floored clock with kicks scaled to the tick (predicted to survive; it dies).
- **Failures.** 11 logged (L-v2-001 to L-v2-011), three of them real faults in
  instruments or records, each caught by a check and rerun.

## Not claimed

Nothing is physically validated. No units, no G, no Planck time, ħ or c
(`tests/test_forbidden.py` scans the code). The chaos found is the known chaos
of the kicked top. The review in the ledger is by the same session that built
the code; an independent review is still owed.

## Layout

| Path | What |
|---|---|
| `docs/plan.md` | plan, written before any code |
| `docs/preregistration.md` | thresholds and predictions, frozen and hashed before any model ran |
| `docs/assumptions.md` | assumptions added in v0.2, tensions, remaining degrees of freedom |
| `docs/derivations.md` | 13 hand proofs (SymPy unavailable here) |
| `docs/scorecard.md` | every prediction against its result (generated) |
| `docs/ledger.md` | failures and revisions, append-only |
| `src/rotations.py` | exact rotations; imports v0.1's `triad.py` read-only as the control |
| `src/models.py` | observers O1–O6 |
| `src/history.py` | append-only, hash-chained history |
| `src/carrier.py` | carrier fit, message on the carrier |
| `src/novelty.py` | instruments and reference systems |
| `src/descent.py` | clock laws |
| `src/exact_checks.py` | identities in exact rational arithmetic |
| `src/run_v02.py` | runs everything, writes `results/` |
| `src/figures_v02.py`, `src/score_prereg.py`, `src/mutation_check.py` | figures, scorecard, planted-bug check |
| `tests/` | 72 pytest tests |
| `results/` | JSON outputs, figures, logs, `manifest.json`, v0.1 hashes |

## Reproduce

Needs NumPy, SciPy, Matplotlib, pytest (versions in `results/manifest.json`).

    python3 -m pytest -q tests          # 72 tests, ~25 s
    python3 src/run_v02.py all          # every section, ~25 min on 2 cores
    python3 src/figures_v02.py
    python3 src/score_prereg.py
    python3 src/mutation_check.py       # 12 planted bugs, ~5 min

v0.1 must sit beside this folder as `../triadic_hinge/` (it is imported, not copied).

## Figures

- `v02_carrier_information.png`: a message on the carrier; residual by model
- `v02_novelty_classes.png`: exponent and new information per model, with verdicts
- `v02_portraits.png`: kicked shear (chaotic), coarse-record observer (no separation), continuous tilt (closed orbits)
- `v02_clocks.png`: information generated over 2,000 ticks by law; the frozen-map exponent against carrier angle
- `v02_accumulation.png`: compressed history size against number of records
