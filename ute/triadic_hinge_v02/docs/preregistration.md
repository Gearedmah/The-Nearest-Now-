# Preregistration: UTE Triadic Hinge v0.2

Written 2026-11-29 ~11:20 ET, after the instruments were checked on reference
systems and before any UTE v0.2 model was run. Its sha256 is recorded in
`docs/ledger.md` (entry L-v2-003) before the first model run. It is not edited
afterwards: if a rule turns out to be wrong, the ledger says so and the
original rule is still the one scored.

Each prediction is labelled **theorem** (it follows from a proof in
`docs/derivations.md`, so a miss means a code or proof error) or **guess**
(my expectation; a miss is a real finding).

## Instrument calibration already seen (references only)

| Reference | Known answer | Measured |
|---|---|---|
| logistic map r = 4 | λ = ln 2 = 0.693147 | 0.693147 |
| standard map K = 10, 20 | λ ≈ ln(K/2) = 1.609, 2.303 | 1.620, 2.306 |
| fair coin, binary | h = 1 bit | LZ 1.03, lzma slope 1.16, block h_12 0.95 |
| 8-symbol i.i.d. | h = 3 bits | LZ 2.87, lzma slope 3.17 |
| golden rotation (rhyme) | h = 0, no exact return | LZ 0.013, lzma slope 0.010, block h_12 0.19, no period |
| rotation by 3/7 (repeat) | period 7 | period 7 |
| LZ76 on 0001101001000101 | 6 phrases | 6 |

Lessons fixed into the rules: block entropy at L = 12 reads 0.19 bits for a
rhyme, so it is not used for the RHYME decision (LZ and lzma are); a state
sitting exactly on a partition boundary gets its symbol from rounding
(seen on the 3/7 rotation started at phase 0), so every run starts from
seeded generic states, never from symmetric ones.

## Frozen settings

- Seed 20261129 (v0.1's seed) for every random draw.
- Map models: carrier angle θ = π/2 per observation; ensemble of 64 states
  drawn uniformly on the unit sphere; tangent-map Lyapunov over 20 000 steps
  after 500 transient; twin method on ensemble states 0–7, same lengths;
  records of length 2¹⁵ for LZ and lzma.
- Continuous models: Lyapunov per unit τ over τ = 5000 (h = 0.01) by an
  ensemble twin method, and by variational equations (solve_ivp, DOP853) on
  4 states; records sampled every quarter carrier period.

## Decision rules

Per state: **chaotic** if λ_tangent > 0.02 per step (per unit τ for flows).
The twin method must agree on the twin subset within max(15 %, 0.01).

Per model, in this order:
1. **GENERATED** if at least 10 % of the ensemble is chaotic.
2. **REPEAT** if the sampled record of state 0 (4096 samples) has an exact
   period (tolerance 1e−9).
3. **IMPORTED** if the model takes outside input, its LZ rate exceeds 0.2
   bits/symbol, and twins fed the same input separate by less than one decade
   over 10⁴ steps.
4. **RHYME** if every |λ| < 0.005, LZ < 0.05 and lzma slope < 0.05.
5. Otherwise **UNDECIDED** (reported as such, never forced into a class).

## Predictions: models

| ID | Model | Prediction | Kind |
|---|---|---|---|
| P-01 | O0 v0.1 control at θ = π/2 | REPEAT, period 4 | theorem |
| P-02a | O1 passive recorder, θ = 2π/5 | REPEAT, period 5 | theorem |
| P-02b | O1 passive recorder, θ = 2π·0.618… | RHYME | theorem (state) + guess (instrument reads it) |
| P-02c | O1: lzma slope on the octant record | < 0.05 for both θ | guess |
| P-02d | O1: lzma slope on the raw timestamp text | > 0.5 bits per record: a plain counter fools a compressor | guess |
| P-02e | O1: lzma slope on time differences | < 0.05 | guess |
| P-03 | O2s rate-modulated carrier (β = 0.5) | not GENERATED; both invariants kept; returns after the quadrature period | theorem |
| P-04 | O2c continuous tilt coupling (κ = 6) | not GENERATED (all λ < 0.005); at least one still point exists | theorem |
| P-05a | O3k kicked shear, axis a − b (⊥ carrier), κ = 6 | GENERATED, ≥ 80 % chaotic, mean λ of chaotic states in [0.5, 1.5] | guess |
| P-05b | O3k kicked shear, axis h (54.7° from carrier), κ = 6 | GENERATED, ≥ 30 % chaotic | guess |
| P-06 | O3k with axis along (1,1,1) (observer aligned with carrier) | not GENERATED | theorem |
| P-07 | O3q kicked, 8-level quantized reading, otherwise as P-05a | not GENERATED; λ_tangent = 0 to rounding | theorem (Buzzi 2001 for zero entropy) |
| P-08 | O4v verifier, L = 6, rigid kick 1.0 | not GENERATED; no exact period | guess (no period); theorem (λ = 0) |
| P-09 | O5m memory, κ ∈ {0.5, 1, 2, 4}, μ ∈ {0.5, 2, 8} | GENERATED for at least one pair, not for κ = 0.5 | guess |
| P-10 | O6r random coins, rigid kick 1.0 | IMPORTED | guess |
| P-11a | Drift control: v0.1 by explicit Euler, h = 0.01 | the exact-period test finds no period (instrument fooled) | guess |
| P-11b | Drift control: twin separation without size normalization | positive "λ" ≈ ½ ln(1 + 3h²)/h per unit τ (fake novelty); with normalization ≈ 0 | theorem |
| P-12 | FM carrier, 64 random bits | decoded with 0 errors from externally timed states; every state on x0's circle to 1e−12; carrier-clock records of two messages with the same number of ones are identical | theorem |
| P-13 | Carrier residual (one-step, fitted rotation) | v0.1 < 1e−12; O2s > 1e−3 while not novel; O3k > 0.1 | theorem (v0.1), guess (sizes) |

## Predictions: clocks

Kicked observer, axis a − b, κ = 6, θ0 = π/2 per unit tick, 64-state
ensemble, 2000 ticks, "end rate" = mean log stretch per tick over the last
200 ticks.

| ID | Setting | Prediction | Kind |
|---|---|---|---|
| C-01 | Carrier slaved to the clock (fixed angle per tick) | records identical, bit for bit, under every law | theorem |
| C-02a | Free carrier, fixed kicks, constant clock | end rate > 0.5 | guess |
| C-02b | geometric q = 0.9, 0.99, 136/137 | end rate < 0.02 (novelty dies); total generated information finite | guess |
| C-02c | power p = 2 | end rate < 0.02 | guess |
| C-02d | power p = 1, 0.5 | end rate < 0.02 (dies more slowly) | guess |
| C-02e | floored f = 0.25, q = 0.99 | end rate > 0.02 (survives) | guess |
| C-02f | stretched λ = 0.1, β = 0.5 | end rate < 0.02 | guess |
| C-02g | ascending q = 1.001 (rate descends) | end rate > 0.1 | guess |
| C-03 | Free carrier, kicks ∝ tick length | every unfloored descending law dies; floored survives weakly (end rate in (0.02, 0.5)) | guess |
| C-04 | Frozen map, κ = 6 | λ(θ) < 0.05 for θ < 0.05 | guess |
| C-05 | Totals | geometric 1/(1 − q); power ζ(p) for p > 1, else ∞; floored, constant, ascending ∞; stretched finite | theorem |
