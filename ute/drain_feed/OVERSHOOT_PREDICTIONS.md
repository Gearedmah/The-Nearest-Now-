# A kick that overshoots: predictions, written before any run (1 Jan 2027)

`who_kicks.py`: settings with a weak hallway kick nearly all the time, and the spacing was
just the kick length I set, so no step of its own. A bang, in Sean's picture, empties the
build-up and then goes quiet while it builds again. So, on the giving hallway: a kick
starts when the rooms' totals differ by more than d = 1% of the total; the poorer room
grabs from the richer (0.2 of its store per time unit) until it is **ahead** by half that
(past even), then stops. No set length. The next kick starts only when the gap passes d
again, either way. Sean's standing "Proceed as you deem fit". Old 300 settings (seed
4242), where the fair giving hallway had good 116. One run, no practice.

## Pass marks

1. **Kicks happen:** in at least 50 settings, kicks are on for at least 1% of the time.
2. **Quiet spells:** among those, the median share of time a kick is on is under 50%.
3. **A step of its own:** the median time between kick starts changes by less than 20%
   when kicks take half as fast (0.1 instead of 0.2).
4. **Steady:** in at least half of the kicking settings, that time varies by less than 20%.
5. **It helps:** good at least 131 (fair + 15).

My guess: 1 holds; 2, 3, 4 a coin toss each; 5 fails (a grab that evens is a door, and
doors still). Nothing changed after results. Model only.
