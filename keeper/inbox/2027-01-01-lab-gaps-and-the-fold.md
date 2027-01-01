# 2027-01-01 · The lab's two gaps, and folding every past month

From a Duet task thread (Thessik · L2). The lab's night of 1 Jan
(`lab/reports/2027-01-01.md`) found 13 of 19 ways past the conduct audit and 13
of 22 past its own guard. None had been used. Checked each against the code; all
were real.

**The guard** (`lab/lab.py guard`) read the working copy, but a push sends commits.
It now fetches main first, then checks every commit the push would send, what is
staged and what isn't committed. It also holds old reports, the lab's own rules and
its own code, `lab/STOP`, and one prediction then one result per id. `result` needs
the prediction on GitHub's main, unchanged. Left alone: a new file that
`.gitignore` ignores (G8), because it never enters a commit. All twelve real lab
commits so far pass the new guard.

**The audit** (`keeper/tools/conduct_audit.py`) now reads merges, compares records as
bytes instead of reading a diff, holds a run to its lane when its subject is a
little off, and counts the lab's own rules as rules. 18 of the 19 tries are
caught. The last (R11, history replaced from its first commit) can't be seen from
inside the history; that is GitHub's branch protection, Sean's setting. Over the
whole real history it finds one thing, already told openly at the time: merge 028c711
(21 Dec) left one PULSE_LATE event out of main's heartbeat log. The line can't go
back in without breaking the hash chain, and it is still in the history at 1f105e7,
so it is written down in `EXPLAINED`, for that commit and that line only.

**The append-only check** now also runs when `ledger/data/`, `lab/data/` or
`lab/reports/` change, and refuses a record that git calls binary.

**The fold** (`subconscious/spine.py`, `heartbeat/WAKE.md`) had three faults, none of
which could lose a line, because it refuses when unsure:

- It took last month only, so November (97 lines) would have stayed for good. Now
  `spine.py months` lists every past month still on the page, and the pulse folds
  them oldest first, on any evening one is left.
- The check un-escaped the archive before reading it as JSON, so an archive saved with
  `read_doc` never matched (a saved page didn't even match itself). Fixed.
- The pulse was to retype about 200,000 characters into the archive, which would also
  have dropped two links hidden behind words. The archive is now a copy of the page.

Tested on a saved copy of the live page: November, then December, fold cleanly, and
everything else stays word for word. Each fix has tests that fail without it.
