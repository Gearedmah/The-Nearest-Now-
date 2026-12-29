# Trying to break the key: predictions, written before the scored run (29 Dec 2026)

`key.py` made a lock no fake opened. I offered to be the forger; Sean: "Yes".

- **The forger** knows the kind of model and the usual ranges, and none of this key's
  six numbers (three drains, delay, hump, total). It only listens to the one corner,
  for 650 of time. It guesses 16 sets of numbers, improves each until it predicts what
  it heard, and starts over up to three times when its best copy predicts badly.
- **Then** the copy runs by itself, as a key, at the real lock: the same door as
  before, 0.1%, nudges on.
- **Noise:** the lock hears the key with random noise added, as a share of its swing.
  The door is set just wide enough to let 95% of the true keys in.

Practice on 32 old keys: 20 forged, and every copy the forger trusted did open. With 1%
noise no 1% fake got in; with 5% noise 20 of 32 did.

## Pass marks (the 94 never-repeating keys of `key.py`; the forger tries the first 40)

1. **The forger breaks it:** opens at least 20 of 40, only by listening.
2. **It knows when it has:** at least 95% of the copies it trusts open the lock.
3. **The lock stands 1% noise:** at least 95% of fakes with every drain 1% off stay out.
4. **The lock stands 5% noise:** the same, at 5%.
5. **Noise does not stop the forger:** hearing with 1% noise, it still opens at least 12
   of the first 24, at the door set for 1% noise.

I expect 1, 2, 3 to hold, 4 to fail, 5 a coin toss (no practice run). Not scored: fakes
5% and 20% off. A key that is not forged here is not shown to be safe: this forger is
simple and gives up after three tries. Nothing changed after seeing results.
