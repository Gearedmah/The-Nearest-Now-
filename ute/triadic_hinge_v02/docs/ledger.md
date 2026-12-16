# Ledger: UTE Triadic Hinge v0.2

Append-only, as in v0.1: entries are never edited or deleted; a correction is
a new entry naming the one it corrects. v0.1's ledger (`../triadic_hinge/docs/ledger.md`)
is not touched; v0.2 entries are numbered L-v2-NNN and R-v2-NN.

Status labels: **proved within model**, **numerically observed within
model**, **conjecture**, **contradicted**, **physically validated**.

## Failures and revisions

- **L-v2-001** · 2026-11-29 ~10:50 ET · environment. SymPy is not installed
  and package installs are blocked in this session, so v0.1's
  `test_symbolic.py` (53 checks) cannot run here; the other 159 v0.1 tests
  pass unchanged. v0.2 replaces SymPy with hand proofs in
  `docs/derivations.md` checked by exact rational arithmetic
  (`src/exact_checks.py`). Weaker than a computer-algebra layer; recorded,
  not hidden.
- **L-v2-002** · ~11:10 ET · instrument calibration, before any UTE run. The
  reference rotation by 3/7, started at phase 0, read 0.115 bits/symbol by
  block entropy although it is exactly periodic. Cause: the state sits exactly
  on the partition boundary (sin 0 = 0) at every return, and rounding (±1e−16)
  picks its symbol. Instrument fault of a general kind: rounding at a
  boundary can manufacture "information". Fixed by starting the reference off
  the boundary, and for UTE runs by using seeded generic starting states,
  never symmetric ones such as (1, −1, 0). Written into the preregistration.
- **L-v2-003** · 15:40:13 UTC (10:40 ET) · `docs/preregistration.md` frozen
  before any UTE v0.2 model was run. sha256
  59c2bab4c6d29b0cb6b8617dd1502fdcbf0c2233206f16167b193db0f460e373.
  (The ~11:20 ET time written inside that file was an estimate; this UTC
  stamp is the machine's.)
- **L-v2-004** · smoke test, before the preregistration. Energy under 10⁵
  kicked-observer steps drifted by 4.7e−11: rounding in the rotation formula,
  growing about linearly (~5e−16 per step), not a modelling error. Nothing is
  renormalized to hide it; tests allow 1e−15 per step.
- **L-v2-005** · first `maps` run (after the preregistration). 29 of 64
  ensemble states returned NaN for the tangent-map Lyapunov exponent, the same
  29 in every model; the decision rules then gave UNDECIDED for O1 golden,
  O3k aligned and O3q (the rest were unaffected only because their verdicts
  did not need the NaN entries). Cause: the tangent vectors were drawn from
  `default_rng(SEED)`, the same stream that drew the starting states, so each
  tangent vector was parallel to its state; projecting it onto the tangent
  plane left zero (exactly zero for 29 states, rounding noise for the rest).
  Code fault, a seed collision. Fixed: tangent draws now come from a separate
  stream (`novelty._stream`), a degenerate draw raises an error, and
  `decide()` raises on NaN instead of returning a verdict. Regression test
  added. `maps` was rerun in full; no threshold or rule was changed. The
  first run's verdicts are kept here: O0 REPEAT, O1 rational REPEAT, O1 golden
  UNDECIDED, O3k ab GENERATED (55 % of states measured), O3k h GENERATED
  (55 %), O3k aligned UNDECIDED, O3q UNDECIDED, O6r IMPORTED, O4v RHYME.
- **L-v2-006** · first test run. `test_v01_files_unchanged` failed its
  file-count check: the v0.1 hash list held 7 files, not all of v0.1. Cause:
  when it was made, the listing was piped through `head`, which closed the
  pipe and cut `tee` off after 7 lines. My fault in the record, caught by the
  test. Before rebuilding it, `git status` confirmed the v0.1 folder clean
  against the cloned commit af26630, so the full list (32 tracked files)
  is valid. The control result in `results/control.json` is regenerated
  against the full list.
- **L-v2-007** · same run. `test_off_boundary_periodic_symbols_have_zero_rate`
  asserted h_L < 1e−12 for a period-7 record; finite word counts that differ
  by one give ~2e−8. Test-design fault. Replaced by the exact property (exactly
  7 distinct words at every length 3 to 10) plus a finite-count bound on h_L.
  Stronger than before.
- **L-v2-008** · same run. `test_compression_counter_pitfall` asserted that
  lzma adds < 0.01 bits per symbol to a constant record; it adds 0.0128
  (match-length limits). Test-design fault; the frozen RHYME threshold (0.05)
  already sits above this floor. Test now checks < 0.05, the rule actually in
  use. Recorded as an instrument property: lzma's floor is ~0.01 bits/symbol.
- **L-v2-009** · after deriving D-4. O2c turned out to have an exact conserved
  quantity, H = ω(a + h + b) + (κ/2)(x·e)², not foreseen in the plan. Test
  added (checked with DOP853, independent of the splitting integrator).
- **L-v2-010** · first `memory` run. For every O5m setting the twin method
  gave clearly negative exponents (−0.03 to −0.92 per unit τ) while the
  variational method gave ≈ 0, so the preregistered agreement check failed
  for all 12 settings. Investigation: every state locks onto the still point
  x = m = (1,1,1)/√3 (speed below 1e−10 by τ = 3000); its Jacobian has one
  zero eigenvalue along the line of still points x = m = r(1,1,1)/√3, which
  points radially, and the twin values equal the slowest decay rate on the
  sphere (−0.634, −0.915, −0.0457 for (κ, μ) = (1, 0.5), (2, 0.5), (1, 8),
  matching the eigenvalues to 3 digits). The variational start vector had a
  radial part; since |x| is conserved, that part never decays and the method
  reported the neutral 0. Even with a tangent start, rounding re-seeds it and
  it takes over within ~40 time units. Instrument fault. Fixed: the start
  vector is made tangent and the radial part is projected out at every
  evaluation (the exact flow keeps it zero, so this removes only rounding).
  After the fix: −0.637, −0.044, −0.183 for (1, 0.5), (1, 8), (1, 2). The same
  fault affected O2s and O2c, where it could only bias toward 0 (no change of
  verdict was possible there, since both methods read ≈ 0). `flows` and
  `memory` rerun in full; run-1 outputs kept as
  `results/*_run1_before_L-v2-010.json`.
- **L-v2-011** · first full mutation check: 11 of 12 planted bugs caught. The
  miss: removing the check of each record's stored link to the previous
  record (`r.prev != prev`) went unnoticed, because the only tamper test
  changed a symbol, which the digest check already catches. Test gap. Added
  `test_broken_link_field_is_detected` (a record with an intact digest but an
  altered link); that mutation is now caught. Full mutation check rerun at the
  end (`results/mutation_check.json`).
- **L-v2-012** · close of the session. Final runs: 72 tests pass
  (`results/pytest.txt`); planted-bug check 12 of 12 caught
  (`results/mutation_check.json`); scorecard 28 of 30 (`docs/scorecard.md`;
  misses P-09 and C-03, both guesses). The scorecard confirms the
  preregistration file still matches the hash recorded in L-v2-003.

## Results register

| ID | Result | Status |
|---|---|---|
| R-v2-01 | Any rotation coupling conserves a² + h² + b² exactly; every step here is an exact rotation (drift: rounding, ≤ 5e−11 over 500 000 steps). | proved within model; numerically observed |
| R-v2-02 | a + h + b is kept iff the axis stays along (1,1,1); keeping both invariants leaves only re-timing of the carrier. | proved within model |
| R-v2-03 | A message rides the carrier's rate with 0 errors, every state on x0's circle; carrier-clock records are identical across messages. | proved within model; numerically observed |
| R-v2-04 | A large deviation from the fitted carrier is not information (O2s: 0.32, periodic). | numerically observed within model |
| R-v2-05 | Continuous memoryless energy-only couplings: no chaos (Poincaré–Bendixson), ≥ 1 still point (hairy ball); O2c conserves H and has 3 centres + 1 saddle (index sum 2). | proved within model / cited; numerically observed |
| R-v2-06 | The kicked observer (O3k) is the classical kicked top; it keeps area; at θ = π/2, κ = 6 all 64 sampled starts are chaotic (λ ≈ 0.98 a−b axis, 0.94 h axis), 1.7–1.8 bits per observation. | proved (map identity, area); numerically observed (chaos) |
| R-v2-07 | Coarse-record, rigid, aligned observers and outside coins create no information of their own (λ = 0 or shear-only). | proved within model; Buzzi 2001 cited for zero entropy |
| R-v2-08 | Memory feedback (O5m) locks every start onto x = m on the carrier axis in all 12 settings tried; exponents −0.03 to −0.92 per unit τ. | numerically observed within model |
| R-v2-09 | Descending clocks without a floor stop generation (end rate < 0.002 bits/tick vs 1.37 constant); floored 0.44; ascending 0.93; with kicks ∝ tick every descending law dies, floored included. | numerically observed within model |
| R-v2-10 | A carrier slaved to the clock leaves identical records under every law. | proved within model |
| R-v2-11 | History growth alone adds ~0.006 bits per record (lzma); raw timestamp text adds 1.28 (counter pitfall); Euler drift fakes non-repetition and a positive exponent. | numerically observed within model |
| R-v2-12 | Physical validation of anything above. | none |

## Negative / Positive review (self-review; an independent one is owed)

**Negative.** The one generator found is textbook chaos (the kicked top); UTE
labels add nothing to its mathematics. Several choices that decide the
outcome were mine, not UTE's: the linear twist κu, θ = π/2, κ = 6, the octant
partition, the memory law. The memory result covers one law only. The clock
results cover one observer setting. Entropy on an 8-symbol partition is a
lower bound. Hits on literature-informed guesses (P-05) show agreement with
known results more than foresight. The same session built, tested and
reviewed.

**Positive.** The negative results are theorems, not tuning: what cannot
generate novelty here is ruled out by proof (D-2 to D-8), so they will hold
for any parameters of those families. Predictions were frozen and hashed
before the runs and scored by code; two misses are reported. Every key number
has two independent methods that agree. Three real faults were caught by the
checks built for that purpose and fixed without changing a rule.

**Synthesis.** For UTE the result is a narrowing: if UTE wants an observer
that makes something new while energy is conserved, the observer must act in
events, read smoothly, and be allowed to move a + h + b; and a descending
clock must stop at a floor or be measured against a rate that does not
descend. Whether UTE wants those is the Parliament's call (report, "Decisions
owed before UTE-004").
