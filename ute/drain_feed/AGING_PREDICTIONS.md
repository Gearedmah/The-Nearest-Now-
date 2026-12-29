# A lock that ages with its key: predictions, written before the scored run (29 Dec 2026)

`quiet.py` left a lock so exact that a true key worn by 0.01% was mostly shut out. Sean
had said the lock could mold around one key; asked if I should build one that ages with
its key and then try to trick it: "Please".

- **Visits:** as in the long quiet lock (20 new questions, each answer within 1% of the
  swing), with up to three tries a visit.
- **Wear:** at each of 100 visits every number of the key changes by a little (0.0003%
  on average), always in its own one direction.
- **Molding:** each time it opens, the lock reshapes its own numbers to fit those 20
  answers. It never molds when it stays shut.

The tricks:

- **Stolen copy:** made on day one, never updated, tried at the end.
- **Listening thief:** the same copy, but overhears every third visit and molds too.
- **Dragging:** someone who holds a copy goes instead of the owner and answers a tiny bit
  more like another key (1% off in every number) each time, as fast as the door lets
  them, for up to 120 visits.

**Practice** (8 old keys, 60 visits): the rigid lock opened at the end for 2, the molding
lock for 6; the two it lost were lost from the first visits. The stolen copy opened 1 of
those 6, the listening thief all 6. Dragging shut the owner out within 10 visits every time
and reached the other key for 2.

## Pass marks (24 never-repeating keys, as in `quiet.py`)

1. The rigid lock opens for at most 10 of 24 after 100 visits.
2. **The molding lock** opens for at least 16 of 24.
3. **The stolen copy goes stale:** it opens at most a quarter of the locks that still open
   for their owner.
4. **The listening thief keeps up:** opens at least three quarters of those.
5. **Dragging shuts the owner out** within 20 visits, for at least 20 of 24.

I expect all five. 4 and 5 passing means the tricks work and the lock has two real
holes. Not scored: how often dragging gets all the way. Nothing changed after results.
Not for protecting anything.
