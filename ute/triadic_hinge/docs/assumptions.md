# Assumption audit

Every assumption used or set aside in UTE-001 to UTE-003, with where it comes
from and its standing. "Spec" means `spec/UTE_Triadic_Hinge_v0.1.md` as
received on 2026-11-29; quoted provenance is the spec's own wording. "This
build" means a choice made by the Claude Code session that wrote this code,
not by the spec.

Status labels (from the spec): **proved within model**, **numerically
observed within model**, **conjecture**, **contradicted**, **physically
validated**. Two more are used for things that are not claims:
**definition** (a choice that makes the model concrete) and **deferred** (not
used at this stage).

## From the spec

| ID | Assumption | Source | Status | Used in |
|---|---|---|---|---|
| S-01 | Progression parameter τ is dimensionless. | Spec, Initial mathematics | definition | 001–003 |
| S-02 | The state is three real signed amplitudes a, h, b. | Spec | definition | 001–002 |
| S-03 | a ↔ WAS (Block A), b ↔ WILL BE (Block B), h ↔ IS (the hinge). | Spec names Block A and Block B; h = IS is **inferred by this build** from the word "hinge". Needs confirming. | definition (unconfirmed mapping) | labels only; no result depends on it |
| S-04 | Dynamics: da/dτ = ω(b−h), dh/dτ = ω(a−b), db/dτ = ω(h−a), with constant ω. | Spec | definition | 001 |
| S-05 | The three couplings are equal. | Implicit in S-04 | definition; relaxed in 002 | 001, 002 |
| S-06 | Model energy E = k(a²+h²+b²), k > 0. | Spec | definition; **k is unconstrained**; identification with physical energy is not established | 001–002 |
| S-07 | Three equal amplitudes 120° apart is a symmetry choice. | Spec | definition | 002 |
| S-08 | 120° phase separation is not the angle between three perpendicular planes. | Spec | note (no test needed) | 002 |
| S-09 | Zero signed amplitude does not mean zero energy or imply gravity. | Spec | proved within model for the first half (see 002); the second half is out of scope | 002 |
| S-10 | Clock law T_n = T0 qⁿ, 0 < q < 1. | Spec: "suggested by the assistant, not established by the conceptual architect" | **conjecture**; q and T0 have no justification yet | 003 |
| S-11 | If T_n is a physical duration, the sum is finite (Zeno-type accumulation). | Spec | proved within model (003) | 003 |
| S-12 | A 360° cycle is phase, not seconds; no absolute frequency from degree units. | Spec | proved within model (003 scale covariance) | 003 |
| S-13 | The ODE at constant ω is periodic and cannot by itself guarantee novelty. | Spec | proved within model (001) | 001 |
| S-14 | Bounded infinity [−r, r], r = r0 eˢ. | Spec, Conceptual architecture | deferred | — |
| S-15 | Conservation, inheritance, differentiation, verification principles. | Spec | only conservation appears (as the ODE invariants); the rest deferred | 001 |
| S-16 | "History may rhyme"; global exact recurrence is a separate, unproven postulate. | Spec | see tension T-1 below | — |
| S-17 | Information layer A_{n+1} = T(A_n, u_n), append-only history. | Spec | deferred (not in 001–003) | — |
| S-18 | Gravity candidate (K, ψ, G_candidate, ħω0 ansatz). | Spec | deferred to 005–007; untouched | — |
| S-19 | Spatial architecture (great circles, torus, hinge, density separation). | Spec | deferred to 004 | — |
| S-20 | Particle analogy (udd, uud, electron). | Spec | deferred to 008 | — |

## Introduced by this build

| ID | Choice | Why | Status |
|---|---|---|---|
| B-01 | Integrators: explicit Euler, classical RK4, implicit midpoint, exact exponential stepping, SciPy RK45 and DOP853. | Spans "ordinary" methods (Euler, RK4, adaptive) and invariant-preserving ones (midpoint, exponential), as 001 asks. | definition |
| B-02 | Step sizes, horizons, tolerances are fixed in `src/run_all.py` (`CONFIG`) and recorded in `results/manifest.json`. | Reproducibility. | definition |
| B-03 | Asymmetric skew coupling: generator [c]×, the cross-product matrix of weights c = (c1, c2, c3). Equal weights give the spec's model. | A family for 002's "coupling asymmetry" that keeps skew-symmetry. Not in the spec. | definition |
| B-04 | Non-skew perturbation: da/dτ = ω(b − (1+ε)h), and cyclically. | A family that breaks skew-symmetry. Not in the spec. | definition |
| B-05 | Varying clock laws: power law T0 (n+1)^(−p); seeded random ratio q_n ~ U[q_lo, q_hi]; expanding q > 1 as a control. | 003 asks for varying ratios; the spec names none. | definition |
| B-06 | Clock-to-triad coupling through a time-varying rate ω(t). | One way to make the clock act on the triad. Not in the spec. | definition |
| B-07 | Random seed 20261129 for every random choice. | Reproducibility. | definition |
| B-08 | Durations are in units of T0; no seconds anywhere. | Spec: no physical units until justified. | definition |

## Tensions found while auditing

- **T-1. Recurrence is not a separate postulate inside this ODE.** The spec
  calls global exact recurrence "a separate, unproven postulate" and says
  history "may rhyme". In the triad ODE at constant ω every orbit returns
  exactly to its start after 2π/(√3|ω|) (proved in 001). So within this model,
  exact recurrence is forced, not postulated. Any novelty has to come from
  something outside the ODE (the observer input u_n, a varying generator, or
  nonlinearity). A varying clock does not help (003, B-06).
- **T-2. ω carries no scale.** Only the product ωτ appears in the solution, so
  ω can be absorbed into τ; only its sign (the direction of circulation) is
  meaningful. This matters for 007: the spec's physical ω0 cannot be read off
  the ODE's ω, as the spec already warns.
- **T-3. The sum invariant depends on equal couplings; the energy invariant on
  skew-symmetry.** With unequal skew weights c, a+h+b is no longer conserved
  (c·x is), while a²+h²+b² still is. So the two invariants the spec pairs come
  from different assumptions (S-05 and S-04's skew form).

## Remaining degrees of freedom after 001–003

What the model still leaves open, none of it fixed by anything here:

1. The energy normalization k (S-06).
2. The scale of ω (absorbed into τ, T-2); only sign(ω) matters.
3. The initial state: three numbers, equivalently the sum s, the radius |x⊥|
   and a starting phase.
4. The coupling weights, if unequal couplings are allowed (B-03, B-04).
5. The clock law family and its parameters: q and T0 for geometric; p for the
   power law; any other ratio sequence.
6. How a clock is attached to the triad (B-06 is one choice of many).
7. The mapping of a, h, b to WAS, IS, WILL BE (S-03).
