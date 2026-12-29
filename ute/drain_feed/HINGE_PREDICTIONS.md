# The dot as a hinge: predictions, written before any run (29 Dec 2026)

Sean's answer to "should I hold steady, or leave room for something new?": the
dot is a hinge between two sides. Two triangles, one on each side, share one
center dot. The pin stays still while something swings on it. Earlier scores stay
as they are. About the model only.

## The model

Each side is the full-strength triangle from the pivot test, with the quark dot's
pull (loose near, steady far), same strength per corner. The one dot is pulled by
all six corners, averaged. **Unlinked pair**, the matched comparison: the same two
triangles, each with a dot of its own.

300 fresh settings, same ranges as the pivot test. The two sides share T, n, k, w
and r, but each has its own drain, so they are not copies. **Unlike corners:** all
six drains differ. Two starts, different on each side. Read from time 500 to 2500.

## "The inverse side"

It could mean opposite sign, arrows running the other way, or both. In this model
none of these makes a different hinge. The rules treat plus and minus alike, so a
side with its sign flipped, seen by a flipped dot, is the same side with a flipped
start. The dot hears only the sum of a side's pulls, so it cannot tell which way
round the arrows run. (Checked in `test_hinge.py`.) So one version is run. If the
inverse side matters, it needs a dot that hears more than a sum.

## Words

- **Still:** the dot's swing is at most a quarter of the swing of the calmer side,
  and both sides keep moving.
- **Carries:** at time 500 WAS on the second side is bumped by 1. Within six sides'
  time the first side is off its un-bumped line by at least 10% of its swing
  (root mean square). Unlinked, this is exactly 0.
- **In step:** some corner on one side matches some corner on the other at 0.9 or
  more (correlation, either sign). Two linked copies falling into step is not a
  hinge: nothing swings.
- **Never repeats:** as before. For the pair, it is enough that one side does it,
  linked or not.

## Pass marks (each from both starts)

1. **The pin stays still:** in at least 150 of 300.
2. **Room for something new:** at least 15 more settings never repeat than in the
   unlinked pair.
3. **It carries:** in at least half of the settings that pass "still".
4. **Each side swings its own way:** at least half of the "still" settings are not
   in step.
5. **A hinge, all at once:** still, carries and not in step in at least 75 of 300.
6. **Unlike corners:** at least half as many as in 5.

Not scored: never-repeating settings with a still dot; both sides turning; in step
when unlinked.

## What I expect

There is a catch in the idea as built: a pin that is perfectly still tells each
side nothing about the other. Still and carries pull against each other. So 1 and 4
pass, 3 fails, 5 fails. 2 fails: the same calming pull is there. 6 a coin toss.

No setting, range or mark will be changed after seeing results.
