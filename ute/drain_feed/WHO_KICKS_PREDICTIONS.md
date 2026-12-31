# What makes a setting kick: predictions, written before the scored run (31 Dec 2026)

`kick.py`: rooms that time their own kicks (d = 1%) kicked in 95 of 300 settings, and all
the gain was there. Asked from Sean's other chat, with his Allow: what makes a setting
build up enough to kick, do one or two numbers decide it, and does it connect to the step
size of the bangs.

**Practice, on those same 300 settings (seed 4242), already looked at:**
- One number sorts it: k, the strength of the hallway's doors (how fast it lets in and
  gives back). Kicking settings have median k 0.27, others 0.68. "Kicks when k < 0.35" is
  right for 84%. No other single number comes close (next best: room A's drain, 0.63 on a
  0-to-1 sorting score where k gets 0.90). No pair beats k alone (best k/E, 0.899).
- **Warning 1:** settings that kick are grabbing 99.6% of the time (median): they kick
  again the moment a kick ends. These are not rare bangs; it is a grab that is nearly
  always on.
- **Warning 2:** the time between kick starts is 5.04 (median), and steady in 81 of 86: that
  is the length I gave each kick, not a rhythm of the rooms.

## Pass marks, on 300 fresh settings (seed 4243), one run

1. "Kicks when k < 0.35" is right for at least 80%.
2. The best pair from practice (k/E) sorts better than k alone by at least 0.03.
3. In at least half of the kicking settings, the time between kick starts varies by less
   than 20%.
4. **The step is the rooms' own:** with kicks of length 3 instead of 5, the median time
   between kick starts changes by less than 20%.

I expect 1 and 3 to hold and 2 and 4 to fail: 4 failing would mean the "step" is mine, not
theirs, and nothing here yet speaks to the step size of the bangs. Nothing changed after
results. Model only.
