# Ledger: UTE Triadic Hinge v0.1, stages 001–003

Append-only, in the manner of a Third Record: entries are never edited or
deleted; a correction is a new entry that names the one it corrects. Newest
entries go at the bottom of each section.

Status labels: **proved within model**, **numerically observed within
model**, **conjecture**, **contradicted**, **physically validated**.

## Results register

| ID | Result | Status | Where |
|---|---|---|---|
| R-01 | a+h+b and a²+h²+b² are invariants of the triad ODE. | proved within model | derivations 001 §2 |
| R-02 | Eigenvalues 0, ±i√3ω; eigenvector (1,1,1) for 0. | proved within model | §3 |
| R-03 | Closed form: rotation about (1,1,1) at rate √3ω. The neutral-sum part is three equal amplitudes 120° apart; a nonzero sum adds s/3 to every channel; for ω > 0, h lags a by a third of a period. | proved within model | §4–5 |
| R-04 | Every orbit returns exactly to its start after 2π/(√3\|ω\|). The ODE cannot produce a state it has not already visited. | proved within model | §8 |
| R-05 | ω has no scale of its own: only ωτ appears. | proved within model | §7 |
| R-06 | Drift over τ = 100 at h = 0.01, ω = 1.3: Euler multiplies a²+h²+b² by 139 (predicted 137.968586627 relative change, measured the same to 12 digits); RK4 −1.58e−8 (predicted −1.58e−8); implicit midpoint and exact stepping, rounding only (below 1e−12). Every method keeps a+h+b to rounding. | fixed-step drift: proved within model (amplification factors) and numerically observed | §9; results/ute001.json |
| R-07 | Adaptive SciPy integrators drift by an amount set by their tolerance: RK45 −5.1e−2, −4.8e−4, −4.5e−8 at rtol 1e−3, 1e−6, 1e−10 over τ = 1000. | numerically observed within model | results/ute001.json |
| R-08 | Fitted convergence orders 1.03 (Euler), 2.00 (midpoint), 4.00 (RK4). | numerically observed within model | results/ute001.json |
| R-09 | Keeping the invariant is not the same as being accurate: implicit midpoint keeps a²+h²+b² exactly but ends 0.010 from the true state (phase lag), where RK4 ends 5e−7 away. | numerically observed within model | results/ute001.json |
| R-10 | At loose tolerance a higher-order adaptive method can drift more: DOP853 at rtol 1e−3 lost 25% of a²+h²+b² over τ = 1000, RK45 lost 5%. Not predicted beforehand. | numerically observed within model | results/ute001.json |
| R-11 | Three same-frequency sinusoids have Σu ≡ 0 and Σu² ≡ const iff the amplitudes are equal and the phases 120° apart. | proved within model | derivations 002 (c) |
| R-12 | Signed cancellation and constant model energy are independent: S = 0 with Q ≠ 0, and Q = 0 with S ≠ 0, both occur. Zero signed sum coexists with positive model energy. | proved within model | 002 (d) |
| R-13 | One-channel perturbations: \|S\| = 2A\|sin(δ/2)\|, \|Q\|/2 = A²\|sin δ\|; \|S\| = A\|ε\|, \|Q\|/2 = A²\|2ε+ε²\|/2. Sampled sweeps agree. | proved within model; sweeps numerically observed | 002 (e) |
| R-14 | Coupling asymmetry: skew-symmetry gives conservation of a²+h²+b²; equal (cyclic) couplings give the 120° pattern and, with skew-symmetry, conservation of a+h+b. Unequal skew keeps c·x instead of a+h+b. | proved within model | 002 (f) |
| R-15 | Geometric clock: total T0/(1−q) for 0<q<1; infinitely many cycles and unbounded phase before elapsed time T0/(1−q); nothing defined after it. | proved within model | 003 (a)–(b) |
| R-16 | Degree units fix no absolute frequency: every cycle count and phase depends on t/T0 only. | proved within model | 003 (c) |
| R-17 | Power-law clock T0(n+1)^(−p): finite total iff p > 1; random ratios in [q_lo, q_hi] ⊂ (0,1) give totals between the two geometric bounds. | proved within model | 003 (d) |
| R-18 | A time-varying rate ω(t) only re-times the triad along the same closed orbit; a varying clock adds no novelty. | proved within model | 003 (e) |
| R-19 | Spec, "global exact recurrence is a separate, unproven postulate": for the triad ODE taken alone, recurrence is a theorem (R-04), not a separate postulate. | contradicted, for this ODE alone; open for UTE with further ingredients | audit T-1 |
| R-20 | Physical validation of anything above. | none: nothing here can reach "physically validated" | — |

## Failures and revisions

Each entry: what happened, what kind of fault it was, what changed. A test
was never loosened just to pass; where a test changed, the entry says why
and whether the new test is weaker or stronger.

- **L-001** · 2026-11-29 · before any run. `neutral_sum_form` computed the
  starting phase with atan2(b − h, …); tracing the derivation gave h − b.
  Code fault, caught by tracing before running; fixed.
- **L-002** · first run of `symbolic.py`, 2 of 54 checks failed.
  (a) `geometric_partial_sum`: SymPy returned T0·Piecewise(…), and the check
  looked for a bare Piecewise. Check-code fault; now unwrapped with
  `piecewise_fold`. (b) `power_p=1/2_diverges`: SymPy leaves Σk^(−1/2)
  unevaluated rather than returning ∞, so "== oo" was False. Check-code fault;
  replaced by `Sum.is_convergent()`, which asks the actual question, and
  extended to p = 3/2 and 2 so the check now also confirms the convergent
  side. Stronger than before. The mathematics was not in question.
- **L-003** · while tracing numerics before writing tests. `first_return`
  reported 13.95 instead of the period 2.79: it took the global minimum over
  all later samples, which landed on the fifth return. Code fault; now takes
  the minimum within the first return window. Same pass: a state on the
  (1,1,1) axis reported a "return" at 3.21 from rounding noise; non-moving
  states now return 0.0 (documented).
- **L-004** · first test run, 6 of 212 failed in `test_geometric_partial_sums`.
  The test asserted S_N < T0/(1−q) strictly; once q^N is below rounding the
  two are equal in floating point. Test-design fault (expectation written
  before tracing the large-N case). Revised: S_N ≤ total always, and where
  q^N > 1e−12 the gap must equal T0 q^N/(1−q). Stronger: the gap's value is
  now checked, not just its sign.
- **L-005** · same run, `test_circulant_eigenvalues` failed. `sort_complex`
  orders by real part, and at ε = 0 the real parts are ±0 rounding noise, so
  the two lists were ordered differently. Test-design fault; now sorted by
  imaginary part. Same strength.
- **L-006** · before the first run (recorded for transparency, no failure).
  The circulant sum-decay test was given an absolute floor of 1e−12·max|x|,
  because the sum decays to ~2e−3 while |x| grows to ~20 for ε = 0.3, so a
  pure relative tolerance would compare rounding noise.
- **L-007** · before writing the p > 1 tail test. Tracing showed the summed
  tail for p = 3 at N = 10⁶ exceeds its analytic upper bound by 3e−16
  (rounding over a million terms). The test uses N = 1000 and `math.fsum`.
- **L-008** · first `run_all.py`: numpy booleans are not JSON-serializable.
  Code fault; a default encoder was added.
- **L-009** · first figures: titles and legends overlapped data, and in the
  asymmetry figure Matplotlib's offset axis magnified 1e−12 rounding until
  the conserved cases looked like they drifted. Replotted as change from the
  start on a shared scale per row. Numbers unchanged.
- **L-010** · mutation check after the suite passed: six deliberate bugs
  (non-skew typo in the right-hand side, flipped generator sign, period missing
  √3, phasor sum using 2φ, Zeno total off by 1e−6, phase ignoring cycle length)
  were each caught by 5 to 20 failing tests. The tests are not vacuous.

## Negative / Positive review

**Caveat first:** the spec asks for an independent Negative/Positive Ember
review. This one was written by the same session that wrote the code and
tests, so it is a self-review, not an independent one. An independent pass
(Ember, Sean, or another reader) is still owed.

**Negative (challenge first).**

1. Every positive result is a property of a linear rotation in three
   dimensions, of three-phase sinusoids, or of geometric series: textbook
   mathematics. Remove the WAS / IS / WILL BE labels and nothing changes. The
   results show the spec's mathematics is consistent; they do not show
   anything specific to UTE.
2. The ODE is periodic (R-04). It cannot carry inheritance, differentiation or
   novelty; those principles have no expression in it yet. A varying clock
   does not help (R-18).
3. The model energy is a definition with a free constant k; nothing links it to
   physical energy.
4. ω has no scale (R-05). There is no route from this ODE to a physical
   frequency, which closes the most obvious path toward stage 007.
5. The geometric clock has a finite-time singularity (R-15). As a physical
   clock it would have to say what happens at T0/(1−q); nothing in the model
   picks q or T0.
6. Self-review (caveat above).

**Positive (supported strengths).**

1. No error was found in the spec's mathematics: skew-symmetry, both
   invariants, eigenvalues ±i√3ω, the 120° equal-amplitude solution, the
   three-phase sums and the finite geometric total all check exactly.
2. The spec's own cautions hold up: signed zero is not zero energy (R-12);
   degrees are not seconds (R-16); Zeno accumulation is real (R-15); constant
   ω cannot give novelty (R-04).
3. The model separates cleanly into which assumption gives which property
   (R-14), which makes later changes easy to reason about.
4. The work is reproducible: seeded, versioned, every output hashed in the
   manifest, 212 tests, mutation-checked.

**Synthesis.** The triad ODE is a consistent and fully solved kernel: a
rotation about the (1,1,1) axis. Its use for UTE is as a fixed, well
understood baseline. Anything UTE-specific (novelty, inheritance, a physical
scale) has to come from something not yet in the model: the observer input
u_n of the information layer, a state-dependent or nonlinear generator, or
coupling to a spatial field. The next stage should say which of these is
proposed, and why, before it is built.

## Open questions and dissent

- **Q-1.** Is h the IS (hinge) channel? The mapping was inferred from the
  letter (audit S-03). No result depends on it.
- **Q-2.** What is meant to break the periodicity: observer input, a
  nonlinear or state-dependent generator, or something else?
- **Q-3.** Should a+h+b be conserved? The spec pairs it with the energy, but
  the two come from different assumptions (R-14). If the couplings can be
  unequal, the sum is not conserved.
- **Q-4.** For the clock: what would fix q and T0, and what happens at
  T0/(1−q)? Should contraction continue forever, or stop?
- **Q-5 (conjecture, not a claim).** The ODE is time-reversible: ω → −ω is the
  same as τ → −τ. Whether this has anything to do with the spec's
  "bidirectional verification loop" is unexamined; the spec itself calls that
  loop an algorithmic analogy, not physics.
- **Q-6.** An independent review is still owed (see caveat).

## Stages not started

UTE-004 to UTE-009 and the information layer (`history.py`) are not started,
as the handoff asks. They wait for review of the results above.
