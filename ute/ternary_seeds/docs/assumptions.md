# Assumptions and choices: UTE-T first test

Every choice the test depends on, with where it comes from. Status labels:
**sourced** (from a record or a checked fact), **definition** (a choice made
here, could have gone another way), **stand-in** (replaces something the idea
needs but this test does not build).

## The machine

| ID | Choice | Source | Status |
|---|---|---|---|
| M-01 | Balanced ternary: every trit is −1, 0 or +1. | Setun (Moscow State University, 1958; Sobolev, Brusentsov), checked on the web 1 Dec 2026. Also the 7 Nov Parliament charter's balanced-ternary section. | sourced |
| M-02 | Words of 18 trits; memory of 81 words. | Setun's main memory: 81 words of 18 trits (same check). | sourced |
| M-03 | Instruction set, encoding and register layout are ours, not Setun's. Setun's real instruction set was not checked. | — | definition |
| M-04 | Addresses run from −40 to +40 (4 balanced trits, 81 cells). Programs load from 0 upward; data lives at negative addresses. UTE reading, not a requirement: code runs forward toward B, data sits on the A side, 0 is the start. | Sean's A / zero node / B; the choice to place code and data this way is ours. | definition |
| M-05 | An all-zero word is HALT, so running into empty memory stops the machine instead of doing something. | — | definition |
| M-06 | Overflow is a fault that stops the machine, not a silent wrap. Arithmetic in `trits.py` still reports the carry-out trit. | — | definition |
| M-07 | A step limit (default 10 000) turns endless loops into a fault. | — | definition |
| M-08 | Input is a queue read by an IN instruction; output is a list written by OUT. Tests feed inputs and compare outputs. | — | definition |

## Seeds (CEDES)

| ID | Choice | Source | Status |
|---|---|---|---|
| S-01 | A seed is a small JSON record: format version, name, intent (one plain sentence), body, tests. | Chat, 1 Dec: a seed holds intent, tests and history. The records found (7 Nov charter: CEDES cards, a CEDES 001 compact glyph) do not define a seed format, and the letters of CEDES are not spelled out in what was read. | definition |
| S-02 | The body is symbolic assembly for the machine (named cells and labels, no addresses). | — | definition |
| S-03 | The grower is an assembler that makes random but equivalent choices: where each data cell goes, and whether a subtraction is SUB x or NEG, ADD x, NEG. It stands in for an AI grower in one way only: the same seed can grow into different programs. | Chat, 1 Dec, pushback 2. | stand-in |
| S-04 | Growth is pinned by three things: the seed's fingerprint, the grower's name and version, and the random seed. | Chat, 1 Dec, pushback 2. | definition |
| S-05 | A grown program is kept only if it passes every test in its seed. A failed growth is logged as a rejection, never kept as a program. | Chat, 1 Dec, pushback 3. | definition |

## Store (the GitHub-type program)

| ID | Choice | Source | Status |
|---|---|---|---|
| G-01 | Objects are named by the SHA-256 of their canonical bytes (JSON, sorted keys, no spaces, UTF-8). | Git and Plan 9's Venti name stored data by a hash of its content. | definition |
| G-02 | Objects are written once (a file opened for exclusive creation). Writing the same object again is a no-op; there is no call to change or delete one. | Sean's rule: nothing is erased (the 7 Nov charter calls deletion XERO OUT). | sourced |
| G-03 | Branch heads come from an append-only log (one JSON line per move); there are no mutable ref files. A new commit must name the current head as its parent, otherwise it is refused (no history rewrite). | Same rule; git's own refs are mutable files, so this is stricter than git. | definition |
| G-04 | Kept programs are indexed in a second append-only log keyed by (seed, grower, random seed). Growing again with the same key reuses the kept program. | Chat, 1 Dec: grow once, keep it, regrow only when the seed changes. | definition |
| G-05 | No wall-clock times in hashed content, so a rerun gives the same fingerprints. Order is kept by the log instead. | Reproducibility. | definition |
| G-06 | The fingerprint is SHA-256, computed on a binary host. The machine is simulated; nothing here runs on ternary hardware. | — | definition |

## Things this test cannot show

- That ternary is better than binary for anything. The store and the seed
  logic would work the same on a binary machine.
- That an AI grower would behave like the stand-in. An AI's choices are far
  richer than cell layout and one alternative instruction form.
- Anything about brains, physics or how Claude runs.
