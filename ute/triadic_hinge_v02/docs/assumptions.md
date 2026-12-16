# Assumption audit: UTE Triadic Hinge v0.2

Builds on v0.1's audit (`../triadic_hinge/docs/assumptions.md`), whose S-01
to S-20 and B-01 to B-08 still apply. Below: what v0.2 adds. "Brief" means
the Parliament's v0.2 instructions relayed by Sean on 2026-11-29; "this
build" means a choice made by this session, not by the spec, the brief or
Sean.

## Introduced by this build

| ID | Choice | Why | Status |
|---|---|---|---|
| A-01 | Every coupling is a rotation, dx/dτ = n × x, n free to depend on state, memory or events | The brief asks for feedback with energy conserved; rotations are the general way to do that for E = \|x\|² (D-1). The observer steers and does no work. | definition |
| A-02 | Model energy E = a² + h² + b² (k = 1) | v0.1's S-06 with its free constant set to 1 | definition |
| A-03 | The observer reads u = (x·e)/\|x\| along an axis e | Simplest reading that does not depend on the size of x. Axes used: h (IS, if v0.1's unconfirmed Q-1 mapping holds), a − b (perpendicular to the carrier: the textbook kicked top), and the carrier axis (a control) | definition; e is a free choice |
| A-04 | Feedback turns the state about e by κ·u | The kicked-top form. Other laws (nonlinear in u, about other axes) are untested | definition |
| A-05 | Observations are instantaneous events between which the carrier runs | Needed to separate discrete observation (O3k) from continuous coupling (O2c) | definition |
| A-06 | Coarse record = signs of (a, h, b): 8 symbols | Interpretable and fixed for all models. Entropy measured on it is a lower bound to the true rate | definition |
| A-07 | Memory m is an exponentially weighted average of past x, timescale μ, feeding the axis as κm | One continuous history-dependent law. m is a record, not energy (spec: keep records separate from energy) | definition |
| A-08 | Verifier: rigid kick κ0 whenever the last L = 6 symbols repeat an earlier pattern | The spec's verification loop made concrete | definition |
| A-09 | Classes REPEAT / RHYME / IMPORTED / GENERATED, thresholds in `preregistration.md` | Separates novelty from history growth, from outside input, and from numerical drift | definition, frozen before runs |
| A-10 | Clocks start at T_0 = 1; carrier slaved (fixed angle per tick) or free (own rate); kicks fixed or proportional to the tick | The brief asks to compare descending laws; how a clock attaches is not in the spec | definition |
| A-11 | "Descending" read as tick lengths that shrink (v0.1's T0 qⁿ, q < 1) | Matches UTE-003. If the Parliament means the *rate* descends (ticks lengthen, like Sean's slowing ladder), that is the "ascending" row | **open: needs the Parliament's reading (Q-v2-3)** |
| A-12 | θ = π/2 per observation and κ = 6 as the main setting | Puts the kicked observer in the regime the literature calls globally chaotic. Chosen, not derived from UTE | free parameters |
| A-13 | Seeds: 20261129 for states; tangent and twin draws from separate streams | Reproducibility; separate streams after ledger L-v2-005 | definition |
| A-14 | No physical units; no G, no Planck time, no ħ, no c | Brief item 6; enforced by `tests/test_forbidden.py` | rule |

## Tensions the results expose

- **T-v2-1. Keeping a + h + b rules out generated novelty.** If the sum is
  conserved as well as the energy, the state is confined to v0.1's circle and
  the observer can only re-time the carrier (D-2, D-3). Information can then
  ride on the timing (shown with a message, 0 bit errors) but it has to come
  from outside. UTE has to choose: the hinge may tilt the axis (the sum moves),
  or novelty is imported, never made. This is v0.1's Q-3, now with a
  consequence attached.
- **T-v2-2. A continuous, memoryless observer cannot make novelty.** On the
  sphere of three amplitudes no continuous autonomous coupling is chaotic
  (Poincaré–Bendixson), and every one has a still point (hairy ball). The
  one continuous coupling with memory tried here (O5m) locked every state
  onto the carrier axis and stopped all motion. Novelty appeared only when
  observation came in discrete events whose effect depends continuously on
  what is read (O3k).
- **T-v2-3. A descending clock starves the observer unless it stops at a
  floor.** With the carrier on its own rate, shrinking ticks give the carrier
  no time to move between observations, and generation dies (D-10, clocks
  section). A floor f keeps it alive, but f is a new scale ratio with no
  justification yet, and it may not come from G or Planck time.
- **T-v2-4. A slaved descent is invisible.** If everything descends together,
  the records are identical under every law (D-9). A descent can only be
  tested against some rate that does not descend with it.

## Remaining degrees of freedom after v0.2

The observer's axis e; the feedback law (linear κu here); κ and θ; how
observations are scheduled; the record partition; the memory law and μ; the
clock law, its parameters and its floor f; slaved or free attachment; kick
scaling; whether a + h + b is conserved; and v0.1's own list (k, sign of ω,
initial state, coupling weights, the a/h/b ↔ WAS/IS/WILL BE mapping).
