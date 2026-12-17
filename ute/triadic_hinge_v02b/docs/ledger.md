# Ledger: UTE Triadic Hinge v0.2B (clock test)

Append-only, as in v0.1 and v0.2: entries are never edited or deleted; a
correction is a new entry naming the one it corrects. v0.1's and v0.2's
ledgers are not touched; v0.2B entries are numbered L-B-NNN.

Status labels: **proved within model**, **numerically observed within
model**, **conjecture**, **contradicted**, **physically validated**.

## Setup

- **L-B-000** · 2026-12-17 15:06:56 UTC (10:06 ET) · `docs/preregistration.md`
  and `docs/config.json` frozen and committed (039c3c8) before any arm ran.
  sha256 5b194626…809ceb and 972d294d…179c9 (full values in
  `docs/preregistration.sha256`). The v0.2 gate ran first: its 72 tests pass,
  v0.1's control files are unchanged, and the O3k a−b and h maps rerun bit for
  bit (λ 0.97584 and 0.94012, LZ 1.7651 and 1.7166, as in `maps.json`).
  Code and tests committed at 15:09:10 UTC (668be36), still before the full
  run. Planted-bug check: all four mutations caught.

## Failures and revisions

- **L-B-001** · ~15:12 UTC · instrument fault, found in the first full run.
  The per-time measures and the reference observer took a window's length as
  a difference of elapsed times (`t[-1] − t[-1−W]`, with `t` the running sum
  of ticks). Under the finite-horizon laws the late ticks fall below the
  rounding step of the elapsed time, so the difference came out exactly 0 and
  the rates came out infinite (divide-by-zero warnings). Fixed by measuring a
  window as the sum of its own ticks. No per-kick number changed; only
  per-time numbers and the reference statistic did. The first run's log is
  kept outside the repository; its per-kick numbers match the rerun.
  **Finding, kept**: an outside clock held in double precision cannot resolve
  the last ticks of a finite-horizon run at all. It sees the last 500 readings
  as simultaneous. The field `window_time_record_as_resolved_by_elapsed_clock`
  records what such a clock reads.
- **L-B-002** · ~15:20 UTC · scoring choices made after the run, named here so
  they can be judged. (a) B-12 says C3's per-time rates "grow without bound"
  and that C1 and C2 generate "a finite total", with no number. The scorer
  counts the first as the end window running at over 1000 times C0's per-kick
  rate, and the second as the last quarter of kicks adding under 5% of the
  run's bits. (b) B-02's "exactly" is scored as a relative gap under 1e−12,
  since the two sides are summed in different orders. (c) The scorer first
  expected 7 laws shared with v0.2's `clocks.json`; there are 8 (constant and
  ascending are not v0.2B arms). Corrected in the scorer before the scorecard
  was written.
- **L-B-003** · ~15:20 UTC · prediction failed: **B-08** (h axis). Floored C1
  on the h axis ends at 0.187 nats per kick, 0.68 of the a−b frozen value
  0.276; the bar was within 20%. The a−b axis hits (1.11), and floored C2 hits
  on both axes (0.97, 0.83). The h-axis half was marked a guess on top of the
  a−b curve; the guess was wrong. Status: **contradicted** for the h axis.
  The frozen curve is an a−b curve and should not be carried to the h axis.
- **L-B-004** · ~15:20 UTC · prediction failed under the post-freeze bar of
  L-B-002 (a): **B-12** for the stretched law only. C3 makes all 2000 kicks
  before every Zeno point (the frozen part holds), but under the stretched law
  the end window runs at 78 times C0's per-kick rate, short of the 1000 times
  the scorer asked for. Every other finite law runs at over a million times.
  The rate is still rising (ticks only shrink), so this is a short run, not a
  contradiction of the limit; recorded as a fail all the same, because the
  bar was set before the score was read and is not moved now. Finite totals
  hold for every finite law (last quarter adds at most 4%).

## Notes

- Under power p = 2, C2 gives exactly C1's run under power p = 1, since
  √(1/n²) = 1/n. The two rows in `clock_test.json` give the same readings
  (same LZ) and agree to about 1e−12 in the tangent rates; the square root
  rounds differently, so they are not bit-identical.
