# Plan: UTE Triadic Hinge v0.2

Written 2026-11-29 ~10:45 ET, before any v0.2 code. Built on v0.1 (stages
UTE-001 to UTE-003, merge commit af26630), whose mathematics the Parliament
accepted. UTE-004 is not started and waits for review of this stage.

## The brief (Sean, relaying the Parliament, 2026-11-29)

1. Investigate the difference between a repetitive carrier and evolving
   information.
2. Implement observer feedback and state-dependent coupling, keeping energy
   conserved.
3. Keep the original model as a control.
4. Test for genuine novelty, not just historical accumulation.
5. Compare alternative descending clock laws.
6. Do not use G or Planck time to calibrate anything.
7. Run independent tests, document every failure, report back before UTE-004.

## Ground rules carried over from v0.1

- v0.1 is not edited. Its source is imported read-only as the control, and
  its files are hashed (`results/v01_control_hashes.txt`) so anyone can check
  they are untouched.
- Everything is dimensionless. No physical units, no G, no Planck time, no
  ħ, no c. A test scans the v0.2 source for these and fails if any appear.
- Status labels as in v0.1: proved within model, numerically observed within
  model, conjecture, contradicted, physically validated (none can be).
- The ledger is append-only. Failures go in it, prominently.
- Model energy is E = a² + h² + b² (k = 1). It is a definition, not physical
  energy.

## Environment limits (known before starting)

- SymPy is not installed and package installs are blocked in this session.
  Proofs are written by hand in `docs/derivations.md` and checked with exact
  rational arithmetic (Python `fractions`) plus high-precision numerics. This
  is weaker than v0.1's SymPy layer and is recorded as such.
- This session can read the GitHub repository but cannot push. The v0.2 folder
  is delivered as a zip for Sean (or a Claude Code session) to commit.

## Approach

### A. Carrier versus information (brief item 1)

Definitions, fixed before any run:

- **Carrier**: the part of a trajectory predicted by one uniform rotation
  (fixed axis, fixed rate) fitted to it. The v0.1 triad is pure carrier.
- **Modulation**: the residual after removing the fitted carrier.
- **Information**: what the residual contains that the carrier cannot predict,
  measured as an entropy rate (bits per observation) of the coarse-grained
  record.

Tests: (1) v0.1 has zero residual; (2) a message carried by modulating the
carrier's rate can be read back exactly, while the state never leaves the
v0.1 circle, so information can ride on a repeating carrier without the
visited states ever changing; (3) the residual of each feedback model.

### B. Observer feedback with energy conservation (brief item 2)

Every coupling is a rotation of the state, dx/dτ = n × x, with axis n allowed
to depend on the state, on the observer's memory, or on observation events.
Since n × x is always perpendicular to x, the model energy is conserved
exactly for any n. The observer steers the state and does no work. Integrators
apply exact rotations, so energy is kept to rounding. An ordinary adaptive
integrator is run beside them so drift is reported, not hidden.

Observer models:

| ID | Observer | Couples by |
|---|---|---|
| O0 | none: v0.1 control (imported code) | carrier only |
| O1 | passive recorder | records, no feedback (accumulation-only null) |
| O2s | continuous, rate depends on state, axis fixed | keeps both invariants |
| O2c | continuous, axis tilts with the state | keeps energy only |
| O3k | kicked: at each observation, twist about the observed axis by an angle proportional to what it saw | discrete events, continuous dependence |
| O3q | kicked, but the twist uses only the coarse record (finite resolution) | discrete events, record-only dependence |
| O4v | verifier: a rigid kick only when the recent record repeats an earlier pattern | history-dependent, rigid |
| O5m | continuous memory: the axis follows a running memory of past states | history-dependent, continuous |
| O6r | random kicks from outside | imported randomness (control) |

### C. Novelty versus accumulation (brief item 4)

Four classes, decided by instruments, not by labels:

- **REPEAT**: the state returns exactly (periodic).
- **RHYME**: never returns exactly, but generates no new information (zero
  entropy rate, zero Lyapunov exponent). The spec's "history may rhyme".
- **IMPORTED**: positive entropy rate, but it comes from outside input. Twin
  runs fed the same input do not separate.
- **GENERATED**: new information produced by the dynamics itself: twin runs
  from nearly the same state, with the same (or no) input, separate
  exponentially.

Historical accumulation alone (O1) must score as REPEAT for its state, and its
record's compressed size must grow only like log N. Any instrument that calls
O1 novel is broken. A second negative control: v0.1 integrated with a loose
ordinary integrator, whose numerical drift could fake novelty.

Instruments, each checked first on systems with known answers (logistic map,
rational and irrational circle rotations, fair coin, Chirikov standard map):
maximal Lyapunov exponent by two independent methods (twin separation, and
exact tangent map with QR), block-entropy rate, Lempel–Ziv complexity,
compression growth, and exact/approximate recurrence.

Thresholds are calibrated on the references, then frozen in
`docs/preregistration.md`, with predictions for every UTE model, before any
UTE model is run. The file's sha256 is recorded before the runs.

### D. Descending clock laws (brief item 5)

Laws: constant (control), geometric qⁿ, power (n+1)^(−p), floored geometric
f + (1 − f)qⁿ, stretched exponential exp(−λ n^β). All in units of T0. Compared
on: finite total (Zeno point), what is defined after it, and, new in v0.2,
whether novelty survives the descent when the clock times the observer's
kicks. Two attachments: the carrier slaved to the clock (fixed phase per tick)
and the carrier free (its own rate). Two kick scalings: fixed per observation,
and proportional to the tick length.

### E. Independent tests (brief item 7)

- Two independent implementations for each key number (Lyapunov two ways;
  energy checked by direct sum and by orthogonality of the step matrix;
  carrier fit against v0.1's closed form).
- Reference systems with known answers for every instrument.
- Preregistered predictions and thresholds, hashed before the runs.
- Planted-bug mutation check after the suite passes.
- An independent reviewer is still owed (Ember or another Parliament member):
  this session reviews its own work, and says so.

## Deliverables

`README.md`, `docs/plan.md` (this file), `docs/assumptions.md`,
`docs/derivations.md`, `docs/preregistration.md`, `docs/ledger.md`, `src/`,
`tests/`, `results/` (JSON, figures, manifest with hashes), and a findings
report for the Parliament.
