# UTE Triadic Hinge v0.1: stages UTE-001 to UTE-003

An exploratory mathematical model, not a physical theory. This folder carries
out the immediate handoff in `spec/UTE_Triadic_Hinge_v0.1.md`: a plan and
assumption audit first, then reproducible code and independent tests for the
triad ODE (001), three-phase sums (002) and clock laws (003). It stops there
for review: no spatial, gravitational or particle claims are made or started.

## The equations

Triad ODE, with dimensionless τ and real signed amplitudes a, h, b:

    da/dτ = ω(b − h),   dh/dτ = ω(a − b),   db/dτ = ω(h − a)

Three-phase example: u_j = A sin(θ + 2πj/3), j = 0, 1, 2.

Candidate clock: T_n = T0 qⁿ, 0 < q < 1 (the spec records this as suggested
by the assistant, not established by the conceptual architect), plus varying
ratio laws added here for comparison.

## What came out

Full statements and statuses are in `docs/ledger.md` (results register R-01
to R-20); derivations in `docs/derivations.md`.

- The flow is a rigid rotation about the (1,1,1) axis at rate √3ω. Both
  invariants hold; eigenvalues are 0 and ±i√3ω; the neutral-sum part is three
  equal amplitudes 120° apart, and h lags a by a third of a period for ω > 0.
  *Proved within model.*
- **Every orbit returns exactly to its start** after 2π/(√3|ω|). This ODE
  cannot produce novelty, and a varying clock only re-times it. *Proved within
  model.* This is the main negative result.
- ω has no scale of its own: only ωτ appears. *Proved within model.*
- Integrators: Euler inflates a²+h²+b² (×139 over τ = 100 at h = 0.01); RK4 and
  SciPy's adaptive methods let it decay by amounts set by step size or
  tolerance; implicit midpoint and exact stepping keep it to rounding. Measured
  drift matches the predicted amplification factors. Keeping the invariant is
  not the same as accuracy: midpoint ends 0.01 off in phase where RK4 is 5e−7
  off.
- Σu ≡ 0 and Σu² ≡ const together hold **iff** the amplitudes are equal and 120°
  apart; either can hold without the other. Zero signed sum is not zero model
  energy.
- Skew-symmetry gives conservation of a²+h²+b²; equal couplings give the 120°
  pattern and the conserved sum. These are separate assumptions.
- Geometric contraction packs infinitely many cycles into finite elapsed time
  T0/(1−q) (the Zeno point), after which the law is undefined. 360° per cycle
  fixes phase, not seconds: every count depends only on t/T0.

## Not claimed

Nothing here is physically validated or could be. The model energy
k(a²+h²+b²) is a definition with a free k. No physical units are assigned. No
statement is made about gravity, particles, consciousness or backward-in-time
information. The review in `docs/ledger.md` was written by the same session
that built the code; an independent review is still owed.

## Layout

| Path | What |
|---|---|
| `spec/` | the v0.1 spec as received (unchanged) |
| `docs/plan.md` | implementation plan, written before the code |
| `docs/assumptions.md` | assumption audit: source and status of each, tensions, remaining degrees of freedom |
| `docs/derivations.md` | analytic derivations, each tied to a SymPy check |
| `docs/ledger.md` | results register, failures and revisions, review, open questions (append-only) |
| `src/triad.py` | UTE-001 |
| `src/phase.py` | UTE-002 |
| `src/clock.py` | UTE-003 |
| `src/symbolic.py` | SymPy proofs for all three stages |
| `src/run_all.py` | runs everything and writes `results/` |
| `tests/` | 212 pytest tests |
| `results/` | JSON outputs, figures, `pytest.txt`, `manifest.json` |

## Reproduce

    pip install -r requirements.txt
    python3 -m pytest -q tests          # 212 tests
    python3 src/symbolic.py             # the symbolic checks, printed
    python3 src/run_all.py              # regenerate results/ (about 20 s)

`results/manifest.json` records the git commit, Python and library versions,
the seed (20261129), the full configuration and a sha256 for every output.
Figures differ byte-for-byte across Matplotlib versions; the JSON numbers
should not, beyond rounding.

## Figures

- `ute001_trajectories.png`: a, h, b over two periods, neutral and nonzero sum
- `ute001_drift.png`: drift of a²+h²+b² by integrator
- `ute001_convergence.png`: global error against step size
- `ute002_sums.png`: signed and squared sums, balanced case and the two counterexamples
- `ute002_sweeps.png`: one-channel phase and amplitude perturbations
- `ute002_asymmetry.png`: equal, unequal-skew and non-skew couplings
- `ute003_clocks.png`: elapsed duration by clock law
- `ute003_totals.png`: q and p sweeps
- `ute003_zeno.png`: phase running away at the Zeno point; the triad driven by the clock

## Remaining degrees of freedom

The energy normalization k; the sign of ω (its size is absorbed into τ); the
initial state (sum, radius, phase); coupling weights if unequal couplings are
allowed; the clock law and its parameters (q, T0, p, …); how a clock attaches
to the triad; the mapping of a, h, b to WAS, IS, WILL BE. See
`docs/assumptions.md`.
