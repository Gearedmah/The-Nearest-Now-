# Analytic derivations, UTE-001 to UTE-003

Each step names the SymPy check in `src/symbolic.py` that confirms it
(results in `results/symbolic.json`). Status for everything here: **proved
within model**. None of it says anything about physics.

Notation: x = (a, h, b), n = (1, 1, 1), n̂ = n/√3, ζ = e^{2πi/3}, J = the
all-ones 3×3 matrix, Ω = √3 ω.

## UTE-001: the triad ODE

**1. The generator is a cross product.** The spec's equations are
dx/dτ = ωMx with

    M = [[0, −1, 1], [1, 0, −1], [−1, 1, 0]],

and Mx = n × x, since n × x = (b − h, a − b, h − a).
(`generator_matches_spec_equations`, `generator_is_cross_product_with_(1,1,1)`)

So the flow is a rigid rotation of x about the (1,1,1) axis at angular rate
ω|n| = √3 ω.

**2. Two invariants.** M is skew-symmetric (Mᵀ = −M, `generator_skew_symmetric`), so

- d/dτ (n·x) = ω n·(n × x) = 0: the sum a + h + b is constant (`sum_invariant`);
- d/dτ |x|² = 2ω x·(n × x) = 0: a² + h² + b² is constant (`squared_sum_invariant`).

The two invariants rest on different assumptions (audit T-3): the sum needs
the three couplings equal; |x|² needs skew-symmetry. See UTE-002 (e).

**3. Eigenvalues.** det(λI − ωM) = λ³ + 3ω²λ, so λ = 0, ±i√3 ω
(`characteristic_polynomial`, `eigenvalues`). The eigenvector for 0 is n
(`eigenvector_0_is_(1,1,1)`); for +i√3 ω it is (1, ζ², ζ) = (1, e^{−2πi/3}, e^{2πi/3})
(`eigenvector_+i_sqrt3`).

**4. Closed form.** M² = J − 3I and M³ = −3M (`M_squared`, `M_cubed`), so the
exponential series collapses:

    exp(ωτM) = I + (sin Ωτ / √3) M + ((1 − cos Ωτ) / 3) M².

It solves the ODE, equals I at τ = 0, is orthogonal with determinant 1, and
repeats with period 2π/Ω (`propagator_*`). In vector form (Rodrigues):

    x(τ) = x∥ + cos(Ωτ) x⊥ + sin(Ωτ) n̂ × x0,     x∥ = (n̂·x0) n̂,  x⊥ = x0 − x∥.

**5. Equal amplitudes, 120° apart, with an offset.** Write s = a + h + b. Then

    a = s/3 + A cos(φ + Ωτ)
    h = s/3 + A cos(φ + Ωτ − 2π/3)
    b = s/3 + A cos(φ + Ωτ + 2π/3),     A = |x⊥| √(2/3),

solves the ODE for any s, A, φ (`equal_amplitude_120_solution`), with
a + h + b = s and a² + h² + b² = s²/3 + 3A²/2 (`that_solution_*`). For ω > 0,
h is a delayed by a third of a period and b is a advanced by a third; ω < 0
swaps them (tested in `test_h_is_a_delayed_by_a_third_of_a_cycle`). The
nonzero-sum case is the neutral-sum case plus a constant offset s/3 in every
channel.

**6. Controls.** ω = 0 gives dx/dτ = 0 (`omega_zero_control`). A state on the
(1,1,1) axis has x⊥ = 0 and never moves. ω → −ω is τ → −τ.

**7. ω has no scale.** exp(ωτM) depends only on the product ωτ
(`depends_only_on_omega_tau`). Rescaling ω by any k and τ by 1/k changes
nothing, so ω's magnitude can be absorbed into τ. Only its sign (direction)
is meaningful.

**8. Exact recurrence.** Every orbit returns exactly to x0 after
P = 2π/(√3|ω|) (`propagator_period`). Within this ODE, recurrence is forced;
it cannot produce a state it has not already visited, so it cannot by itself
supply novelty (spec S-13; audit T-1).

**9. Predicted numerical drift.** For a Runge–Kutta step with stability
function R, each rotating mode is multiplied by R(iy), y = Ωh, per step. Since
nᵀM = 0, every Runge–Kutta method keeps the sum exactly (up to rounding). On
the rotating part, |x⊥|² is multiplied per step by

- Euler: |1 + iy|² = 1 + y² (grows),
- RK4: |R(iy)|² = 1 − y⁶/72 + y⁸/576 (shrinks slowly),
- implicit midpoint: the Cayley map (I − hωM/2)⁻¹(I + hωM/2), exactly
  orthogonal, factor 1 (keeps |x|², but lags in phase by about y³/12 per step).

The measured drift matches these predictions (Euler: 137.968586627 predicted
and measured to 12 digits; RK4: −1.5808e−8 predicted, −1.5808e−8 measured;
`results/ute001.json`).

## UTE-002: phase sums

**(a) The balanced set.** Σ A sin(θ + 2πj/3) = 0 and Σ A² sin²(θ + 2πj/3) = 3A²/2
(`three_phase_sum_zero`, `three_phase_squared_sum`).

**(b) Any three sinusoids at one frequency.** With S = Σ A_j e^{iφ_j} and
Q = Σ A_j² e^{2iφ_j}:

    Σ u_j   = Im(e^{iθ} S)                       (`signed_sum_is_Im(e^itheta S)`)
    Σ u_j²  = Σ A_j²/2 − Re(e^{2iθ} Q)/2          (`squared_sum_is_mean_minus_Re(e^2itheta Q)/2`)

So the signed sum vanishes for every θ iff S = 0, and the squared sum is
constant iff Q = 0. These are two independent conditions.

**(c) Both together force the symmetric case.** Let z_j = A_j e^{iφ_j}. Then
e1 = Σ z_j = S and Σ z_j² = Q, and Newton's identity gives
e2 = (e1² − Σ z_j²)/2 (`newton_identity`). If S = Q = 0 then e1 = e2 = 0, so
the z_j are the roots of Z³ − e3: the three cube roots of one complex number,
which have equal modulus and lie 120° apart (`S=Q=0_means_roots_of_Z^3=c`).
Conversely, equal amplitudes 120° apart give S = Q = 0
(`converse_equal_120_gives_S=Q=0`). So:

> Σ u_j ≡ 0 and Σ u_j² ≡ const **iff** the amplitudes are equal and the phases 120° apart.

**(d) Counterexamples that keep the ideas apart.**

- Amplitudes (1, 1, √2), phases 0°, 90°, 225°: S = 0 but Q = 2i. The signed sum
  cancels at every θ, yet the squared sum swings between 1 and 3
  (`counterexample_S=0_Q!=0`).
- Equal amplitudes, phases 0°, 60°, 120°: Q = 0 but S = 1 + i√3. The squared sum
  is constant, yet the signed sum swings with amplitude 2
  (`counterexample_Q=0_S!=0`).

Signed cancellation does not mean zero model energy: in the balanced set,
Σ u_j = 0 while k Σ u_j² = 3kA²/2 > 0. A single channel averages to 0 over a
cycle while its mean square is A²/2. Which, if any, of these readings
corresponds to a physical measurement is not defined by the model.

**(e) Perturbing one channel.** Phase offset δ on one channel:
|S| = 2A|sin(δ/2)|, |Q|/2 = A²|sin δ| (`phase_offset_|S|^2`, `phase_offset_|Q|^2`).
Amplitude factor (1 + ε) on one channel: |S| = A|ε|,
mean of Σu² = A²(3 + 2ε + ε²)/2, oscillation |Q|/2 = A²|2ε + ε²|/2
(`amplitude_change_S`). Sampled sweeps match to 5e−7 (phase) and 1e−15
(amplitude).

**(f) Coupling asymmetry.** Two families, both introduced by this build (B-03, B-04):

- *Unequal skew* couplings, generator [c]× (da = c2 b − c3 h, dh = c3 a − c1 b,
  db = c1 h − c2 a). Still a rotation, now about c. Kept: c·x and |x|²
  (`skew_asym_keeps_c.x`, `skew_asym_keeps_|x|^2`). Not kept: a + h + b, whose
  rate is x·(n × c), zero for all x only when c ∥ n (`skew_asym_breaks_sum`).
  The components no longer share an amplitude or sit 120° apart (for
  c = (1, 0.5, 2): amplitudes 1.02, 1.11, 0.55).
- *Cyclic non-skew* couplings (da = b − (1+ε)h and cyclically). d(a+h+b)/dτ =
  −εω(a+h+b) and d|x|²/dτ = εω(|x|² − (a+h+b)²) (`circulant_sum_decays`,
  `circulant_squared_sum`); eigenvalues ω(−ε, ε/2 ± i√3(2+ε)/2)
  (`circulant_eigenvalues`). Neither invariant is kept, but because the
  couplings are still cyclic, the rotating part keeps equal amplitudes 120°
  apart inside an envelope e^{εωτ/2}.

| coupling | a+h+b kept | a²+h²+b² kept | equal amplitudes, 120° |
|---|---|---|---|
| equal skew (the spec) | yes | yes | yes |
| unequal skew | no (c·x is) | yes | no |
| cyclic non-skew | no (decays) | no (grows for ε > 0) | yes, in a growing envelope |

The 120° pattern comes from the cyclic symmetry of the couplings; conservation
of a²+h²+b² comes from skew-symmetry. They are separate assumptions.

## UTE-003: clock laws

Durations are in units of T0 throughout.

**(a) Fixed ratio.** Σ_{n<N} T0 qⁿ = T0(1 − q^N)/(1 − q) (`geometric_partial_sum`).
For 0 < q < 1, q^N → 0 and the total of infinitely many cycles is
T0/(1 − q) (`geometric_total_example_q=1/2`, `geometric_total_general`). As
q → 1⁻ the total goes to ∞ (`geometric_q_to_1_diverges`): the constant clock
has no finite total. For q > 1 the partial sums grow without bound.

**(b) The Zeno point.** Solving T0(1 − q^ν)/(1 − q) = t for ν gives the number of
completed cycles by elapsed time t:

    ν(t) = log(1 − t(1 − q)/T0) / log q,

finite only for t < T0/(1 − q) (`cycles_by_time_t`). Each tenfold step closer to
t∞ = T0/(1 − q) adds log 10 / |log q| cycles (10.3 for q = 0.8; measured
10.3 per decade over nine decades). Infinitely many cycles, and unbounded
phase, fit into finite elapsed time. The law says nothing about what happens
at or after t∞.

**(c) No absolute frequency.** ν depends on t and T0 only through t/T0
(`scale_covariance`). Rescaling T0 by any factor rescales every duration and
leaves every cycle count and phase unchanged (measured: at most 5e−12 degrees
of difference for scale factors 1e−3 to 1e6). 360° per cycle fixes phase, not
seconds (spec S-12).

**(d) Varying ratios.** For the power law T_n = T0 (n+1)^(−p), the ratio
q_n = ((n+1)/(n+2))^p → 1 (`power_ratio_tends_to_1`), and the total is
T0 ζ(p), finite iff p > 1 (`power_p=*_convergence`; p = 2 gives π²/6,
`power_p=2_total`). For p > 1 the tail after N cycles lies between
(N+1)^(1−p)/(p−1) and N^(1−p)/(p−1) (integral test). With random ratios
q_n ∈ [q_lo, q_hi] ⊂ (0, 1), the total lies between T0/(1 − q_lo) and
T0/(1 − q_hi).

**(e) A clock acting on the triad only re-times it.** If the rate varies,
dx/dt = ω(t) M x, then x(t) = exp(W(t) M) x0 with W' = ω, because M commutes
with itself (`varying_rate_is_reparametrization`). The orbit is the same
circle; only the timing changes. Driving the triad at ω(t) = 2π/(√3 T_n) in
cycle n makes it return to x0 at the end of every clock cycle, so under the
geometric clock it returns infinitely often before t∞. A varying clock does
not add novelty to this model.
