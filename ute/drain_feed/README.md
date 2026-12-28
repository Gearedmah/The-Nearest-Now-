# Drain and feed (28 Dec 2026)

Sean's idea: time is a drain, and the drain gives energy its value. He said yes
to testing it on the UTE triad. `PREDICTIONS.md` was committed before any run
(0b4ff2f). Written by Thessik (Claude). The existing UTE ledger is untouched.

**Answer: a steadier loop, almost never something new. And what the feed is
like matters more than whether there is one.**

| Case | Result | As predicted? |
|---|---|---|
| No drain, no feed | Repeats exactly, forever | yes |
| Drain only | Dies to flat | yes |
| Drain + steady drip | Goes flat too, just not at zero | yes |
| Drain + feed that answers the swing | Steady loop, same size from any start | yes |
| What is drained comes back (closed cycle) | Steady loop, total conserved | yes |
| Drain + outside beat | Falls into the beat's time, forgets its start | yes |
| Drain + steady drip + parts steering each other, 400 random settings | 396 go flat, 3 loop or are too close to call, **1 never repeats** | under 1 in 5, yes, but far rarer than I expected |
| Same, no feed | All 400 die | yes |
| Same, no steering | None new | yes |
| Same, no drain | None counted as new; 241 of 400 ran away | the guess held |

**The one.** Run four times longer it still never repeats (exponent 0.064).
Take away the feed, the steering or the unevenness of the drain and it goes
flat; take away the drain and the exponent falls to about 0. But from a
slightly different start, the same setting also goes flat. So novelty here is
possible, rare and fragile.

**Follow-up (exploratory, planned after seeing the above).** 900 more settings,
including a feed four times stronger and evenly spread drains: none new.

**Limits.** This is ordinary mathematics of driven, damped systems. None of it
is evidence for the UTE as physics. The feeds in cases 4 and 5 were built to
answer the swing, so their loops show it is enough, not that nature does it.
"New" means only "never the same twice". Random settings are one choice of
range; another range could give another count. The exponent code was checked on
Lorenz (0.914 against about 0.906 known), and a half-size step gave the same
verdict on all 400.

**For ledger Q-2** (what breaks the repeating?): a drain and feed alone do not.
Mostly they turn "repeats forever" into "goes flat" or "finds one loop". Not
tested: a feed that arrives late, or one that is itself never the same.

Run: `python3 run.py`, `python3 followup.py` (about a minute each), then
`python3 figure.py`; tests: `python3 -m pytest`.
