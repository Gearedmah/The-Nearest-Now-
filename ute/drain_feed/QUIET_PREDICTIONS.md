# A key that never sings: predictions, written before the scored run (29 Dec 2026)

`forger.py` broke the key by listening to its tune. So this key keeps quiet. The lock
asks a new question every time: a random starting point for the three corners. Key and
lock each run from there in private, and the key says one thing: where its first corner
is after a set time. Sean said "Yes" to building it and counting how many answers a
forger must overhear.

- **Door:** 20 new questions, every answer within 1% of the usual swing.
- **Forger:** knows the kind of model, the usual ranges, every question and every
  overheard answer. It starts from 24 random guesses and improves them until they give
  the answers it heard. Against the long run it also gets a tougher try: the best 24 of
  10,000 guesses to start from.
- **Private run:** short (50) or long (200).

**Practice** (8 old keys): short run, opened or nearly for 3 of 8 keys with 8 answers, 5 of
8 with 32. Long run, none, with up to 32. A copy 0.01% off ends 0.08% wrong after the
short run, 0.7% after the long.

## Pass marks (the first 24 keys the forger met in `forger.py`)

1. The true key opens, 24 of 24, both lengths (built in: same numbers, same sums).
2. **Short run, broken:** with 32 answers the forger opens at least 12 of 24.
3. **Long run, stands:** at most 1 of 16 with 32 answers (either try), and at most 1 of 8
   with 128 answers.
4. **It wears well:** a true key worn by 0.01% in every number still opens the long lock
   at least 90% of the time.
5. **Only the search protects it:** given a start within 3% of every number, the forger
   opens the long lock for at least 12 of 24.

I expect 1 to 3 to hold, 4 to fail, 5 a coin toss. Not scored: 8 and 16 answers, other
head starts, a wear of 0.001%.

**What this cannot show:** that it is safe. A forger who fails is one simple forger with
a few minutes. Real locks rest on sums that many people have tried to undo for years.
Not for protecting anything. Nothing changed after seeing results.
