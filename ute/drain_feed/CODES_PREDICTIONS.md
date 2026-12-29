# One hinge, two codes: predictions, written before the scored run (29 Dec 2026)

Sean's guess at why some movers fall into a rhythm: adding from 0 and subtracting from 0
go by different rules, so the gate needs one code to go one way and another to go the
other way, sharing the hinge. Then: "Rheimann vs. Collateral. Rules for the lock", which
I read as Riemann vs. Collatz. My reading, for the model:

- **Riemann lock:** the same code both ways. (In Riemann's zeta the two sides of the
  middle line mirror each other.)
- **Collatz lock:** a different code each way. (Collatz has two rules: halve the even
  ones, triple the odd ones and add 1.)

This borrows the names for "mirrored" and "two rules". It tests neither problem.

## The model

`together.py` without its old gate. Each corner has one door to the store, used both
ways: getting (adding) and losing (subtracting). Its 0, the hinge, is the corner's
balance point, where the door is exactly 1. Away from it, each way is multiplied by
exp(-code · h), h running from -1 (empty) to 1 (very full). Code above 0: narrower when
full. Below 0: wider when full.

| Door | in | out |
|---|---|---|
| none | 0 | 0 |
| Riemann A | +0.3 | +0.3 |
| Riemann B | -0.3 | -0.3 |
| Collatz, stirring | -0.3 | +0.3 |
| Collatz, calming | +0.3 | -0.3 |

**Known on paper:** right at the hinge the same code both ways cancels, so it cannot
change whether a corner can sit still. Only the difference between the codes can.

**Practice** (150 old settings, short run): never repeat 44 with no door, 52 and 43
Riemann, 58 and 44 Collatz. As a share of those that keep moving: 37%, 43%, 36%, 43%, 50%.

## Pass marks (300 fresh settings, seed 8128, first start)

1. Totals to 0, to one part in a billion, and nothing goes below zero.
2. Riemann locks change how many keep moving by 6 or fewer.
3. Collatz locks change it by 15 or more: stirring up, calming down.
4. The stirring Collatz lock gives at least 15 more that never repeat than either
   Riemann lock.
5. **Sean's guess:** of those that keep moving, the share that never repeat is at least
   10 points higher with the stirring Collatz lock than with either Riemann lock.

I expect 1 to 3 to hold, 4 a coin toss, 5 to fail. Not scored: the same for the second
start. Nothing changed after seeing results.
