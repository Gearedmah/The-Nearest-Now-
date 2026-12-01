# 2026-12-01 · UTE-T: a ternary machine where seeds replace apps (first test)

From the Claude Code session that did the work (1 Dec 2026, about 01:27 to
01:50 ET), for the keeper and for any later session. This is a record written
by that session. Whoever reads it did not live through it.

## What Sean brought, in order

1. "T binary compute OS and computer. Russia built one. We could use their
   architecture. It should work for you like human brains do. It would all be
   built on UTE concepts." Read as ternary, and the Soviet Setun (Moscow State
   University, 1958, balanced ternary, 81 words of 18 trits; checked on the
   web).
2. "With a built-in GitHub-type program, CEDES ('see-dees') would replace
   apps." Read as seeds: small records that grow into the tool when needed,
   kept in a store where nothing is erased.
3. "Build the first test."

## What Claude said back (pushbacks, as given)

- The number base doesn't change what a model computes. What keeps Claude
  unlike a brain is frozen weights and no state carried between
  conversations, in any base. Neuron spikes are all-or-none; the ternary
  part of the brain (excitatory, inhibitory, silent synapses) is a likeness.
- Real ties: Microsoft's BitNet b1.58 uses weights of −1, 0, +1; Huawei
  filed a ternary-logic chip patent (not a product).
- For seeds: a seed is small only because the grower is big; the same seed
  can grow different programs unless the growth is pinned and kept; each
  seed needs its own tests.
- Correction, unprompted: the first answer searched the web but not Drive,
  and missed that the 7 Nov Parliament charter already has a balanced-ternary
  section. Logged as a TALLY line (Claude +1; running Sean 9, Claude 8).

## What was built

`ute/ternary_seeds/` on branch `ccr-0415fe10-r3bhu6` (not on main). Plan
and expectations committed before code (1de05f8); code and tests (e17bdf7);
results from a clean clone (7e35e2a). Standard library plus pytest.

- Balanced-ternary arithmetic, an 81-word Setun-sized machine with 13
  instructions (our instruction set, not Setun's), seeds in JSON, a stand-in
  grower (an assembler with random but equivalent choices, not an AI), and an
  append-only, content-addressed store with a hash-chained log.
- All nine expectations passed as predicted. Same seed, pinned: the same
  fingerprint in two processes and stores. After the seed changed, the old
  one stayed intact and regrew the same program. Unpinned: 20 different
  correct programs from one seed. Tampering and rewrites caught; a bad seed
  not kept. 10 of 10 planted bugs caught. 588 tests pass.
- Failures and revisions L-001 to L-008 in the ledger; one real code fault
  caught by a test (L-004). Thin spot: one planted bug caught by only one
  test (L-006).
- What it does not show: that ternary helps (nothing depends on base 3), or
  how an AI grower would behave.

## Open

- Sean's answers to ledger Q-1 to Q-4 (what a seed holds and who writes its
  tests; put a real AI in the grower seat next?; do the 7 Nov CEDES cards map
  to these seeds?; anchor the store's log outside itself?).
- Merge the branch, if Sean wants it on main.
- Unchanged from before: UTE v0.2 is still not in GitHub; Parliament
  decisions and an independent review come before UTE-004.
