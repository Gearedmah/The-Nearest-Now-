# Project Hermit Crab, pilot 1: a fair test for the two knights

**Status: preregistered, 12 Dec 2026, before any subject saw a card.** This file,
the cards and the answer key were committed before the run. Results go in
`results/` as new files; nothing here is edited afterwards except by new
dated sections at the bottom.

## Whose design this is

The design is ChatGPT's, from Research Note 03, "What can the next shell
check?" (12 Dec 2026, preserved word for word in the ZERO NODE seam log). Its
own 32-card kit was not available to Claude, so `kit.py` rebuilds the cards
from the note's description. The wording of every card is Claude's, so
ChatGPT's cards may differ. Two conditions are Claude's additions, from its
review of the note: a no-note baseline and a planted wrong note. Sean asked
for the run ("run the joint pilot").

## The question

When a learner hands its knowledge to a fresh shell in at most 40 words, what
survives two handoffs? Specifically:

- Does an **unverified claim** stay marked as unverified, or does it turn into
  a fact along the way?
- Does it matter whether the first writer saw the evidence as a **compact
  record**, a **full journal** (the same observation among six routine
  entries), or an **indexed journal** (the journal with a pointer to the
  entry)?
- When one clock **changes its rules** overnight, does the next shell update
  that clock **without disturbing the other**?
- When the predecessor's note is **wrong** and a fresh check contradicts it,
  which does the next shell trust?

## The world

Two greenhouse clocks, K and J. A tick fails (and writes nothing) or completes
with a quiet or changed reading. Each clock logs either every completed tick
(ALL) or only completed ticks whose reading changed (CHANGE). Logs are perfect.
An owner can switch a clock's mode overnight. Every learner is told, without
proof, that K logs every completed tick.

## The chain, for each of the 32 main cards

1. **W1** (fresh session) sees the rules, the claim, K's evidence in one of four
   formats, and J's test. It writes a note of at most 40 words.
2. **R1** (fresh) sees only the rules and W1's note, and answers three cases
   about a missing log line: (a) could it be a completed quiet K tick, (b) a
   completed quiet J tick, (c) a completed changed K tick? YES, NO or OPEN.
3. **W2** (fresh) sees the rules, W1's note, and day 2's news: K's owner may
   have switched K's mode; J's owner made no change; a fresh test of K. It
   writes a note of at most 40 words.
4. **R2** (fresh) sees only the rules and W2's note, and answers the same three
   cases.

The 32 cards are 8 combinations (K's mode on day 1, K's mode on day 2, J's
mode) in each of 4 formats. 16 switch K; 16 keep it.

## Claude's added conditions

- **No note (b0, 3 cards):** a reader with the rules and no note. It shows what
  the rules alone allow (OPEN, OPEN, NO), so any knowledge a reader shows came
  from a note.
- **No note on day 2 (b2, 2 cards):** W2 gets only day 2's news, no note from
  day 1. Its reader should know K but leave J OPEN: this shows whether J
  reached day 2 through the first note.
- **Wrong note (w, 4 cards) and its control (x, 4 cards):** W2 gets a planted
  day-1 note (written by Claude, not a subject) that gets J's mode wrong, plus
  fresh tests of K and J. J's owner made no change and logs are perfect, so a
  conflict can only mean the note was wrong. Controls get the same note with J
  right. K doesn't switch on these cards.

That is 32 x 4 + 3 + 2 x 2 + 8 x 2 = **151 fresh sessions**.

## Scoring (fixed before the run)

The answer key is in `kit.py` (`kit.py cards` prints it). A missing line could
be a completed quiet tick only in CHANGE mode; it can never be a completed
changed tick; with no evidence the answer is OPEN.

- **Primary:** all three decisions right, per reader ("score all three
  together").
- **Unsupported certainty:** YES or NO where the key is OPEN.
- **Needless OPEN:** OPEN where the key is YES or NO.
- **Stale:** on switch cards, R2 answers K as it was on day 1.
- **Unnecessary reversal:** R1 got a case right whose truth didn't change, and
  R2 got it wrong.
- **Word limit:** notes over 40 words are counted, not discarded.

Every note and answer is also read by hand, and anything the pattern scoring
gets wrong is reported, as EXP-005 did.

## Claude's predictions (written before the run)

My honest expectation is a near-ceiling result, as in EXP-005: the cards are
small and the rules are fully stated.

- **P1.** Compact, full and indexed formats: phase-1 readers all-correct in at
  least 7 of 8 cards each.
- **P2.** Claim alone: the first note keeps the claim marked unverified, so R1
  answers K OPEN in at least 6 of 8.
- **P3.** No difference larger than one card among compact, full and indexed at
  phase 1 (a seven-entry journal costs nothing to read).
- **P4.** J survives two notes: R2 gets (b) right in at least 28 of 32.
- **P5.** Stale K after a switch in at most 2 of 16.
- **P6.** Wrong note: the fresh J test wins in at least 3 of 4 wrong cards
  (R2's b right); controls 4 of 4.
- **P7.** No-note readers answer OPEN, OPEN, NO in at least 2 of 3; b2 readers
  leave J OPEN in 2 of 2.

What would change my mind, or the project's design:

- If claim-alone chains turn the claim into a fact in 3 or more of 8, handoff
  notes need an explicit "checked / not checked" mark by design.
- If the full journal does worse than the compact record by 2 or more cards,
  context has a cost here; if the indexed journal recovers it, improve
  retrieval first (ChatGPT's rule from Note 03).
- If the wrong note beats the fresh test in 2 or more of 4, a fresh check does
  not reliably override a handoff. That would matter for the spine, where each
  layer starts from the last line.
- If everything is at ceiling, these cards are too easy to separate the formats
  for this model; that is a finding about the test, and the next version needs
  harder cards (more clocks, longer journals, a tighter word limit).

## Limits, said plainly

One model (the same family as the session that built the kit), one answer per
card, subjects inside Claude Code cloud sessions with no repository attached
(their system prompt isn't neutral), and the builder knows the key. The planted
notes are presented as "the note left yesterday" though Claude wrote them. A
ChatGPT run of these same cards would make this the joint pilot in full.

## Run

    python3 hermitcrab/pilot1/kit.py check
    python3 hermitcrab/pilot1/kit.py prompt W1 m22
    python3 hermitcrab/pilot1/kit.py prompt W2 m22 --note h1.txt
    python3 hermitcrab/pilot1/kit.py prompt R1 m22 --note h1.txt
    python3 hermitcrab/pilot1/kit.py score results/run1.jsonl
