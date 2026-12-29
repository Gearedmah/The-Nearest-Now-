# Half a notch each: predictions, written before any run (29 Dec 2026)

Sean: "The key only gets marked by USAGE." and "They notch each other with half a
number...each half is irrational". Built as:

- Nothing changes unless the lock opens.
- When it opens, key and lock each make up a random half and hand it over. Both turn all
  six numbers by the two halves together, round a circle 20% wide about where the key
  began (10% either way). So they stay exactly alike, and neither picks where it goes.

Halves are random, not irrational: a computer keeps only so many digits. What the idea
needs holds anyway: on a circle, one half alone says nothing about where the two together
land.

**Known beforehand:** the owner always stays in step. A thief who has a copy *and* hears
every half, spoken in the open, stays in step too; real systems (rolling and "ratchet"
keys) scramble the halves for that reason. A thief who uses a fresh copy before the owner
takes over the lock, and the owner, shut out, finds out at once.

## Pass marks (the 24 keys of `aging.py`, long quiet lock, 20 questions)

1. After 100 uses the owner still opens 24 of 24 (built in).
2. A copy stolen just before **one** use is shut out after it: at least 22 of 24.
3. **The listening thief falls behind:** has a perfect copy, misses one single use, then
   overhears all of the next visit, answers included, and tries to mold back (from its old
   copy and 23 guesses inside the circle): opens at most 6 of 24.
4. **Notching does not dull the key:** over 100 uses, at most 5% of the notched keys have
   answers that swing less than a fifth as much as when new (a key that always gives nearly
   the same answer is easy to fake).

No practice was run. I expect 1, 2 and 3 to hold and 4 to be likely. Nothing changed after
seeing results. Not for protecting anything.
