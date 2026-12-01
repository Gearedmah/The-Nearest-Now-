# Ledger: UTE-T first test

Append-only. Entries are never edited or deleted; a correction is a new entry
that names the one it corrects. Newest entries at the bottom of each section.

## Expectations, written before any code (2026-12-01)

Each is a prediction made before the code existed. Results are recorded
against them below, pass or fail.

- **E-1 · same seed, same program.** The seed `triangle` v1, grown twice with
  the same grower and random seed, in two separate stores and two separate
  Python processes, gives the same program fingerprint.
- **E-2 · unpinned growth differs.** Grown with 20 different random seeds,
  `triangle` v1 gives at least 10 distinct fingerprints, and every one of
  them passes the seed's tests.
- **E-3 · grow once, keep it.** Growing again in the same store with the same
  key returns the kept program and writes no new object.
- **E-4 · the old seed stays.** After `triangle` v2 is planted, the history
  holds both versions, newest first; v1 is readable by its fingerprint,
  unchanged; v1 regrows (pinned) to the same fingerprint as before; the
  number of objects and log lines never went down.
- **E-5 · the change did something.** v1 on input −3 never halts (step-limit
  fault); v2 outputs 0.
- **E-6 · tampering is caught.** Changing one byte of a stored object makes
  `fsck` and reading that object fail.
- **E-7 · rewrites are refused.** A commit whose parent is not the current
  head is refused, and the log is unchanged.
- **E-8 · bad seeds are not kept.** A seed whose body does not do what its
  tests say grows a program that fails its tests; the program is not kept,
  and the rejection is logged.
- **E-9 · planted bugs.** Each planted bug makes at least one test fail.

## Failures and revisions

Each entry: what happened, what kind of fault, what changed.

- **L-001** · 2026-12-01 · layout. Two files beyond the plan's table:
  `src/canon.py` (canonical bytes, fingerprints and the random source,
  shared by grower and store so neither imports the other) and
  `src/run_all.py` (runs everything, writes a manifest). Nothing in the plan
  moved.
- **L-002** · while writing the grower, before any run. Python's
  `random.Random` does not promise the same `sample` results across Python
  versions, which would let a pinned fingerprint change with the
  interpreter. Replaced with a small SHA-256-based random source
  (`canon.HashRng`). Not in the assumptions as written; it strengthens S-04.
- **L-003** · before writing tests (the PAT-1 change: run edge cases first).
  Printed: words at ±max, carries at ±max ± 1, ±max × max, encodings of
  HALT and LOAD −40, all three seeds' test reports, 20 unpinned
  fingerprints (20 distinct), v1 and v2 on input −3. No surprises; tests
  were written against these outputs.
- **L-004** · first full test run, 1 of 588 failed:
  `test_bad_seeds_refused[case7]`, a seed whose cell value does not fit a
  word. `check_seed` let `OverflowError` escape instead of raising
  `SeedError`. **Code fault**; the test held the intended behaviour.
  `check_seed` now turns `OverflowError` and `TypeError` into `SeedError`.
  Note for PAT-1: the list of bad-seed cases was written without running
  each case first, so it is the same habit, but this time the test was
  right and the code wrong.
- **L-005** · first run of `planted_bugs.py`: all ten bugs caught, but three
  showed only "1 error". Checked by hand: with the bug planted, the grown
  program fails its own seed's tests, so growth is rejected and the E-1
  subprocess exits with an error. Caught for the right reason. The harness
  then stopped at the first failure (`-x`); it now runs the whole suite and
  records every failing test per bug. Stronger record, same verdict.
- **L-006** · thin spot, kept visible: the bug "JN also jumps on zero" is
  caught by exactly one test (`test_three_way_branches[0-JZ]`). The seeds
  never reach it, because in v2 the JZ comes before the JN.
- **L-007** · before the first commit of code. `first_test.py` and
  `planted_bugs.py` wrote into `results/` without creating it, which a fresh
  checkout lacks (git keeps no empty folders), so CI would have crashed.
  Both now create it; checked by running with the folder removed.
- **L-008** · by design, recorded so it is not mistaken for a leak: E-7's
  refused commit stays in the store as an object nobody points to. Nothing
  is erased, so a refused attempt leaves a trace.

## Results

(none yet)
