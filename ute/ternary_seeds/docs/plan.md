# Plan: UTE-T first test (ternary machine, seed store)

Written 2026-12-01 by a Claude Code session, before any code, at Sean's
call ("build the first test"). The idea chain is in the ZERO NODE seam log
(STACK lines of 2026-12-01, about 01:29 and 01:30 ET): a ternary computer
and OS on UTE concepts, Setun's balanced ternary as the starting
architecture, a built-in GitHub-type store, and CEDES ("see-dees", seeds)
in place of apps.

## The question

Can a seed stand in for an app on a ternary machine, with nothing erased?
Concretely, the first test asks two things:

1. **Same seed, same program.** Grown twice, from the same seed with the
   same grower and the same pinned randomness, does it give the same
   program, checked by fingerprint?
2. **Changing the seed keeps the old one.** After a seed is changed, is the
   old version still in the history, intact, and does it still grow into
   the same program it grew into before?

Plus the pushbacks given in chat on 1 Dec, each turned into a check:
unpinned growth can give different programs (so pinning matters); a grown
program must pass the seed's own tests before it is kept; a kept program is
reused, not regrown.

## Scope

In scope: a balanced-ternary word library, a small Setun-inspired machine
simulated in software, a seed format, a stand-in grower, an append-only
content-addressed store, and the first test with its controls.

Out of scope: an OS, real ternary hardware, an AI grower, anything about
brains, physics, Claude's own running, or any claim that ternary is better
than binary. This test uses ternary as the machine it runs on; it does not
test ternary against binary.

Nothing outside `ute/ternary_seeds/` changes, apart from one CI workflow
file so the tests run on push.

## Layout

| Path | What |
|---|---|
| `README.md` | what this is, how to run it, results, non-claims |
| `docs/plan.md` | this plan |
| `docs/assumptions.md` | every choice made here, with its source |
| `docs/ledger.md` | append-only: expectations (written now), failures, results |
| `src/trits.py` | balanced-ternary words: convert, negate, add, multiply, sign |
| `src/machine.py` | the machine: 81 words of 18 trits, accumulator, 13 instructions |
| `src/grower.py` | seed format, the stand-in grower, fingerprints, running a seed's tests |
| `src/store.py` | the store: write-once objects, append-only log, history, fsck |
| `src/first_test.py` | runs the first test and its controls; writes `results/first_test.json` |
| `src/planted_bugs.py` | copies `src/`, plants one bug at a time, checks the tests catch it |
| `seeds/` | the seeds used (JSON) |
| `tests/` | pytest |
| `results/` | JSON outputs and the pytest log |

Standard library only, plus pytest.

## Steps

1. **Trits.** Exhaustive checks at small widths (every pair of 4-trit
   words), random checks at 18 trits, against Python integers: round trip,
   negation, addition with its carry-out trit, multiplication, sign = sign
   of the leading nonzero trit, negation never overflows.
2. **Machine.** One test per instruction; programs that halt, fault on an
   unknown instruction, fault on overflow, fault on running off memory,
   fault on the step limit.
3. **Grower.** Seeds are JSON: name, intent, body (symbolic assembly),
   tests. The grower lays the program out in memory and makes choices an AI
   grower would also have to make, drawn from a random source: where each
   data cell goes, and which of two equivalent forms a subtraction takes.
   This is a stand-in, said plainly in the README: it is an assembler with
   random but equivalent choices, not an AI.
4. **Store.** Objects are written once and named by the SHA-256 of their
   canonical bytes; the log is a file that is only appended to; a seed's
   history follows parent links. No delete and no overwrite exist in the
   API. A rewrite (a commit whose parent is not the current head) is
   refused. `fsck` re-hashes every object and walks the log.
5. **First test and controls** (expectations E-1 to E-8 in the ledger,
   written before any code).
6. **Planted bugs.** At least six, each planted in a copy of `src/`; each
   must make the tests fail.
7. Run everything from a clean checkout; record results, failures and
   revisions in the ledger; README last.

## Order of commits

1. This plan, the assumptions and the ledger's expectations, before code.
2. Code and tests.
3. Results from a clean run.
