# UTE — Triadic Hinge Model v0.1
## Research specification and Codex handoff
Date: 2026-11-29
Status: exploratory mathematical model; not a validated physical theory.

## Conceptual architecture
- WAS (Block A, +): established history, accumulated information, asymptotic infinity.
- WILL BE (Block B, −): prospective configurations, unresolved potential, asymptotic zero.
- IS (Zero Node): neutral interface, transformation, feedback and observer participation.
- Frequency: translation rate; vibration: oscillatory restacking process; energy: conserved medium. All three are interacting concepts, not yet independently defined physical fields.
- Bounded infinity: interval [-r,r], r>0; scale coordinate r=r0 exp(s), s dimensionless. As s approaches negative infinity, r approaches zero; as s approaches positive infinity, r grows without bound.
- Bidirectional verification loop: inherited information informs candidate configurations; candidates are compared with inherited history. This is an algorithmic analogy, not evidence for physical backward-in-time communication.
- Proposed principles: conservation, inheritance, differentiation, verification. History may rhyme; global exact recurrence is a separate, unproven postulate.
- Candidate spatial architecture: three great circles, toroidal circulation, neutral central hinge, density separation and emergent gravity. None follows from circle geometry alone. Particle analogy: udd is neutron, uud proton; electron is elementary in the Standard Model. No particle derivation is claimed.

## Initial mathematics
Use dimensionless progression parameter tau and real signed amplitudes a,h,b. Let omega be a coupling parameter per unit tau.

    da/dtau = omega*(b-h)
    dh/dtau = omega*(a-b)
    db/dtau = omega*(h-a)

The generator is skew-symmetric. Both a+h+b and a²+h²+b² are invariants. The nonzero eigenvalues are ±i sqrt(3) omega; a neutral-sum solution has three equal-amplitude components separated by 120 degrees. A common positive normalization k can define model energy k*(a²+h²+b²), but its identification with physical energy is not established. This model is periodic at constant omega and cannot by itself guarantee novelty.

Three-phase example: u_j = A sin(theta+2*pi*j/3), j=0,1,2. Sum u_j=0; sum u_j²=3A²/2. Zero signed amplitude does not prove zero physical energy or imply gravity. The 120-degree phase separation is a symmetry choice, not the angle between three perpendicular spatial planes.

Candidate temporal synchronization: T_n=T0*q^n, 0<q<1. This geometric law was suggested by the assistant, not established by the conceptual architect. q and T0 need independent justification. If T_n is a physical duration, the infinite sum is finite (Zeno-type accumulation); account for this before adopting it as a physical clock. A 360-degree cycle specifies phase, not seconds. Do not infer absolute frequency from degree units.

Information layer: A_(n+1)=T(A_n,u_n), with observer input u_n. Preserve history in an ordered append-only sequence, not an unordered set. Distinguish adjacent inequality from global nonrecurrence. Track records separately from physical energy; a computer simulation need not realize consciousness-induced collapse.

## Gravity candidate: assumptions and derivation
A proposed weak-field scalar model uses dimensionless psi, mass density rho, and stiffness K with force units:

    K laplacian(psi)=c² rho
    g_vector=-c² grad(psi)
    psi(r)=-M c²/(4*pi*K*r)  [spherical isolated source, vanishing boundary at infinity]
    G_candidate=c⁴/(4*pi*K)

This recovers inverse-square attraction under assumed source law, spherical geometry, boundary conditions and matter response. These are not derived from the triadic ODE. The flux model does not imply a toroid. Local energy conservation alone does not determine gravitational coupling.

An additional proposed ansatz K=E0/lambda0, E0=hbar*omega0, lambda0=c/omega0 yields G_candidate=c⁵/(4*pi*hbar*omega0²). It is dimensionally consistent but unmotivated physically; omega0 is physical angular frequency, not automatically equal to the dimensionless ODE coupling. If omega0 is inferred from measured G, or a Planck scale defined using G, the calculation is circular. If using T=2*pi/omega0, G_candidate=c⁵*T²/(16*pi³*hbar). A continually decreasing T predicts changing G under this ansatz. Address observational constraints before claiming compatibility.

## Codex build instructions
Start with a plan and assumption ledger, then implement Python using NumPy, SciPy, SymPy, matplotlib, pytest (or equivalent). Work locally or in a dedicated branch; do not alter existing UTE records without explicit approval. Suggested layout:
- README.md: aims, equations, reproducibility, nonclaims.
- docs/assumptions.md: provenance and status of every assumption.
- src/triad.py: analytic and numerical solutions, phase and invariant calculations.
- src/clock.py: alternative synchronization laws, limiting behavior.
- src/history.py: explicit feedback and append-only history prototype.
- tests/: independent invariant, convergence, dimensional and negative controls.
- results/: raw outputs, plots, seed/config/version records.
- docs/ledger.md: failures, revisions, dissent and unresolved questions.

### UTE-001 to UTE-003: implement first
1. Symbolically prove invariants and derive eigenvalues; compare numerical trajectories to analytic solutions with convergence checks. Include nonzero-sum initial conditions and omega=0 controls. Compare an invariant-preserving method with ordinary numerical integration; report drift rather than hiding it.
2. Verify phase sums and squared sums analytically and numerically. Test unequal amplitudes, phase offsets, coupling asymmetry. Distinguish signed cancellation from energy conservation and from physical measurement.
3. Implement fixed and varying clock ratios separately, with parameter sweeps and a test of finite total duration for geometric contraction. Do not assign physical units until justified.

### Later stages: gated research, not assumed outcomes
004: propose independently justified spatial PDE and boundary conditions; test whether circulation emerges from non-toroidal initial states. Report if it requires imposed toroidal geometry. Check symmetry breaking and define any above/below direction without presupposing gravity.
005–006: define source and test-body coupling; test whether a potential well and inverse-square far field arise without imposing the result. Compare spherical and nonspherical controls. Separate mathematical recovery from genuine derivation.
007: isolate measured G in a benchmark-only module. No measured G, G-dependent Planck scales, fitted constants, or equivalent hidden inputs in the prediction. Require an independently justified dimensional scale and uncertainty propagation. If underdetermined, report that rather than fitting. Only unblind benchmark once a prediction and its assumptions are frozen.
008–009: particle analogy and relativistic compatibility are deferred until physical fields and dynamics exist. Distinguish electrostatic charge, color charge, signed amplitude, and energy; distinguish dark energy from the proposed medium. Test conservation, causality, universality of free fall, time dilation and other gravitational observations; no claim that consciousness is required for collapse or information travels superluminally.

## Research governance
Use the Negative/Positive Ember review: first independently challenge, then identify supported strengths, then synthesize. Preserve original claims and corrections in a Third Record-style ledger. Each result gets status: proved within model, numerically observed within model, conjecture, contradicted, or physically validated. Physical validation requires independent observational evidence. Never adjust tests merely to pass them. Report negative results prominently.

## Immediate handoff prompt
Read this specification. Do not attempt to prove the UTE or derive G by fitting. First produce an implementation plan and assumption audit. Implement and run UTE-001 through UTE-003, with reproducible code and independent tests. Return the analytic derivations, test outputs, plots, failures and remaining degrees of freedom. Do not proceed to spatial or gravitational claims until the initial results are reviewed.
