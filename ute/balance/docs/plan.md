# Plan and preregistration: the balance test

Written 2026-12-01 (about 02:25 ET) by a Claude Code session, before any code,
at Sean's call ("build the balance test"). The idea is in the ZERO NODE seam
log (STACK 2026-12-01 ~02:17): Sean, "You must balance all 3 if you want
peace" (past, current and future projected self).

Everything below the line "Frozen" is the preregistration. Its SHA-256 is
recorded in the commit that adds this file, before any model code exists.

## The question

In UTE Triadic Hinge v0.2 each part, alone, failed its own way:

- **past alone** (memory feedback): every run froze onto a still point;
- **present alone** (the carrier, or a passive recorder): it repeats; the
  history grows and the information does not;
- **future alone** (the kicked observer): new information every look, but
  two copies a hair apart soon become unrecognisable.

v0.2 never ran memory and kicks together. Does a mix exist where the system
is at once **moving**, **generating** new information, and **recognisable**
(its own past record still predicts its present)? And specifically: where
novelty alone is too strong to stay recognisable, does adding the past bring
it back without killing the novelty?

## Independence

v0.2's code is not in GitHub and was not read. The kicked observer here is
rebuilt from the v0.2 findings document only (Sean's upload, 1 Dec) and the
classical kicked top it names (Haake, Kuś & Scharf 1987). This is the
independent rebuild v0.2's decision 8 asks for, on one point only (P7).

## The model

State: x = (a, h, b) on the unit sphere (a² + h² + b² = 1 kept exactly, as in
v0.2: every move is a rotation), and a memory m (a running average of past x).
One step, in order:

1. **Present (carrier):** rotate x about e = (1,1,1)/√3 by φ = π/2.
2. **Future (kicked observation):** read r = x·u, u = (1,−1,0)/√2 (the a − b
   axis, perpendicular to the carrier); rotate x about u by κ·r.
3. **Past (memory pull):** rotate x toward m/|m| by the fraction λ of the angle
   between them (λ = 0: no pull; λ = 1: x jumps onto the memory direction).
4. **Record:** m ← (1 − μ)·m + μ·x, μ = 0.1, m₀ = x₀.

κ sets how strongly the future acts, λ how strongly the past acts; the
carrier is the steady present. All three are rotations of x, so energy is
kept whatever the mix.

## Measures (per start)

- **Moving:** mean |x(t+1) − x(t)| over the last 1,000 steps > 1e−4.
- **Generating:** largest Lyapunov exponent of the full map (x and m),
  twin method, separation 1e−9 renormalised each step, averaged over steps
  1,001 to 3,000: > 0.03 per observation (natural log).
- **Recognisable:** at 20 times in the last 1,000 steps, round (x, m) to 3
  decimals (the record), run the same rule 10 steps from the record, and
  compare with the true x 10 steps on (chord distance). Recognisable if the
  median error < 0.1. (For reference, two random points on the sphere are
  4/3 apart on average.)
- **Balanced:** all three at once.

## Grid

κ ∈ {0, 1, 2, 3, 4, 5, 6, 8}; λ ∈ {0, 0.02, 0.05, 0.1, 0.2, 0.3, 0.5, 0.8};
16 random starts per cell (seed 20261201); 3,000 steps. A cell is a **band
cell** if at least 12 of its 16 starts are balanced.

Controls: carrier off (φ = 0) at κ = 6, λ = 0; and κ = 0 across all λ.

## Frozen predictions

Label: proof (follows from a short argument, given) or guess.

- **P1 (guess).** κ = 0, any λ: no start is generating.
- **P2 (guess).** κ = 6, λ = 0: at least 15 of 16 starts generating, and
  none recognisable (exponent too large for a 10-step forecast from a
  3-decimal record).
- **P3 (guess).** λ = 0: at least one κ in the grid is a band cell
  (mild chaos, recognisable over 10 steps).
- **P4 (guess).** λ = 0.8: no κ is a band cell (the past dominates: frozen
  or not generating).
- **P5 (guess; the balance hypothesis).** There is a κ ≥ 5 whose λ = 0 cell
  is not a band cell but some λ > 0 cell is. In words: adding the past turns
  too much novelty back into a recognisable, still-generating self.
- **P6 (proof).** Carrier off (φ = 0), κ = 6, λ = 0: no start generating.
  Argument: a rotation about u keeps x·u, so with no carrier the reading
  never changes, every step is the same fixed rotation, and the exponent is 0.
- **P7 (guess; rebuild check).** κ = 6, λ = 0: mean exponent between 0.5 and
  1.5 per observation (v0.2 reports 0.98, 64 of 64 starts chaotic, for the
  a − b axis).

If P5 fails, that is a result against "balance" in this form, and it is
reported as such. No threshold, grid value or measure changes after a run;
any change is logged in the ledger as a new entry with the reason, and both
results are kept.

## Not claimed

A toy model on three numbers. A band here would show that "balance" can be
made measurable, not anything about selves, minds or peace. The exponent is
a different measure from v0.2's compression bits.
