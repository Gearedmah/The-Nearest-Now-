# Can one number foretell which ones never repeat? Written before the scored run (29 Dec 2026)

About a third of the settings of `together.py` never repeat. I looked for what sets them
apart in its 300 settings, which count as practice from here on. About the model only.

## The number

Found without running anything, from the balance point, where every corner gets exactly
what it loses:

    turn  = if the last corner held 1% more there, about how many % this one ends up
            changing (size only, gate included; middle of the three corners)
    late  = the delay times the drain: how many "lifetimes" old the news is
    number = turn · late / (1 + late)

**The call:** number over 1.5, it never repeats. 1.5 or under, it settles or repeats.

I tried about 35 candidates on the practice settings, and also learned there that the
size of the turn matters and not its sign. This was not the best scorer: I took the one
with no tuned constant, and rounded its cutoff (best there 1.57).
Practice: sorts 0.906 (1 is perfect, 0.5 is a coin), right in 85%, and none under 0.6.

That a loop which turns back harder than 1 cannot hold still is long known. What is
being tested is whether the number also foretells never repeating, which it need not.

## Pass marks

**Fresh:** 300 new settings (seed 7001), same ranges, first start.

1. The call is right in at least 80%.
2. It sorts at least 0.85.
3. It beats the best single knob (n, how sharp the hump is) by at least 0.05.
4. Under 1, at most 5% never repeat.

**Outside:** 300 settings (seed 7002) beyond where I looked: T 30 to 60, n 10 to 16,
m 2 to 16, drains 0.02 to 0.8, total 3 to 100, w 1.2 to 6.

5. It still sorts at least 0.75.

Settings where no balance point is found count as wrong calls in 1 and are left out of
the sorting, and are reported. I expect 1 to 4 to hold and 5 to be a coin toss: there
nearly all turn hard, so there is less to sort. Nothing changed after results.
