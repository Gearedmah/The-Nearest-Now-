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

## The held note (same day)

Sean's musical idea: what was given comes back *late*, over the bar line.
Predictions first (`HELD_NOTE_PREDICTIONS.md`, 42ba1f8), then `held_note.py`,
then checks planned after seeing the results (`held_note_check.py`).
300 random settings each:

| Feed | Never repeats | Otherwise |
|---|---|---|
| Any of the three, on time | 0 | |
| A · what is drained returns late, nothing lost | 0 | about half hold steady, about half breathe (grow and shrink) |
| B · late echo, louder always feeds more | 0 | steady loops, 5 flat |
| C · late echo, too loud feeds less | **58 (19%)**; 53 from another start, 44 from both | steady loops and breathing, 5 flat |

**Answer: yes, but lateness alone is not enough.** It takes a late return *and*
a point where too much loses its meaning. Longer delays do it more often (4 of
90 for the shortest third, 35 of 107 for the longest).

**How solid.** Of the 58, 51 still never repeat at half the step and 1.5 times
the length, so call it 17%. Three of the seven that dropped were still
borderline. The half-step scan (a shorter run) agreed on 276 of 300. The code
gives 0.0053 on Mackey-Glass, a little under the 0.006 to 0.007 expected.
In A, some breathing slowly fades: 165 settings at time 700, 138 at 2200.

**Against the predictions.** 1, 2, 4 and 5 held. 3 held only in that it guessed
"under 1 in 10"; it was none. 6 mostly held (44 of 58).

**Limits.** Delay plus overload making endless variety is known mathematics
(Mackey-Glass, 1977), found here in the triad's swing, not discovered. It is not
evidence for the UTE as physics. The delay and the overload were put in by hand.

**What it does for earlier failures.** It is a working candidate for ledger Q-2
(what breaks the repeating) and fits the spec's own feedback loop, where
inherited history informs what comes next. It does not help R-05 (no physical
scale): the delay is one more number nobody has explained. It does not touch
claims that failed against observation.

## WAS is what IS used to be (29 Dec 2026)

The held note with nothing bolted on: WAS(t) = IS(t − T) inside the triad's own
equations. Four pass marks were written first (`WAS_IS_PREDICTIONS.md`,
2341042); then `was_is.py`. **Verdict: missed two of four, narrowly.** By the
rule set beforehand, the held note does not rescue the model in its own terms.

| Pass mark (overload version, 300 settings) | Result | |
|---|---|---|
| 1. At least 30 never repeat | 28 | **missed** |
| 2. At least 30 from each start, half of them shared | 28 and 26; 22 shared | **missed** (the count; the sharing passed) |
| 3. None runs away, under 30 go to rest | 0 away; 5 and 2 at rest | held |
| 4. None never repeats without the delay | 0; all 300 repeat | held (nearly free, as said beforehand) |

A run at half the step gave 30, 27 of them the same settings. That was a check
on the numbers, not a second try at the mark. So the true share is about 9 or
10 in 100: real, and not zero, but under the bar as written.

**Other versions.** Levels off: nothing new, 0 of 300. Plain: nothing new
either; 282 of 300 run away.

**WILL BE taken out** (extra question, no pass mark): 75 of 300 never repeat,
but 62 go to rest instead of 5. So the third part is not what makes the new. It
makes the swing more regular, and it keeps it from dying.

**My guess was wrong:** I expected the overload version to pass all four.
Same limits as above: about this model, not the physical world.

## The triangle with I at the center (29 Dec 2026)

Sean's shape: WAS, IS and WILL BE as corners, all running at once, joined by a
persistent center, I. Six pass marks first (`TRIANGLE_PREDICTIONS.md`, e69b0a6,
which also lists the readings taken where the shape left a choice), then
`triangle.py`. **Verdict: three of six held.**

| Pass mark (300 settings; first start / second start) | Result | |
|---|---|---|
| 1. At least 30 never repeat | 41 / 42 | held |
| 2. At least half shared between starts | 37 of 41 | held |
| 3. None runs away, under 30 rest | 0 away, but 67 / 67 rest | **missed** |
| 4. None without the delays | 0 | held |
| 5. Three stay three | corners differ in 2 of 41 / 2 of 42 | **missed** |
| 6. I adds at least 20 to the plain ring | ring alone: 138 / 143, so I takes away about 100 | **missed** |

A half-size step gave 42, 38 of them the same.

**What I does.** It pulls the three corners together until they move as one,
nearly always. The triangle then behaves like a single point listening to its
own past. The plain ring, with no center, keeps three different corners and is
the liveliest thing tried so far (138 of 300, all with corners that differ).

**Other versions.** Everything only shares: all 300 go flat, as predicted.
Levels off: nothing new, as predicted (all rest). No overload at I only: 280 run
away; I had predicted "less that is new" and missed that. Old push-back added:
297 run away. That one says little: the push was put in without the limit the
feed has.

**Limits.** All three corners were given the same drain and the same strength,
which makes merging easier; corners that differ were not tried. The half and
half split was my choice, and with it each side is half as strong as in the
plain ring, so part of mark 6 may be that and not the center itself. Loops with
delay and overload are known to do this. About this model, not the physical world.

**Checked afterwards: the center or only the weaker sides?** (`triangle_half_ring.py`,
added after seeing the results, so exploratory.) The ring with half-strength
sides and nothing in place of I: 65 / 60 never repeat, corners differing in 64
of 65 and 60 of 60. So of the drop from 138 / 143 to 41 / 42, most (about 73 to
83) comes from halving the sides, and I accounts for about 18 to 24 more. This
corrects "I takes away about 100" above. The merging is I's doing: without it
the corners stay different. Mark 6 is missed either way.
