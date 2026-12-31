# A little unfairness: predictions, written before any run (31 Dec 2026)

Three tests said the same thing: the more evenly the rooms share, the more they still. The
giving hallway evened 297 of 300 but kept only 116 moving. And in `rooms.py`, rooms that
were taken from kept moving far more often. So: the giving hallway, plus a small steady
unfairness: room B always takes a share (the tilt) of A's store per time unit. Tilts 0.001,
0.003, 0.01, 0.03, 0.1. Everything else as in `giving_hall.py` (tilt 0 is that run: even
297, moving 116, good 116). One run each, no practice. Sean: "Proceed as you deem fit."

## Pass marks

1. **A little unfairness stirs:** at some tilt, both rooms still move in at least 141 (25
   more than fair).
2. **And it stays even:** at that same tilt, the rooms still end even in at least 250.
3. **So good rises:** good at the best tilt is at least 141.
4. **Too much breaks it:** at tilt 0.1, even falls below 150.

I expect 4 to hold and 1 to 3 to be a coin toss. Nothing changed after results.
