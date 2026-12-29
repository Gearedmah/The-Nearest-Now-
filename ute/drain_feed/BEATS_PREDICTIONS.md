# Time as the fourth part of the lock: predictions, before the scored run (29 Dec 2026)

Of the settings that keep moving, why do some fall into a rhythm while others never
repeat? My guess was timing: if the trip round the triangle fits evenly into the beat, a
rhythm; if something is left over, never. Sean: then it is "kind of a 4D lock, because
you'd have to have time also involved". Model: `together.py` without the gate.

## Practice (600 old settings, 475 of them moving, 211 never repeat)

- **My guess looked wrong.** How far the trip is from fitting the beat sorted them 0.42
  (0.5 is a coin).
- **How many beats it can play at once** sorted them 0.78. At the balance point, count
  the separate wobbles that would grow by themselves (`beats.py`): no run needed. With
  one, 18% never repeated; with six, 65%.
- **Corners more alike in their drains, more new.** I did not expect that.

## The scored run: 300 fresh settings (seed 5150), each run four ways

As it is; delay halved; delay doubled; and corners made alike (each drain set to the
middle of the three). Among those that keep moving:

1. **My timing guess:** the misfit (3 delays over the main beat, distance from a whole
   number) sorts them at least 0.65.
2. **Beats:** the count of beats sorts them at least 0.72.
3. With 0 or 1 beat, at most 25% never repeat; with 8 or more, at least 65%.
4. **Time as a cause:** of the settings that move at both delays, at least 20 more never
   repeat with the delay doubled than halved.
5. **Alike as a cause:** of the settings that move both ways, at least 15 more never
   repeat with the corners alike than as they are.

I expect 1 to fail, 2 and 3 to hold, 4 to hold, 5 a little better than a coin toss.
That longer delays let more wobbles grow, and that this leads to chaos in systems like
this one, is long known. No setting, range or mark changed after seeing results.
