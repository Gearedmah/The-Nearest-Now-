# Implementation plan: UTE Triadic Hinge v0.1, stages UTE-001 to UTE-003

Written 2026-11-29 by a Claude Code session, before any code, as the handoff
prompt in `spec/UTE_Triadic_Hinge_v0.1.md` asks. The spec was uploaded by Sean
on 2026-11-29; the file does not name its author. It is kept here unchanged
(sha256 `13eb9b37…d41cea`).

## Scope

In scope: UTE-001 (triad ODE), UTE-002 (three-phase sums), UTE-003 (clock
laws). Out of scope until the results below are reviewed: spatial PDEs (004),
source coupling and potential wells (005–006), any value of G (007), particles
and relativity (008–009), and the information/history layer (`src/history.py`
in the suggested layout). Nothing here claims physical meaning.

Nothing in Drive or elsewhere in this repo is changed by this work. All files
live under `ute/triadic_hinge/` on the session branch.

## Layout (follows the spec's suggestion; one deviation)

| Path | What |
|---|---|
| `README.md` | aims, equations, how to reproduce, non-claims |
| `spec/` | the v0.1 spec as received |
| `docs/plan.md` | this plan |
| `docs/assumptions.md` | every assumption: source, status, where used |
| `docs/derivations.md` | the analytic derivations (hand-written, each checked by SymPy) |
| `docs/ledger.md` | append-only: failures, revisions, dissent, open questions |
| `src/triad.py` | UTE-001: generator, closed form, integrators, invariants, recurrence |
| `src/phase.py` | UTE-002: phasor sums, perturbations, asymmetric couplings |
| `src/clock.py` | UTE-003: clock laws, partial sums, Zeno point, reparametrization |
| `src/symbolic.py` | SymPy proofs for all three stages |
| `src/run_all.py` | runs every experiment; writes `results/` |
| `tests/` | pytest: invariants, convergence, dimensional checks, negative controls |
| `results/` | raw JSON, figures, a manifest with versions, seed and git commit |

Deviation: the spec puts phase calculations in `triad.py`. They are in
`phase.py` instead so each stage has its own module. Nothing else moves.

## UTE-001: triad ODE

1. SymPy: show the generator is skew-symmetric; show d/dτ(a+h+b) = 0 and
   d/dτ(a²+h²+b²) = 0 identically; derive the characteristic polynomial and
   eigenvalues; derive the closed-form propagator exp(ωτM) and check that it
   solves the ODE.
2. Three independent solutions: the closed form (Rodrigues), `scipy.linalg.expm`,
   and SciPy's adaptive integrators. They must agree.
3. Integrators: explicit Euler, classical RK4, implicit midpoint (preserves the
   quadratic invariant exactly), exact exponential stepping, and SciPy RK45 /
   DOP853. Report the drift of both invariants for each; do not hide it.
   Compare measured drift with the drift each method's amplification factor
   predicts.
4. Convergence: global error against step size; fitted orders should come out
   near 1 (Euler), 2 (midpoint), 4 (RK4).
5. Controls: ω = 0 (nothing moves); nonzero-sum initial states (the sum is an
   offset, the rest still rotates); ω < 0 (reverses the direction); a state on
   the (1,1,1) axis (fixed point).
6. Recurrence: every orbit returns exactly to its start after 2π/(√3|ω|). Report
   that this model cannot produce novelty on its own.

## UTE-002: phase sums

1. SymPy and numerics: Σ A sin(θ + 2πj/3) = 0 and Σ (…)² = 3A²/2.
2. General three sinusoids at one frequency: the signed sum vanishes for all θ
   iff the phasor sum S = 0; the squared sum is constant iff Q = Σ A_j² e^{2iφ_j}
   = 0. Show both together force equal amplitudes and 120° spacing.
3. Sweeps: one channel's phase offset δ, one channel's amplitude change ε;
   analytic versus numerical size of the leftover oscillations.
4. Counterexamples that separate the ideas: S = 0 with Q ≠ 0 (signed sum
   cancels, squared sum still oscillates); Q = 0 with S ≠ 0.
5. Coupling asymmetry: (i) skew-symmetric with unequal weights (|x|² kept, the
   plain sum not kept, amplitudes and phases unequal); (ii) non-skew (neither
   invariant kept).
6. Keep three things apart in code and text: signed cancellation, constancy of
   the model energy, and anything a physical instrument would read.

## UTE-003: clock laws

1. Fixed ratio (geometric, T_n = T0 qⁿ) and varying ratio laws in separate
   functions: constant period (q = 1), geometric (0 < q < 1), expanding (q > 1),
   power law T0 (n+1)^(−p), and a seeded random ratio.
2. Sweeps over q and p; partial sums against closed forms; finite total duration
   T0/(1−q) for geometric contraction; the p > 1 threshold for power laws.
3. The Zeno point: cycle count and accumulated phase against accumulated
   duration, which blow up at T0/(1−q).
4. Dimensional check: rescaling T0 rescales every duration and leaves every
   cycle count and phase unchanged, so 360° per cycle fixes no absolute
   frequency.
5. Coupling a clock to the triad through a time-varying rate ω(t): show it only
   reparametrizes the same closed orbit.
6. No physical units anywhere.

## Status labels

Each result is labelled with one of the spec's statuses: proved within model,
numerically observed within model, conjecture, contradicted, physically
validated. Nothing in this stage can reach "physically validated".

## Stop point

After UTE-003 the work stops for review. The derivations, test output,
figures, failures and remaining free parameters are returned; 004 and later
are not started.
