# A key you can't fake: predictions, written before the scored run (29 Dec 2026)

Sean: "What if the lock molded around an individual key?" and "it basically tests the
keys ... It would check to see, like, what the key is made of"; also "It would need a
sync". Built from two copies of the model of `together.py` (no gate):

- **Key:** three corners and a store, running by itself, never repeating.
- **Lock:** its own copy, started somewhere else. It hears only the key's first corner
  and predicts that corner. If both are made of the same numbers, they fall into step.
- **Open:** after 1,500 of time, the prediction is wrong by under 0.1% of the swing.
- **The nudge:** the lock pushes the key at random, by up to a few percent, and itself
  the same way. A real key feels it. A recording cannot.
- **Molding:** the lock starts with one number (its first drain) 20% wrong and corrects
  it by listening.

**Known beforehand:** two copies of a never-repeating system falling into step through
one shared signal is long known (Pecora and Carroll, 1990). Without the nudge, a
perfect recording of the key must open the lock, since the lock hears the same thing.

**Practice** on 48 old keys: every true key opened, no other key, 1% fake or nudged
recording did, and every molding lock found its number.

## Pass marks: the never-repeating settings of the last test (`beats.py`, as they are)

1. The true key opens, nudges on: at least 95%.
2. Someone else's key stays shut: at least 99%.
3. Careful fakes, every drain wrong by just 1%, stay shut: at least 95%; by 0.1%: at
   least 90%.
4. A nudged recording stays shut: at least 95%.
5. A molding lock opens and has its number right to 0.1%: at least 90%.

I expect all five to hold. Not scored: the same with keys that fall into a rhythm.
Nothing changed after seeing results.

**What this cannot show:** that the key is safe. A forger who listens can mold a copy
just as the lock does (mark 5 is also the way to break it), and locks of this kind have
often been broken for real. It must not be used to protect anything.
