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

## Is I a fourth emerging state? (29 Dec 2026)

Two tests of Sean's reading of the triangle. Marks first
(`FOURTH_PREDICTIONS.md`, 465061c), then `fourth.py`. **Verdict: both missed.**
Only settings that never repeat are judged. Counts are first start / second start.

**Test 1, does it arise with no center?** Needed: half of 138 / 143.

| Mark | Result | |
|---|---|---|
| 1. Average swings 1.5 times as strongly as when the lines are slid apart | 8 / 2 | **missed** |
| 2. Its own past predicts it better than any corner's does that corner | 120 / 35 | first start only |
| 3. Both together | 8 / 2 | **missed** |

The average is usually no stronger than luck (middle value 0.91), and from the
second start weaker (0.39): the corners partly cancel. From that start they
rather take turns, one following the next (match 0.71 when slid, against -0.33).
From the first start they do not (0.03). Half-strength sides: 5 of 65.

**Test 2, with I back and each corner given its own drain.** Only 15 / 15
settings never repeat, under the 20 set as the least to judge by, so mark 4 is
missed on that alone. The counts are thin.

| Mark | Result | |
|---|---|---|
| 1. Present WAS, IS, WILL BE leave a quarter of I unexplained | 5 / 4 of 15 | **under half** |
| 2. Knowing I cuts the error one side ahead by 10% | 14 / 15 of 15 | held |
| 3. One line, not identical, still moving | 3 / 3 of 15 | **under half** |
| 4. All together in half, and at least 20 settings | 3 / 3 of 15 | **missed** |

So I can mostly be worked out from the three as they are now. It is harder to
work out than a corner is (middle value 0.21 / 0.06 unexplained, against 0.09 /
0.05). Knowing it does help say what comes next (error down 46% / 51%), but the
corners' average from a moment ago helps as much (47% / 52%). In this model I
works as a memory of the three, not as a new state.

**One line? Mostly because the corners were alike** (`fourth_one_line.py`, added
after the results, so exploratory). Of all settings that keep moving, repeating
or not, all three pairs match at 0.8 or more in 191 of 233 with corners alike,
and in 35 of 199 (35 of 198 from the other start) once their drains differ. This
corrects "the merging is I's doing" above: it takes I **and** corners that are the
same.

**Choices that could have tipped it.** "Shared motion" was the plain average,
because that is what I listens to. The marks (1.5, a quarter, 0.8) are mine. The
drains differ by up to ten times; closer ones would merge more. "Best guess" is
two standard methods, and a cleverer one could explain more of I, not less.
About this model, not the physical world.

## The dot as a pivot (29 Dec 2026)

Sean's next reading: the dot is the pivot everything turns around, with a pull
like the one holding quarks in, or like a moving magnet that is strongest at its
head. Marks first (`PIVOT_PREDICTIONS.md`, 90204b0), then `pivot.py` on 300 fresh
settings. Counts are first start / second start. **Verdict: quark dot missed (one
of three marks held), moving head missed (none of three), quiet outside held.**

| Mark | Needed | Result | |
|---|---|---|---|
| 1a. Quark dot: turns around a still dot | 75 | 168 / 153 | held |
| 1b. Turns in 30 more than with no dot | +30 | 215 against 131 (+84) / 196 against 205 (-9) | **missed**, second start |
| 1c. Corners that differ: at least half of 1a | 84 / 77 | 61 / 57 | **missed** |
| 2a. Moving head: sweeps with a still dot | 75 | 72 / 46 | **missed** |
| 2b. Sweeps in 30 more than with no dot | +30 | 84 against 121 / 55 against 111 | **missed** |
| 2c. Corners that differ: at least half of 2a | 36 / 23 | 16 / 14 | **missed** |
| 3. Sum quiet in half, quark dot | 84 / 77 | 145 / 128 | held |
| 3. Sum quiet in half, moving head | 36 / 23 | 59 / 35 | held |

**What the quark dot does.** It makes turning dependable. The ring with no dot
also turns, but how often depends on where it starts (131 or 205); with the quark
dot it is about the same either way (215 or 196). The dot does not make the
turning; the ring can do that alone.

**The price.** Settings that never repeat fall from 130 / 137 to 12 / 12. The
turning it gives is regular, going round the same way again. The moving head keeps
more (88 / 83) but turns less.

**The head did not help.** An even pull of the same total size turns more (168 /
152 against 146 / 121) and sweeps more (140 / 131 against 84 / 55).

**Is 3 separate?** Hardly. With the quark dot the sum is quiet in 152 of 215 that
turn and 6 of 45 that move without turning. Quiet and turning mostly come
together, as said beforehand. It is quiet less often in the ring when that turns
(61 of 131 / 102 of 205), so the dot adds some quiet.

**Direction.** The turning nearly always runs against the arrows (210 of 215). The
sides are what runs one way in this model, so the dot does not choose it.

**Choices that could have tipped it.** The dot is pulled back by the corners and
listens at the slow rate r, which helps it look still. Loose range, pull and
sharpness are my numbers. "Strongest" was taken as largest size, up or down. The
head pulls the dot hardest too; a dot that listens evenly was not tried. The
drains can differ by up to ten times. `pivot.png` shows one setting picked
because the dot helps there. About this model only: a likeness to quarks, not
evidence about them.

## The dot as a hinge between two triangles (29 Dec 2026)

Sean's answer to "steady, or room for something new?": the dot is a hinge, a pin
that stays still while something swings on it. Two triangles, one on each side,
share one quark dot. Marks first (`HINGE_PREDICTIONS.md`, 9ce8930), then
`hinge.py` on 300 fresh settings. **Verdict: not a hinge; two of six marks held,
one of them hollow.** Counts are first start / second start.

| Mark | Result | |
|---|---|---|
| 1. Pin still, both sides moving: at least 150 | 132 / 136 | **missed**, narrowly |
| 2. At least 15 more never repeat than with two separate dots | 14 against 19 / 19 against 18 | **missed** |
| 3. A bump on one side reaches the other, in half of the still ones | 9 of 132 / 10 of 136 | **missed** |
| 4. Half of the still ones are not in step | 114 of 132 / 116 of 136 | held |
| 5. Still, carries and not in step at once: at least 75 | 8 / 8 | **missed** |
| 6. Unlike corners keep at least half of mark 5 | 5 of 8 / 5 of 8 | held, but hollow: there was hardly anything to keep |

**The catch.** A pin that is still tells each side almost nothing about the other.
When the dot is still, a bump of 1 on one side moves the other by about 2 to 3% of
its swing. This was the reason given beforehand for expecting 3 and 5 to fail.

**"The inverse side" makes no difference here.** Flipped sign or arrows the other
way round give the same hinge (shown in `test_hinge.py`), because the dot hears
only a sum. An inverse side that matters needs a dot that hears more than that.

**Seen, not predicted, so only a lead.** With unlike corners, both sides keep
moving in 177 / 178 settings when they share a dot, against 118 / 118 with a dot
each: sharing seems to keep a side going that would stop alone. With alike corners
it is the other way (219 against 244). Sides also fall in step more often when
linked (47 / 46 against 7 / 14). So something does cross, slowly; mark 3 looked
only at the first six sides' time.

**Choices that could have tipped it.** The dot averages six pulls, so each side
moves it half as much as a dot of its own would be moved. Bump size, the six-side window and the
10% line are mine. The two sides share every number except their drains. The quark
pull was kept, and it is known to cost newness; a hinge with another pull was not
tried. About this model only.

## The snap (29 Dec 2026)

Sean's words: tighter and tighter, it snaps, reassembles, "collapses back into
something smaller", with a half-life that "never runs out". Added to the hinge: the
dot winds up as the two sides turn, lets go at 2 turns with a push outward on both
sides, and each push is half the one before. A second version, my addition, goes
back to full size once the push is under 1%. Marks first (`SNAP_PREDICTIONS.md`,
8ffcb17), then `snap.py` on 300 fresh settings. **Verdict: both versions missed,
one of five marks each.** Counts are first start / second start.

| Mark | Half-life | Starts over | Plain hinge | |
|---|---|---|---|---|
| 1. Pin still between snaps: at least 150 | 147 / 140 | 152 / 140 | 140 / 142 | **missed**, narrowly |
| 2. A bump crosses, in half of the still ones | 47 / 55 | 51 / 56 | 14 / 29 | **missed**, but up from the hinge |
| 3. At least 15 more never repeat than the hinge | 24 / 24 | 25 / 24 | 24 / 25 | **missed**: no change |
| 4. At least 15 more than with random snaps | 24 / 22 with random | 24 / 23 with random | | **missed**: no change |
| 5. Of those that ever snap, half still do after 2100 | 199 of 239 / 195 of 244 | 199 of 239 / 199 of 244 | | held, nearly free |

**What the snap does.** It carries: a bump on one side reaches the other two to three
times as often as in the plain hinge, with the pin about as still as before. It does
not make anything new. That was expected for half-life, not for starting over.

**Limits.** The middle setting snapped only 7 times, and starting over needs an
eighth snap, so in about half the settings the second version never got to start
over: it was hardly a different test. The gain in carrying was not a scored comparison
and was not checked with random snaps.

**It does not balance.** Raised by Sean's own rule during the run (A + B - C has to be
0): each snap takes the same 2 turns to wind but gives half as much as the last, and
nothing in the model says where the rest goes. A next version should keep a ledger:
wound up, minus let go, minus left over, equals 0 at every step. Not the physical
world; model only.

## The swap (29 Dec 2026)

Sean: at the mirror "another particle pops across, not a reflection ... they swap",
get lighter, and keep crossing; "how many times that one can cross back and forth
would be its life". A new, smaller model with no triangles: two bits of light, a
mirror, a steady tug that turns them back, and a toll at each crossing. Marks first
(`SWAP_PREDICTIONS.md`, f9c65f0), then `swap.py`, 300 settings. **Verdict: three of
four marks held.**

| Mark | Result | |
|---|---|---|
| 1. Start − both bits − tolls = 0 at every crossing | off by at most 9 parts in 10^15 (rounding) | held (built in) |
| 2. Trading lives 10% longer than bouncing, in at least 150 | toll lost: 167. Toll passed to the other: 282 | held for both |
| 3. Passed, trading: at least 150 still cross after 5,000 | 285 | held |
| 4. Passed, trading: at least 30 never settle into a pattern | 9 (276 settle; the usual pattern is strict turns) | **missed** |

Middle life in crossings (stopped at 20,000): toll lost, 87 trading and 75 bouncing;
toll passed, **20,000 or more trading and 157 bouncing**. So passing the toll on is not
enough by itself, and neither is trading: it takes both.

**Why, as I read it.** When they only bounce, the bit on the quicker side crosses more
often, pays more often, and wears out. Trading sides shares that out. With alike sides,
a trade and a reflection are exactly the same thing (`test_swap.py`); the difference
needs two sides that differ.

**At exact tolls** (first 60 settings, middle life): at 1/2, 7 to 14 crossings
however it is done; at 1/137, 954 trading against 610 bouncing with the toll lost, and
20,000 or more against 1,160 with it passed on.

**Limits.** I guessed 2 would fail for "lost"; it held, by 17. The tug, the 1% smallest
size and the ranges are mine. "Keeps going" means as far as 20,000 crossings. Nothing
here is unpredictable, as said beforehand: what lasts also settles down. Model only.

## The bridge with a gate (29 Dec 2026)

Sean's picture: the three share the center by bridges; energy only goes forward, only
information comes back, and the bridge is a gate that opens as wide as it wants. Built
as a closed ring that loses nothing: the news of how much the next corner holds sets
how far the gate opens. Marks first (`BRIDGE_PREDICTIONS.md`, fbbde81), then
`bridge.py`, 300 settings, first start / second start. **Verdict: three of five marks
held.**

| Mark | Instant news (the bridge) | Slow news | |
|---|---|---|---|
| 1. Total stays 0, to one in a billion | off by 7 in 10^12 | 5 in 10^12 | held (built in) |
| 2. At least 150 keep moving | 168 / 155 | 269 / 237 | held, narrowly |
| 3. Three stay three, in half of those | 168 / 155, all of them | 269 / 237, all of them | held |
| 4. At least 30 never repeat | 0 / 0 | 0 / 0 | **missed** |
| 5. At least 15 more than with slow news | 0 against 0 | | **missed** |

**What it does.** The three never merge, in any setting that keeps moving. That is
where the blending center failed. Instant news steadies things: more settings settle down than
with slow news. With no delay anywhere, 30 keep moving (first start).

**A correction to how I had put it.** I had been saying the new comes from the past
arriving late. Here the energy is late, and with slow news the news is too, and still
nothing new appears. Late is not enough. The earlier tests said the same: it also took
"too much feeds less", and this gate has no such turn-around in what a corner sends:
the more it holds, the more it sends.

**Limits.** The gate rule is my reading of "wants". All of it is a closed loop with no
drain and no feed. It bears on no real bridge: in known physics nothing crosses an
ordinary Einstein-Rosen bridge, and information costs energy to send.

## All the pieces together (29 Dec 2026)

Sean asked to "try and fix it however you can think of to fix it". The three corners
share one store in the center: all they lose goes in, all they get comes out. Late news
of the last corner, a hump (too much means less) and a gate set how much each one gets.
Designs were tried on 100 practice settings first; then the marks
(`TOGETHER_PREDICTIONS.md`, 5890dfd), then `together.py` once on 300 fresh settings.
Counts are first start / second start. **Verdict: all four main marks held, and three
of the four pieces earned their place.**

| Mark | Result | |
|---|---|---|
| 1. Totals to 0, nothing below zero | off by at most 2 in 10^13 | held (built in) |
| 2. At least 150 still move at the end | 215 / 216 | held |
| 3. At least 60 never repeat | 108 / 111 | held |
| 4. Of those, 90% keep the corners over 10% apart | all of them; middle distance 85% | held |
| 5a. Without passing the loss on | 0 never repeat, 0 still move | earned |
| 5b. Without the hump | 0 never repeat | earned |
| 5c. Without the late news | 0 never repeat | earned |
| 5d. Without the gate | 113 / 105 never repeat | **missed**: it does nothing for this |

**What it adds.** The triangle made something new, but its drain went nowhere and its
feed came from nowhere. Here the books close and it is still new: in this model,
lasting and new do not need an outside supply. And a shared center need not blend the
three: sharing a store kept them apart, where sharing an average had merged them.

**Limits.** This was tuned on practice settings, so it confirms a design; it was not a
blind guess. About a third never repeat, not all. Half the step size gives the same
verdict for 286 of 300 settings (104 against 108). The literal trade of places is not
in it, only passing the loss on. Energy crosses the center at once, which known physics
does not allow; news takes time. "New" means it never repeats and small differences
grow: the rules are fixed, so it is not new in the sense of coming from outside them.
Model only: it says nothing yet about quarks or the universe.

## One number that foretells it (29 Dec 2026)

What sets apart the settings of `together.py` that never repeat? One number, worked out
from the balance point before anything is run: how hard the loop turns back, times how
late the news is (`turn_back.py`). Marks first (`FORETELL_PREDICTIONS.md`, 47a995b),
then `foretell.py`. **Verdict: four of five marks held.**

| Mark | Result | |
|---|---|---|
| 1. Right in at least 80% of 300 fresh settings | 245, 82% (always saying "repeats or settles" gets 63%) | held |
| 2. Sorts at least 0.85 | 0.88 | held |
| 3. Beats the best single knob by 0.05 | 0.88 against 0.80 | held |
| 4. Under 1, at most 5% never repeat | 2 of 113 | held |
| 5. Outside the range it was found in, sorts at least 0.75 | 0.72 | **missed** |

**Why did 5 fail?** The number really foretells something else: whether a setting can
sit still. That it sorts at 0.99 on the fresh settings and 0.998 outside (not a scored
mark; a loop that turns hard and late cannot hold still is long known). Outside, 293 of
300 keep moving, so that no longer tells them apart. Moving is needed for never
repeating, but some movers fall into a rhythm, and this number cannot see which. As a
yes-or-no call it was right only 146 times of 300 there: it said "new" for 268, and 115 were.

**Why did the gate fail?** Asked after the fact, with the number alone (120 fresh
settings, no runs). Holding a corner back when it is full also softens the turning back.
Shut early (at 1), 0 of 120 pass the cutoff. Shut at 4, 62 do; with no gate, 66. So a
tight gate stops what makes the new, and a loose one hardly acts. That agrees with
practice, where a gate at 1 gave none that never repeat. A gate that shuts when the
corner is full steadies; it cannot stir.

**A slip, fixed.** The per-corner list in `turn_back.py` was paired with the wrong
neighbor, and `test_foretell.py` caught it. The number uses all three together, so it did not
change (largest difference 4 in 10^16), but the scored run had gone ahead with that
test failing. Model only.

## One hinge, a code each way (29 Dec 2026)

Sean's guess at why some movers fall into a rhythm: adding from 0 and subtracting from
0 go by different rules, so the gate needs a code for each way, sharing the hinge; the
rules for the lock, "Riemann vs. Collatz". Built as one door per corner, used both ways
and hinged at its balance point: the same code both ways (Riemann, mirrored) or a
different one each way (Collatz, two rules). The names are borrowed; neither problem is
tested. Marks first (`CODES_PREDICTIONS.md`, a8c4e46), then `codes.py`, 300 fresh
settings, first start / second start. **Verdict: three of five marks held.**

| Door | Still move | Never repeat | Share of the movers |
|---|---|---|---|
| none | 247 / 250 | 116 / 115 | 47% / 46% |
| Riemann A (+0.3 both ways) | 246 / 249 | 125 / 122 | 51% / 49% |
| Riemann B (-0.3 both ways) | 246 / 250 | 111 / 113 | 45% / 45% |
| Collatz, stirring (-0.3 in, +0.3 out) | 275 / 276 | 117 / 121 | 43% / 44% |
| Collatz, calming (+0.3 in, -0.3 out) | 181 / 181 | 78 / 82 | 43% / 45% |

1. Totals to 0: held (built in).
2. Riemann locks change the movers by 6 or fewer: held, by 1.
3. Collatz locks change them by 15 or more: held, +28 and -66.
4. Stirring Collatz gives 15 more that never repeat than either Riemann lock:
   **missed** (117 against 125 and 111).
5. Sean's guess, 10 points more of the movers never repeat: **missed** (43% against 51%
   and 45%).

**What is right in it.** Two codes at one hinge decide whether a corner can sit still.
The same code both ways cannot: at the hinge it cancels exactly (`test_codes.py`).
Changing only the difference between the codes moves it either way.

**What is not.** It does not decide rhythm against never repeating. That share stayed
between 43% and 51% whatever the lock. The extra movers it makes mostly fall into a
rhythm. So what separates those two is still open.

**On Collatz itself** (checked for starting numbers under 2,000, `test_codes.py`): on the
positive side everything ends in one loop, at 1; on the negative side there are three,
at -1, -5 and -17. Long known, and it does show one rule behaving differently on the
two sides of 0. Model only.

## Time as the fourth part of the lock (29 Dec 2026)

Why do some movers fall into a rhythm while others never repeat? My guess was timing: a
trip that fits evenly into the beat. Sean: that makes it "kind of a 4D lock", with time
in it. Marks first (`BEATS_PREDICTIONS.md`, ad09dcb), then `beats.py`, 300 fresh
settings run four ways. **Verdict: my guess missed; the other four marks held.**

| Mark | Result | |
|---|---|---|
| 1. My guess: misfit of trip and beat sorts the movers, 0.65 | 0.40 (0.5 is a coin) | **missed** |
| 2. The count of beats it can play at once sorts them, 0.72 | 0.84 | held |
| 3. 0 or 1 beat: at most 25% never repeat; 8 or more: at least 65% | 3 of 56; 21 of 24 | held |
| 4. Delay doubled against halved, same settings: 20 more | 102 against 71 | held |
| 5. Corners alike against as they are: 15 more | 135 against 94 | held |

**What it says.** Never repeating or a rhythm goes with how many wobbles can grow at
once, counted at the balance point before anything runs: 3 of 56, 22 of 68, 19 of 35, 28
of 35, 21 of 24 as the count goes up. Time is a cause: changing only the delay changes
the answer, mostly toward the new when longer (49 became new, 18 stopped). Making the
three drains alike also makes more of it (53 became new, 12 stopped).

**Limits.** With the delay doubled the count sorts less well (0.76). 16 settings had no
balance point found and are left out of the counting. That long delays let many wobbles
grow and can lead to chaos is long known. Model only.

## A key you can't fake (29 Dec 2026)

Sean: the lock should mold around one key and "check to see, like, what the key is made
of", and "it would need a sync". Built from two copies of the model: the lock hears one
corner of the key, predicts it, and opens only if the two fall into step (within 0.1%).
Marks first (`KEY_PREDICTIONS.md`, d425fbf), then `key.py`, on the 94 never-repeating
settings of the last test. **Verdict: all five marks held.**

| Who is at the door | Opens | |
|---|---|---|
| 1. The true key | 94 of 94 | held |
| 2. Someone else's key | 0 | held |
| 3. A careful fake, every drain wrong by 1% / by 0.1% | 0 / 0 | held |
| 4. A perfect recording, while the lock nudges | 0 | held |
| (the same recording with no nudge, known beforehand) | 94 | |
| 5. A lock 20% wrong in one number molds to the key | 94 | held |

**What it says.** Being made of the same numbers is what counts, not looking alike: the
lock and key start in different places and still fall into step. A recording looks
perfect but cannot answer back.

**It does not need never repeating** (not scored): on 140 keys that fall into a rhythm
the counts are the same but for two 0.1% fakes that got in.

**Limits.** No noise at all here; any real signal has some, and 0.1% would then be too
strict. Every number but one was already known to the molding lock. **It is not safe:** a
forger who can listen can mold a copy the same way, and locks of this kind have often
been broken. Never use it to protect anything. Copies falling into step through one
shared signal is known since 1990. Model only.

## Breaking the key (29 Dec 2026)

`key.py` made a lock no fake opened. Then I played the forger: knowing the kind of model
and the usual ranges but none of a key's six numbers, and only listening to its one
corner. Marks first (`FORGER_PREDICTIONS.md`, b35d602), then `forger.py`. **Verdict: the
key can be faked. Three of five marks held.**

| Mark | Result | |
|---|---|---|
| 1. The forger opens at least 20 of 40 | 29 | held: **the lock is broken** |
| 2. At least 95% of the copies it trusts open | 29 of 29 | held |
| 3. With 1% noise, 95% of fakes 1% off stay out | none of 94 got in | held |
| 4. With 5% noise, the same | 48 of 94 got in | **missed** |
| 5. Hearing with 1% noise, the forger still opens 12 of 24 | 11 | **missed**, by one |

**What it says.** A key that sings where others can hear gives itself away: everything it
is made of is in the tune. Testing what a key is made of stops careless fakes and
recordings, not a patient listener. Noise cuts both ways: it slows the forger some, and
it blurs the lock (at 5%, fakes 1% off pass half the time; fakes 5% off, 1 of 94).

**Limits.** The 11 keys not forged are not shown to be safe: this forger is simple and
stops after three tries. It was told the kind of model and the ranges. Model only.

## A key that never sings (29 Dec 2026)

The answer to the forger: the key keeps quiet. Each time the lock asks a new question (a
random starting point), both run from it in private, and the key says only where its
first corner ended up. Marks first (`QUIET_PREDICTIONS.md`, 45ef8a7), then `quiet.py`, on
the first 24 keys of `forger.py`. **Verdict: three of five marks held.**

| Mark | Result | |
|---|---|---|
| 1. The true key opens, both lengths | 24 of 24, 24 of 24 | held (built in) |
| 2. Short private run (50): the forger opens 12 of 24 with 32 answers | 12 (11 with 16, 4 with 8) | held: **broken** |
| 3. Long run (200): at most 1 | 0 of 16 with 32 answers, 0 of 16 with 10,000 guesses to pick from, 0 of 8 with 128 answers | held: **stood** |
| 4. A true key worn by 0.01% opens the long lock 90% of the time | 5 of 24 (17 worn by 0.001%) | **missed** |
| 5. Started within 3% of every number, the forger opens 12 of 24 | 6 (14 within 0.3%, 11 within 1%, 2 within 10%) | **missed** |

**What it says.** How long the key runs in private decides it, not how many answers are
overheard. What stops the forger (small mistakes grow) also stops a slightly worn true
key: the safer, the more brittle.

**How safe is that?** Not very. Starting within 10% of every number won 2 of 24. A random
guess lands that close about 4 times in 10 million, so roughly 30 million starts per
key. That rests on two wins and this one simple forger, so it is very rough, and a better
forger would need fewer. Real locks are built to need far more than anyone could ever try.
Not for protecting anything. Model only.

## A lock that ages with its key (29 Dec 2026)

The long quiet lock shut out its own key once it was worn. So: a lock that reshapes
itself to fit the key each time it opens, and three tricks to fool it. Marks first
(`AGING_PREDICTIONS.md`, ebf5ce3), then `aging.py`, 24 keys, 100 visits. **Verdict: all
five marks held, and two of them are holes in the lock.**

| Mark | Result | |
|---|---|---|
| 1. A rigid lock opens at the end for at most 10 | 0 of 24 | held |
| 2. The molding lock opens for at least 16 | 18 of 24 | held |
| 3. A stolen copy goes stale: at most a quarter of those 18 | 1 | held |
| 4. A thief with a copy who overhears every third visit keeps up | 18 of 18 | held: **a hole** |
| 5. Someone with a copy drags the lock away from its owner within 20 visits | 24 of 24, all within 7 | held: **a hole** |

Dragging reached the other key itself for 2 of 24 in 120 visits. Of the 6 locks lost, 5
were lost within the first few visits: the key went on wearing while the lock stayed
shut, so once out of step it never got back. Sean pointed at this before hearing the
result: "The key only gets marked by USAGE." Model only; not for protecting anything.

## Half a notch each (29 Dec 2026)

Sean: "The key only gets marked by USAGE. They notch each other with half a number...each
half is irrational". Nothing changes unless the lock opens; then each side makes up half
and both turn by the two halves together, round a circle 10% either way of where the key
began. Marks first (`NOTCH_PREDICTIONS.md`, 34b1b8a), then `notch.py`, the same 24 keys, no
practice run. **Verdict: three of four marks held.**

| Mark | Result | |
|---|---|---|
| 1. The owner opens after 100 uses | 24 of 24 (the aging lock: 18) | held (built in) |
| 2. A copy stolen just before one use is shut out after it | 24 of 24 | held |
| 3. A thief with a perfect copy who misses one use, then overhears one visit, gets back in at most 6 | 11 of 24 | **missed** |
| 4. Notching does not dull the key | 0 of 2,400 | held |

**What it fixes.** The key can no longer fall out of step by itself, a copy dies after one
use, and nobody can steer the lock, since the other side's half is random.

**Why did 3 fail?** The likeliest reason, not tested: the circle is small. The thief knows
the key is still within 10%, and 24 guesses inside that are enough to land near it nearly
half the time. A wider circle or a longer private run should make it harder.

**Still open by design.** A thief who hears every half stays in step, since the halves are
spoken aloud. A thief who uses a fresh copy first takes the lock, though the owner finds
out at once. The halves are random, not irrational: a computer cannot hold an irrational
number. Model only; not for protecting anything.

**A correction to "Half a notch each" (29 Dec 2026).** I wrote that nobody can steer the
lock because the other side's half is random. That holds only if neither half is heard
before both are set. Whoever speaks second can hear the first half and pick their own to
land wherever they like: `notch(t, a, goal - t - a)` is `goal`. `notch.py` drew both halves
at random and never tried this. Sean's question found it: "Isn't that one of the keys
behind the whole having two people turn the key at the same time?" The usual fix: both
seal their half first, then both open. Not built or tested here.

**The lock thread stops here (29 Dec 2026).** While we were planning more ways to break the
toy lock, the platform's cryptanalysis safeguard flagged the conversation and switched it
to another model. The tests above stay as they are, with their limits. Nothing more will
be built to break locks, toy or real. What carries back to the theory: copies made of the
same numbers fall into step; time is part of the lock; half each and marked only by use
keeps the owner in step while copies go stale.

## The door, the hallway and the cheater (29 Dec 2026)

From Sean's talk with another session ("Yes, send all three"): two rooms and a door that
opens on pressure, a shared hallway that is "ours", and unlocked doors kept by agreement.
Marks first (`ROOMS_PREDICTIONS.md`, 1b30aaf), then `rooms.py`, 300 settings, one run, no
practice. Total kept to 5e-13 every way. **Verdict: 1 of 5 marks held.**

| Mark | Result | |
|---|---|---|
| 1. Pressure door good in 15+ more settings than shut, open and random | 93 vs shut 0, open 109, random 83 | **missed** |
| 2. Hallway good in 15+ more than pressure door | 33 vs 93 | **missed** |
| 3. Hallway carries a bump to B in 15+ more | 16 vs 83 | **missed** |
| 4. Answering a cheater in kind good in 15+ more than not answering | 23 vs 53 | **missed** |
| 5. Answering in kind at least halves the cheater's lead | 0.178 → −0.029 of the total | held (largely by construction) |

"Good" means the rooms end even (within 10% of the total) **and** both still move.

**Why did they fail? Evening out and moving pull against each other.**

| Door | Even | Moving |
|---|---|---|
| Shut | 0 | 16 |
| Random (open 9% of the time) | 84 | 200 |
| Pressure (open 9% of the time) | **165** | 126 |
| Always open | 167 | 194 |

- At the same open time, the pressure door evens the rooms twice as often as a random door:
  it opens when it matters. But it also stills the rooms, and the always-open door does
  both better. This part held as my own guess said (1 fails against always open).
- The hallway did worst: it soaked up part of the store, so the rooms had less to run on
  (47 still moving), and a bump had a longer, slower way to go. That the hallway did not
  help is partly how it was built: a store, not a place where the two rooms meet.
- Answering in kind wiped out the cheater's gain (5 held) but the rooms then swung back and
  forth, taking and giving back, and ended even less often (23 vs 53). Cheating, answered or
  not, kept far more rooms moving (255 and 284 of 300 vs 126): being taken from stirs.

Model only. The hallway here is my own simple reading of "ours"; a different one (where
the hallway also takes part in the motion, not only holds) might do better.

## A hallway that moves (29 Dec 2026)

The still hallway did worst, perhaps because it only held. So the hallway got its own
moving part, the same loop as a room. Marks first (`MOVING_HALL_PREDICTIONS.md`, fdde133),
`moving_hall.py`, one run. **Verdict: 0 of 4 marks held. It did worse than the still one.**

| | Plain door | Still hallway | Moving hallway |
|---|---|---|---|
| Good | 93 | 33 | **13** |
| Rooms both moving | 126 | 47 | **29** |
| Bump from A felt in B | 83 | 16 | **6** |

Looked at after the scored run, not marked: the moving hallway ends holding about 31% of
the total (median), room A 42%, room B 25%. B, at the far end of two doors, starves, and in
271 of 300 a room has stopped.

**Why did it fail?** A middle that is alive keeps for itself. A hallway with its own motion
draws from both rooms like a third room; it does not pass things on. In this model "ours"
helped least when it had a life of its own, and a plain door between two rooms did best.
What might help instead (not tested): a hallway that holds nothing and only passes
through, which is just the door again; or a hallway that gives back what it takes, the
"lost half passed on" that `together.py` needed. Model only.

## A hallway that gives back (30 Dec 2026)

The moving hallway kept for itself. So this one keeps nothing for long: rooms with more
let into it through pressure doors, and it hands what it holds back to whichever room has
less. Marks first (`GIVING_HALL_PREDICTIONS.md`, dcb7855), `giving_hall.py`, one run.
**Verdict: 2 of 4 marks held.**

| | Plain door | Still hallway | Moving hallway | **Giving hallway** |
|---|---|---|---|---|
| Rooms end even | 165 | 85 | 93 | **297** |
| Both rooms still moving | 126 | 47 | 29 | **116** |
| Good (both) | 93 | 33 | 13 | **116** (held) |
| Bump from A felt in B | 83 | 16 | 6 | **64** |

Marks 1 (good) and 4 (beats the still hallway) held; 2 (moving) and 3 (bump) missed. It
holds a little: about 12% of the total, median, at the end.

**What it shows.** The best "ours" so far is one that takes only from a room with more and
gives only to a room with less. It evened the rooms in 297 of 300, nearly all, and good
rose from 93 to 116. My own guess (near the plain door) was wrong on the good count.

**Why 2 and 3 failed.** The same pull as before: the more evenly it shares, the more it
stills. It kept slightly fewer rooms moving than the plain door, and a bump had a slower
path. The good count rose only because nearly every moving room was also even.
Model only.

## A little unfairness (31 Dec 2026)

Three tests said the more evenly rooms share, the more they still, and rooms that were
taken from kept moving. So: the giving hallway plus a steady tilt, room B always taking a
share of A's store. Marks first (`TILT_PREDICTIONS.md`, 893be24), `tilt.py`, one run.
**Verdict: 0 of 4.**

| Tilt | 0 (fair) | 0.001 | 0.003 | 0.01 | 0.03 | 0.1 |
|---|---|---|---|---|---|---|
| Even | 297 | 294 | 294 | 294 | 283 | 231 |
| Moving | 116 | 123 | 119 | 120 | 123 | 129 |
| Good | 116 | 119 | 116 | 116 | 115 | 99 |

A steady tilt barely stirs (at most 129 moving, needed 141), and even a large one does not
break the evening (231, needed under 150): the giving hallway soaks it up and hands it back.

**Why did it fail?** The cheater in `rooms.py` took in bursts, on and off at random. This
tilt is steady. A steady push is just a new balance point; a burst is a kick. So what
stirred the rooms was most likely the rhythm of the taking, not its amount. That guess is
untested: the next test would be the same total taken in bursts. Model only.

## Bursts or steady (31 Dec 2026)

`tilt.py` left a guess: the cheater stirred the rooms by taking in bursts, not by how much.
So: the same average unfairness, taken in bursts. Marks first (`BURST_PREDICTIONS.md`,
cf6be05), `burst.py`, one run. **Verdict: 3 of 3.**

| Same average taken | Steady: moving / good | **In bursts: moving / good / even** |
|---|---|---|
| Like tilt 0.01 (on 5% of the time) | 120 / 116 | **228 / 224 / 295** |
| Like tilt 0.03 (on 15% of the time) | 123 / 115 | **240 / 225 / 283** |

With the giving hallway sharing and the unfairness coming in bursts, the rooms stay even
**and** keep moving: good nearly doubles, from 116 to 224 of 300. The first time in these
room tests that both held together.

**Limits.** The bursts start at random, so part of the motion is simply being pushed from
outside: a kicked thing moves. That alone is not surprising. What the test does show is
that the same amount, given steadily, does almost nothing, and given in bursts, a lot. In
this model, how the unfairness comes matters far more than how much. Model only.

## Bursts on a beat (31 Dec 2026)

Sean: "Go ahead, test the bursts on a beat". The same bursts as `burst.py`, on a regular
beat instead of at random. Marks first (`BEAT_PREDICTIONS.md`, 2851594), `beat.py`.

**A bug, found in the first scored run.** It came back exactly equal to the fair run (good
116, even 297 at both shares). The taking line sat inside the random branch, so on a beat
nothing was ever taken. The test only checked the total, which a run that takes nothing
also keeps. Fixed (the line now runs for both), with a test that fails without the fix.
`burst.py` rerun after the fix gives the same numbers as before (224 and 225), so that
result stands. The buggy beat run is recorded here; the numbers below are from the rerun.

**Verdict (rerun): 2 of 3, as I guessed.**

| On | Random bursts: moving / good | **On a beat: moving / good / even** |
|---|---|---|
| 5% of the time | 228 / 224 | **232 / 228 / 295** |
| 15% of the time | 240 / 225 | **236 / 220 / 281** |

A beat stirs as well as random bursts (1 held), keeps them even (3 held), but does no
better (2 missed). So in this model it is being kicked at all, in bursts, that matters;
whether the kicks keep time does not. Limit: a regular kick can make the rooms move in step
with it, so this "moving" may be the beat's motion rather than the rooms' own. Model only.

## Rooms that time their own kicks (31 Dec 2026)

Sean: "Go ahead, let the rooms time their own kicks". Every kick so far came from outside.
Here, on the giving hallway, when the rooms drift apart by more than a share d of the
total, the poorer room grabs from the richer for 5 time units, then waits for the gap to
open again. No randomness. Marks first (`KICK_PREDICTIONS.md`, 77c8567), `kick.py`, one
run. **Verdict: 2 of 3.** My own guess said mark 2 would fail; it held.

| | Fair | **Self-timed, d = 1%** | **Self-timed, d = 3%** | Random bursts |
|---|---|---|---|---|
| Settings where kicks happen | 0 | **95** | **65** | all |
| Even | 297 | 282 | 285 | 295 |
| Moving | 116 | **153** | **138** | 228 |
| Good | 116 | **135** (held) | **123** | 224 |

Looked at after the scored run, not marked: of the 95 settings that kick at d = 1%, good
went from 46 (fair) to 65; in the other 205 it stayed 70 and 70. So the gain comes only
from rooms that kick, and there it is large.

**What it shows.** Kicks the rooms time themselves, from their own build-up, keep more of
them both even and moving, with nothing from outside. They do about a third as much as
random kicks from outside (mark 3 missed): only some settings ever build up enough to
kick, and a grab that closes the gap is partly a strong door, which stills. Model only.

## What makes a setting kick (31 Dec 2026)

Asked from Sean's other chat, with his Allow: what makes a setting build up enough to kick
on its own, do one or two numbers decide it, and does it connect to the step size of the
bangs. Practice on the old 300 settings, then marks (`WHO_KICKS_PREDICTIONS.md`, 10c476f),
then `who_kicks.py` once on 300 fresh settings. **Verdict: 2 of 4, the two I expected.**

| Mark | Fresh settings | |
|---|---|---|
| 1. "Kicks when k < 0.35" right for 80%+ | 85% (105 kick) | held |
| 2. Best pair (k/E) sorts better than k alone by 0.03+ | 0.929 vs 0.903 | missed, just |
| 3. Time between kicks steady in half or more | 96% | held |
| 4. That time is the rooms' own, not the length I gave a kick | 5.04 with length 5, 3.02 with length 3 | **missed** |

**One number decides it: k, how strongly the hallway lets in and gives back.** A weak
hallway lets the rooms drift apart far enough to kick; a strong one evens them before
they can. Build-up needs a slow way back to balance.

**But these are not bangs.** In settings that kick, a kick is on 99.6% of the time
(median): each starts the moment the last ends, so the time between them is just the
length I set (mark 4). Read plainly, a weak hallway leaves the rooms always out of balance,
and they are always grabbing. Nothing here has a step size of its own, so this test says
nothing yet about the step size of the bangs. A bang would need a kick that empties the
build-up and then a quiet spell while it builds again: a kick that overshoots, not one
that only closes the gap. Not tested. Model only.

## A kick that overshoots (1 Jan 2027)

`who_kicks.py` found kicks with no step of their own. A bang, in Sean's picture, empties the
build-up and then goes quiet. So the kick now runs until the grabbing room is ahead (past
even), then stops, and waits for the gap to open again. Marks first
(`OVERSHOOT_PREDICTIONS.md`, 25459a2), `overshoot.py`, one run. **By the letter, 3 of 5
held (1, 2, 3); read properly, the test found almost no repeating bangs.**

| Mark | Result | |
|---|---|---|
| 1. Kicks in 50+ settings | 165 | held, but see below |
| 2. Quiet spells (kick on under 50% of the time) | 3.6% median | held, but see below |
| 3. Spacing its own (changes under 20% when kicks take half as fast) | 56.1 → 67.3 (+19.9%) | held, barely, on 4 settings |
| 4. Steady spacing in half the kickers | 0 | missed |
| 5. Good at least 131 | 116, the same as fair | missed |

**My mistake in the marks.** They counted kicks over the whole run, settling time included.
Looked at after the scored run: in 159 of the 165 "kicking" settings there was one kick, at
the start, from the uneven split I begin with (A holds 80%), and never another. Only 6
settings kick again, and only 4 have enough kicks to measure a spacing. Marks 2 and 3 rest
on those few. Marks should have counted only the read window (time 300 on).

**What it does show.** A kick that overshoots settles the rooms so well, with the giving
hallway, that they almost never drift far enough to kick again: even 300 of 300, moving
and good unchanged at 116. One bang, then calm. Where kicks do repeat (a handful of
settings), the spacing is long (34 to 109 time units) and mostly set by the rooms, not by
how fast a kick takes. Too few to say more. Model only.
