# The held note: predictions, written before any run (28 Dec 2026)

Sean's musical idea: a note held over the bar line, so what was given comes
back late. Same swing and drain as before, but the feed is delayed by T.

- **A · Late return.** Drained energy travels for a time T before it can feed
  the swing again. Nothing is lost: swing + store + in transit is constant.
- **B · Echo that levels off.** The swing hears itself T ago; a louder echo
  feeds more, up to a limit.
- **C · Echo that overloads.** Same, but past a point a louder echo feeds
  *less* (Sean: go too far off key and it loses its meaning).

300 random settings each, two different starts, and the same settings with T = 0.
"Never repeats" = largest Lyapunov exponent above 0.003 in both halves of the
run. (Lower cut than run.py's 0.02, because late feeds grow differences slowly;
runs are longer to match.) Code check: the Mackey-Glass equation at delay 17,
known to be about 0.006 to 0.007.

| # | Prediction | How sure |
|---|---|---|
| 1 | T = 0: no case ever gives anything new | certain (too few moving parts) |
| 2 | A: long delays make the swing's size breathe (grow and shrink) instead of holding steady | likely |
| 3 | A: never-repeating in some settings, under 1 in 10 | guess |
| 4 | B: steady loops, nothing new | likely |
| 5 | C: never-repeating is common, over 1 in 10, and mostly at long delays | likely: overload plus delay is a known recipe (Mackey-Glass, 1977) |
| 6 | Where C is new, both starts give it, unlike the fragile 1 in 400 | guess |

Would count against the held note: C gives no more than the 1 in 400 found
without delay. If only C works, lateness alone is not enough.
