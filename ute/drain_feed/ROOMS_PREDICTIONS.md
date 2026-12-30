# The door, the hallway and the cheater: predictions, written before any run (29 Dec 2026)

From Sean's chat with another session, passed here with his "Yes, send all three" (7:57 PM
ET): two rooms and a door that opens on pressure ("too much collapses down, too little
collapses up"); a hallway that is "ours"; and doors that are unlocked, where rooms keep out
of each other's by agreement. About the model only. No practice run.

## The model

Each room has a moving part x (a loop that hears itself T late, with a hump: too much
feeds less) and a store p it draws from and drains back to. Doors move store between
rooms, half the difference times k when open. Total = both rooms (+ hallway) and is kept
exactly: a check on the code, not a mark.

- **Doors:** shut; always open; **pressure** (opens when the stores differ by more than a
  share w); **random** (open the same share of the time as the pressure door in that
  setting, flipping at random, about every 5 time units).
- **Hallway:** a third store, "ours", with a pressure door to each room.
- **Cheater:** pressure door, but room B now and then takes from A's store for 5 time units.
  A either does nothing, or answers in kind: takes back the same amount afterwards.

300 settings (seed 4242): T 2 to 20, hump n 4 to 10, each room its own drain 0.1 to 0.5,
k 0.05 to 1, w 0.05 to 0.3, total 2 to 6. Rooms start uneven (A holds 80%). Read from 300
to 1000. **Good** = the rooms end within 10% of the total of each other, and both still move.

## Pass marks

1. **Door:** the pressure door is good in at least 15 more settings than each of shut,
   always open, and random.
2. **Hallway:** good in at least 15 more than the pressure door alone.
3. **Hallway carries:** a bump in room A (0.1% of the total, moved from its store into its
   moving part at time 300) still changes room B's moving part by more than 0.01% of the
   total somewhere in the last 100 time units, in at least 15 more settings than with the
   pressure door alone.
4. **Cheater:** answering in kind is good in at least 15 more than doing nothing.
5. **Cheating pays less when answered:** B's average lead is at least halved.

I expect: 1 beats shut and random but **not** always open (an open door evens fastest), so
1 fails; 2 a coin toss; 3 fails (a hallway is a slower path); 4 and 5 hold, partly by
construction, since answering in kind is built to give back what was taken. Nothing
changed after seeing results.
