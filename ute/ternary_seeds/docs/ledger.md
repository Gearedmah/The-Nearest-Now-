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

(none yet)

## Results

(none yet)
