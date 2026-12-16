# Derivations: UTE Triadic Hinge v0.2

Hand proofs (SymPy is unavailable here: ledger L-v2-001). Each identity that
can be checked exactly is checked on many rational inputs in
`src/exact_checks.py` (E-numbers). "Cited" means the result is a published
theorem used, not proved, here.

Notation: x = (a, h, b), 1 = (1, 1, 1), n̂ = 1/√3, E = |x|², s = a + h + b.
v0.1's flow is dx/dτ = ω 1 × x: a rotation about n̂ at rate √3ω.

## D-1 Every rotation coupling conserves energy

For any axis n (constant or depending on x, memory, or time),
dE/dτ = 2 x · (n × x) = 0, since a scalar triple product with a repeated
vector vanishes. Each numerical step used in v0.2 is an exact rotation
(Rodrigues), so E is kept to rounding. *Proved within model.* (E-1, E-2, E-11)

## D-2 Which couplings keep a + h + b

ds/dτ = 1 · (n × x) = x · (1 × n). This is zero for every x if and only if
1 × n = 0, i.e. n is parallel to (1, 1, 1). So a coupling that only changes
the carrier's rate keeps s; any coupling that tilts the axis changes s.
*Proved within model.* (E-3) This answers part of v0.1's Q-3: requiring both
invariants means the observer may only re-time the carrier.

## D-3 Both invariants kept: only repetition, and timing

With s and E fixed, the state lies on a circle (plane ∩ sphere). An
autonomous continuous flow on a circle is φ' = f(φ): if f has no zero the
motion is periodic with period ∮ dφ/|f|; if it has zeros every orbit rests at
or approaches a still point monotonically. No positive entropy is possible.
*Proved within model.* Applies to O2s, whose period is computed by quadrature
and matched by stepping (tests). With outside input, the phase can carry any
message (D-13), but the set of visited states is the same circle whatever
the message: the information is in the timing only.

## D-4 Energy only, continuous, memoryless: no novelty, and a still point

If only E is kept, the state moves on a 2-sphere. For an autonomous
continuous flow on the 2-sphere:

- Poincaré–Bendixson holds on S²: limit sets are still points, closed orbits,
  or chains of still points joined by orbits. No chaos. *Cited.*
- Hairy-ball theorem: every continuous tangent field on S² vanishes somewhere,
  so every such coupling has at least one still point. *Cited.* By
  Poincaré–Hopf the indices of the still points add to χ(S²) = 2. *Cited.*

For O2c specifically there is a stronger statement. On |x| = 1 its axis is
A = ω1 + κ(x·e)e = ∇H with

    H = ω (a + h + b) + (κ/2) (x · e)²,

so dx/dτ = ∇H × x and dH/dτ = ∇H · (∇H × x) = 0. Orbits are level curves of
H on the sphere: every one is closed or a still point. *Proved within model.*
(Numerically: still points found 3 centres + 1 saddle, index sum 2.)

Reading, not a claim: whatever continuous memoryless rule the observer uses,
the model forces at least one state where nothing moves. Whether that has
anything to do with UTE's zero node is a question for the Parliament.

## D-5 The kicked observer is an area-keeping twist map (the kicked top)

One observation: y = C(θ)x (carrier), then turn about e by φ = κ u,
u = (y·e)/|y|. Jacobian: J = R_e(φ) (I + (e × y) gᵀ) C(θ), with
g = κ(e − u y/|y|)/|y|, using R_eᵀ(e × y') = e × y. By the determinant lemma
det(I + a gᵀ) = 1 + g·a, and g·(e × y) = 0 because e and y are both
perpendicular to e × y. So det J = 1: the map keeps area on the sphere.
*Proved within model.* (E-4, E-5) With e ⊥ n̂ and θ = π/2 it is the classical
kicked top of Haake, Kuś and Scharf (1987); a test checks it against the
hand-written kicked-top formula. That it is chaotic is *numerically observed*
here and in the literature; a proof that such maps have chaos on a set of
positive area is an open problem of the same kind as for the standard map.

## D-6 An observer that acts only on its coarse record cannot create information

If φ takes finitely many values (O3q: the twist uses an 8-level reading), the
map is a rotation on each of finitely many bands of u: a piecewise isometry.
Its tangent map is orthogonal, so every Lyapunov exponent is 0 exactly, and
piecewise isometries have zero topological entropy (Buzzi 2001). *Cited for
the entropy; proved within model for λ = 0.* Novelty needs a shear: the turn
must depend continuously on what is read, so that nearby states are turned by
different amounts.

## D-7 An observer aligned with the carrier adds nothing

If e = n̂, both the carrier and the twist are rotations about n̂ (they commute,
E-12), and the twist angle κ(x·n̂)/|x| = κ s/(√3|x|) is constant along an
orbit. Each orbit is turned by a fixed angle per observation: REPEAT if that
angle is a rational multiple of 2π, RHYME otherwise. Different orbits turn at
different rates, so nearby states drift apart linearly, not exponentially:
the finite-time estimate behaves like (ln n)/n → 0. *Proved within model.*

## D-8 Rigid feedback, from memory or from outside, cannot create information

The verifier (O4v) and the random kicks (O6r) act only by rigid rotations. The
tangent map is orthogonal at every step, so λ = 0 exactly; twins that make the
same decisions (or receive the same coins) stay at a constant distance. For
O6r the state after n steps is a function of the start and the coins, so the
record cannot hold more information than the coins supplied: whatever it
shows is imported. *Proved within model.*

## D-9 A slaved clock is invisible

If the carrier turns a fixed angle per tick and the kick strength is fixed,
the map applied at tick n does not depend on T_n. The record is the same
sequence under every clock law. *Proved within model.* A descent can only be
seen through some rate that does not descend with it.

## D-10 Why a free descending clock starves the observer

With the carrier on its own rate, the angle per tick is θ_n = θ0 T_n → 0 for
any descent without a floor. Two cases:

- Fixed kicks: the map tends to the pure twist R_e(κu), which keeps u and
  turns each band rigidly: integrable, no stretching in the limit.
- Kicks proportional to the tick (κ_n = κ T_n): the map tends to the identity
  plus T_n times the O2c flow, i.e. a short-time map of an integrable flow
  (D-4).

Either way the source of novelty is removed as the ticks shrink. *Proved
within model* for the limits; how fast λ falls with θ is *numerically
observed* (λ ≈ 0 for θ ≤ 0.1 at κ = 6). A floor f > 0 keeps θ_n ≥ f θ0, so the
map stays at a fixed distance from integrability.

## D-11 Totals of the clock laws

T_n in units of T0, T_0 = 1. Geometric: Σ qⁿ = 1/(1 − q) (E-7; q = 136/137
gives exactly 137). Power (n + 1)^(−p): ζ(p) for p > 1, infinite for p ≤ 1.
Floored f + (1 − f)qⁿ ≥ f, so partial sums ≥ N f → ∞ (E-8): no Zeno point.
Stretched exp(−λ n^β), λ, β > 0: finite (compare with ∫ exp(−λ t^β) dt).
Ascending qⁿ, q > 1: infinite. *Proved within model.*

## D-12 How an ordinary integrator fakes novelty

Explicit Euler multiplies the rotating part by 1 + iy per step, y = √3ωh, so
|x| grows by √(1 + y²) per step. Two nearby runs separate by the same factor:
an unnormalized twin test reports ½ ln(1 + 3ω²h²)/h per unit τ, a positive
"exponent" with no novelty in it. Measured relative to |x| the growth
cancels. A recurrence test also fails, because the orbit never closes.
*Proved within model* (the factor); the instrument failures are observed.

## D-13 A message on the carrier

With the axis fixed and the rate ω(t) carrying bits, x(t) = C(√3 ∫ω dt) x0.
Both invariants are those of x0 at every instant (D-2). Paired with outside
times, the phase advance per slot reads the bits back exactly. Sampled
whenever the carrier's own phase passes fixed marks, the record is
C(kΔφ) x0, k = 0, 1, 2, …: the same sequence for every message, and only its
length depends on the message (through the number of ones). *Proved within
model.*
