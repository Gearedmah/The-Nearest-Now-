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

From a clean clone of e17bdf7, run with `python3 src/run_all.py` on
2026-12-01 (Python 3.13.18, pytest 9.1.1). Every output is hashed in
`results/manifest.json`. Status labels: **passed as predicted**, **failed**.

| ID | Expectation | Result | Status |
|---|---|---|---|
| R-01 | E-1 same seed, same program | `triangle` v1, pinned at 20261201, grew to `a8219b61…360954` in two separate processes and stores and once in-process: three identical fingerprints. | passed as predicted |
| R-02 | E-2 unpinned growth differs | 20 other random seeds gave 20 distinct programs (predicted ≥ 10); all 20 passed the seed's 4 tests; none rejected. | passed as predicted |
| R-03 | E-3 grow once, keep it | Growing again with the same key returned the kept program; object and log counts identical before and after (44 objects, 21 kept growths). | passed as predicted |
| R-04 | E-4 the old seed stays | History after v2: [v2, v1], newest first, v2's parent is v1. v1's seed reads back byte-identical by its fingerprint `c5e9064e…`; its kept program is still indexed; v1 regrown pinned in a fresh store gave `a8219b61…` again. Counts never went down across six steps. | passed as predicted |
| R-05 | E-5 the change did something | v1 on input −3: step-limit fault (counts down past zero forever). v2 on input −3: outputs 0. | passed as predicted |
| R-06 | E-6 tampering is caught | One byte changed in v1's stored seed: reading it is refused and `fsck` names that object (exactly one problem). One middle log line removed: `fsck` reports "log.jsonl line 2: chain broken". | passed as predicted |
| R-07 | E-7 rewrites are refused | A commit on v1 (bypassing v2) was refused; log unchanged; head still v2. The refused commit stays as an unreferenced object (L-008). | passed as predicted |
| R-08 | E-8 bad seeds are not kept | `triangle_offbyone` grew a program that output 0 for n = 1 and 6 for n = 4 (its tests expect 1 and 10); not kept, not indexed, rejection logged with the report. | passed as predicted |
| R-09 | E-9 planted bugs | 10 of 10 caught; the bug-free control passes. Tests failing per bug: 22, 13, 1, 17, 7, 3, 4, 3, 3, 4 (the 1 is L-006). | passed as predicted |

Final main store: 51 objects, 3 log lines, 22 kept growths, 1 rejection;
`fsck` sound. 588 tests pass.

### What this does and does not show

- It shows the mechanics work as designed: a seed grows the same program
  every time its growth is pinned, the old seed and its program survive a
  change, and the store refuses rewrites and notices tampering.
- It shows pushback 2 from the chat concretely: without pinning, one seed
  gave 20 different programs from 20 random seeds, all correct. With an AI
  grower the spread would be far wider, so the store has to keep what grew.
- It does not show that ternary helps. Nothing here depends on base 3; the
  same store and seeds would work on a binary machine.
- The grower is a stand-in (assumption S-03). An AI grower would add a
  question this test cannot reach: whether a seed's tests are enough to
  catch a wrong program the AI grows. Here the off-by-one seed was caught by
  its tests, but its tests were written by the same hand as its body.
- Removing the last log line cannot be detected from inside the store; that
  needs an outside anchor (the heartbeat's chain, or a commit in git).

## Open (for Sean, and for an independent review)

- Q-1: What should a seed hold in the real design: plain-language intent
  only, or intent plus tests (as here)? Who writes the tests?
- Q-2: Should the next step put a real AI in the grower seat (the same seed
  grown by different models, the Parliament's cross-vendor idea), and count
  how often its tests catch a wrong program?
- Q-3: Do the 7 Nov CEDES cards (compact glyphs) map to these seeds, or are
  they a different thing?
- Q-4: Should the store anchor its log outside itself (for example, a hash
  of the log's last line written into the ZERO NODE or the heartbeat log)?
