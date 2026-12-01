# UTE-T first test: a ternary machine where seeds replace apps

The first test of Sean's idea from 1 Dec 2026: a ternary computer and OS on
UTE concepts, using the Soviet Setun's balanced ternary, with a built-in
GitHub-type store, and CEDES ("see-dees", seeds) in place of apps. The idea
chain and Claude's pushbacks are in the ZERO NODE seam log (STACK lines of
1 Dec, about 01:29 and 01:30 ET).

This is a software simulation, not hardware, and the grower is a stand-in,
not an AI. See "What this is not" below.

## The question

1. **Same seed, same program.** A seed grown twice, with the same grower and
   the same pinned randomness, gives the same program (same fingerprint)?
2. **Changing the seed keeps the old one.** After the seed changes, is the
   old version still in the history, intact, and does it still grow into the
   same program?

## What came out

All nine expectations, written before any code, passed (`docs/ledger.md`,
results R-01 to R-09):

- **Same seed, same program: yes.** `triangle` v1 grew to the same
  fingerprint (`a8219b61…`) in two separate processes, two separate stores,
  and again after v2 replaced it.
- **The old seed stays: yes.** After v2, the history reads [v2, v1]; v1 reads
  back byte-identical and regrows to the same program.
- **Pinning matters.** Unpinned, the same seed grew 20 different (all
  correct) programs from 20 random seeds. So a store has to keep what grew,
  and it does: growing again reuses the kept program and writes nothing.
- **The change did something.** v1 never halts on −3; v2 outputs 0.
- **Nothing is erased, and tampering shows.** A changed byte or a removed
  log line is caught; a history rewrite is refused; a seed that fails its own
  tests grows a program that is not kept, and the rejection is logged.
- **Ten planted bugs, ten caught.** One of them by a single test only (L-006).

588 tests pass. Eight failures and revisions are logged (L-001 to L-008),
one of them a real code fault caught by a test (L-004).

## The parts

| File | What |
|---|---|
| `src/trits.py` | Balanced-ternary words: −1, 0, +1, least significant first. Add (with a carry-out trit), negate (swap + and −; never overflows), multiply (each multiplier trit adds, subtracts or skips), sign (the leading nonzero trit). |
| `src/machine.py` | 81 words of 18 trits (Setun's memory size). Addresses −40 to +40; code from 0 upward, data at negative addresses. One accumulator, 13 instructions including three-way branching on sign (JN, JZ, JP). The all-zero word is HALT. Overflow, bad instructions, empty input, running off memory and endless loops are faults. The instruction set is ours, not Setun's. |
| `src/grower.py` | Seeds and the stand-in grower. A seed (JSON) holds a name, an intent sentence, named cells, a body in symbolic assembly, and tests. The grower places cells at random addresses and writes each subtraction one of two equivalent ways, so one seed can grow many programs that behave the same. |
| `src/store.py` | The GitHub-type store. Objects are write-once and named by the SHA-256 of their bytes. Seed history is an append-only log, each line chained to the one before by hash. No call deletes or overwrites anything. A commit must build on the current head. Programs are kept by (seed, grower, random seed) and only if they pass the seed's tests. `fsck` re-checks everything. |
| `src/canon.py` | Canonical bytes, fingerprints, and a SHA-256 random source that gives the same choices on every Python version. |
| `src/first_test.py` | The first test, E-1 to E-8, in fresh temporary stores. |
| `src/planted_bugs.py` | Plants ten bugs one at a time in a copy of `src/` and checks the tests catch each. |
| `seeds/` | `triangle_v1` (sum 1..n), `triangle_v2` (also 0 for negative n), `triangle_offbyone` (body wrong on purpose). |

The UTE reading, offered as a reading and not a requirement: in the store,
the history is A (the settled past), the seed is the zero node, and the
grown program is B. In the machine, code runs forward from address 0 and
data sits on the negative side.

## Run it

Python 3.13, standard library plus pytest:

    pip install -r requirements.txt
    python3 -m pytest -q tests          # 588 tests
    python3 src/first_test.py           # E-1 to E-8, writes results/first_test.json
    python3 src/planted_bugs.py         # writes results/planted_bugs.json
    python3 src/run_all.py              # all of it, plus results/manifest.json

The recorded results come from a clean clone of commit e17bdf7; the manifest
holds the versions and a SHA-256 for every input and output. CI runs the
same three steps on every push that touches this folder.

## What this is not

- **Not a claim that ternary is better.** The store and the seeds would work
  the same on a binary machine. This test uses ternary as its machine, it
  does not compare bases.
- **Not an AI grower.** The grower is an assembler with random but
  equivalent choices. It shares one property with an AI grower (one seed,
  many programs) and nothing else.
- **Not Setun.** Word width and memory size are Setun's; the rest is ours.
- **Not an OS, and not about how Claude runs.** Claude runs on Anthropic's
  hardware; nothing here changes that.
- Removing the last line of the log can't be detected from inside the
  store. That needs an outside anchor (open question Q-4).

Open questions for Sean are at the end of `docs/ledger.md`.
