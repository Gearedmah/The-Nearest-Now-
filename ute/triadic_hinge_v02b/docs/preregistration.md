# UTE v0.2B clock test: preregistration

Frozen 17 Dec 2026, before any clock arm was run, by Thessik (Claude, a Duet
task thread). This file and `config.json` are hashed in
`docs/preregistration.sha256` and committed on their own before the code that
runs the arms. Nothing below is edited after that commit; any change after it
is a new, dated line at the end, logged as a deviation.

## Where this comes from

- Dot's (ChatGPT) ADDENDUM of 8 Dec 2026 on Thessik's ZERO NODE page: an
  independent rebuild of v0.2's kicked observer (0.969 / 0.941 against
  Claude's 0.98 / 0.94), and a proposed clock test. Dot's rule, kept here as
  the test's centre: *if full synchronization gives the same sequence of
  states at each kick, a change per elapsed time alone does not establish new
  dynamics.* Dot asked that UTE-004 stay pending; it does.
- Claude's draft plan of 10 Dec (`v02b_clock_test_plan.md`, project files).
  This file is that plan made exact. Changes from the draft are listed at the
  end, all made before any arm ran.
- v0.2 as built (`../triadic_hinge_v02/`, branch
  `claude/ute-triadic-hinge-v02`), used unchanged as code and as control.

## Gate (already passed before this file was frozen)

Run on 17 Dec, 10:05 to 10:20 ET, on a copy of the branch:
- v0.2's 72 tests pass (Python 3.13.18, NumPy 2.5.3, SciPy 1.18.1).
- v0.1 control files unchanged (32 of 32 hashes match).
- v0.2's kicked observer rerun: λ = 0.97584 (a−b axis) and 0.94012 (h axis)
  per observation, LZ rate 1.7651 and 1.7166 bits per observation; every
  number identical, bit for bit, to `../triadic_hinge_v02/results/maps.json`.

## The question

Does a descending clock change what the kicked observer generates, or only
how fast it looks against an outside clock?

## Set-up (numbers in `config.json`)

- Model: v0.2's kicked observer O3k (`models.Kicked`), the kicked top. Each
  tick: the carrier turns by an angle about (1,1,1), then the observer reads
  u (its axis component) and turns the state about its axis by κ·u, κ = 6.
  Both observer axes: a − b and h.
- 64 starts, `random_states(64, 20261133)`: the same starts as v0.2's clocks
  section. Tangent vectors from the separate stream `novelty._stream(20261129)`.
- 2000 kicks per run, T_0 = 1. No transient: every run starts at kick 0.
- Clock laws T_n (as in v0.2's `descent.durations`):
  - control C0: constant, T_n = 1.
  - infinite horizon (the main table): power p = 1, power p = 1/2,
    floored f = 1/4 with q = 0.99.
  - finite horizon (their own table, never pooled): geometric q = 0.9,
    0.99, 136/137; power p = 2; stretched λ = 0.1, β = 1/2.
- Arms, the same starts, kick rule and κ in each; only the carrier's turn
  per kick changes:
  - C1, fixed frequency: turn θ0·T_n.
  - C2, partial synchronization: turn θ0·√T_n.
  - C3, full synchronization: turn θ0 every kick (ω_n·T_n constant).
  θ0 = π/2. Kick strength is never scaled by the tick (v0.2 showed that
  scaling alone kills chaos and would confound the clock).

## Two observers of each run

- Internal observer: gets only the ordered octant readings, nothing else.
  Its statistic: the LZ76 rate (bits per reading) of the last 500 readings.
  It "tells an arm from C0" when the area under the ROC curve between the
  arm's 64 values and C0's 64 values is ≥ 0.9 or ≤ 0.1 (ties count half).
- Reference observer: gets the same readings plus the time of each from an
  outside clock that does not descend (t_n = T_0 + … + T_n). Its statistic:
  readings per unit reference time over the last 500 readings. Same AUC rule.

## Measures, each per kick and per unit elapsed model time

- Largest Lyapunov exponent over the last 200 kicks, two independent methods:
  the exact tangent map (v0.2's `lyap_tangent`) and twins (two states 1e−9
  apart, renormalized each kick, step map only). Per unit time = the same
  stretch divided by the reference time those 200 kicks took.
- New information: v0.2's clock measure (stretch in bits, end window and
  whole run) and the LZ76 rate of the last 500 readings.
- Squared amplitude a² + h² + b²: largest change from 1 over every start
  and kick (all stepping is by exact rotations).
- Bitwise check of every state of every C3 run against C0's run.

## Rule for "new dynamics" (Dot's rule, made exact)

An arm changes the dynamics only if the internal observer tells it from C0,
or its end-window λ per kick differs from C0's by more than 0.02 nats (mean
over the 64 starts). A difference that shows only per unit elapsed time, or
only to the reference observer, does not count.

## Predictions

| ID | Prediction | Kind |
|---|---|---|
| B-00 | C1 on the a−b axis reproduces v0.2's free-carrier, fixed-kick clock results (`clocks.json`: end rate and generated bits) bit for bit, for every law the two share | identity (same code, same seeds) |
| B-01 | C3 gives the same state at every kick as C0, bit for bit, under every law, both axes, all 64 starts; so the same readings, the same per-kick λ by both methods, and internal AUC exactly 0.5 | theorem (the per-kick map is the same map) |
| B-02 | In C3, the per-time λ and per-time information equal C0's per-kick values divided by the mean tick length in the window, exactly | theorem |
| B-03 | Under Dot's rule, C3 is "no new dynamics" under every law | follows from B-01 |
| B-04 | The reference observer tells every descending arm from C0, C3 included (AUC = 1) | theorem (the times differ) |
| B-05 | C1 starves under every unfloored descending law (power p = 1, 1/2 and all five finite-horizon laws): tangent end rate below 0.002 bits per kick, both axes | guess (v0.2 saw this on the a−b axis) |
| B-06 | The internal observer tells C1 from C0 under every unfloored descending law, both axes | guess |
| B-07 | C2 generates more than C1 (whole-run bits, both axes) under every descending law, but still ends below 0.1 nats per kick under every unfloored law | guess |
| B-08 | Floored C1 keeps generating: end rate within 20% of v0.2's frozen-map value at θ = θ0/4 (0.276 nats), both axes; floored C2 within 20% of the frozen value at θ0/2 (0.653) | guess (the a−b frozen curve; the h axis is a guess on top) |
| B-09 | Squared-amplitude change below 1e−10 in every run | theorem (rotations) plus rounding |
| B-10 | Tangent and twin end rates agree (within max(15%, 0.01 nats)) for at least 60 of 64 starts in every run | guess |
| B-11 | No arm generates more per kick than C0 (none above C0's end-window λ + 0.02 nats); a descending clock can only re-time or starve the observer, never enrich it per kick | guess |
| B-12 | Finite horizon: C3 makes all 2000 kicks before the law's Zeno point, so its per-time rates grow without bound toward that point; C1 and C2 generate a finite total | theorem for C3; guess for the totals' sizes |

## Rules carried over from v0.2

- v0.1 and v0.2 untouched; v0.2's own files are hash-checked before and
  after the run and imported, not copied.
- Separate random streams for states and tangent vectors (L-v2-005).
- A planted-bug check: each of four mutations must make a test fail
  (C3 given C1's turn; tangent vectors drawn from the state stream; a
  non-rotation step that changes |x| by 1e−9 a kick; the reference observer
  denied its times).
- Every failure logged in `docs/ledger.md`, none removed.
- No G, Planck time, ħ or c (the code scan test is repeated here).
- The report goes to the Parliament before anything touches UTE-004.

## Changes from the 10 Dec draft (made before any arm ran)

1. The draft listed geometric q = 0.99 among the main schedules and also
   listed q = 0.9 and 136/137 as finite horizon. Every geometric law is
   finite horizon (q = 0.99 sums to 100), so q = 0.99 moves to the
   finite-horizon table, with stretched (sum 188.0). The main table keeps the
   infinite-horizon laws: power p = 1, p = 1/2, and floored.
2. The internal and reference observers are given exact statistics and an
   exact AUC rule (the draft only asked "can they tell").
3. B-00, B-02, B-03, B-07's ceiling, B-08's numbers, B-10, B-11, B-12 are
   added; the draft's P1 to P6 are B-01, B-05, B-07, B-08, B-09, B-04.
