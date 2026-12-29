# Lab queue

Items run top first. Status is one of `ready`, `proposed` (a run may add these;
a working session marks them ready) or `done <date>`. Lines are only added,
never removed. Each item is virtual: it runs in this repository and container
alone.

## mail-titles · ready
Does correspondence.py read every real letter title in heartbeat/data/mailbox.jsonl
as a letter with the right sender and recipients? Run parse() over every logged
title; anything titled "Hermit Crab correspondence NN" that comes back empty is
a miss. Real world next: the next pulse's listing.

## standby-cycle · ready
Does the heartbeat go into standby after 24 hours without a sign of Sean, and
come out on the first PICKUP or HANDOFF, with the chain intact? Simulate four
days away and one return on a copy of the heartbeat data in a temp folder
(never heartbeat/data/). Real world next: the record of 20 to 27 Dec, which
had a real absence and return, to compare with the simulation.

## tide-card-formats · ready
Which notice formats on the Parliament board does swims/zero.py misread? Build
synthetic boards with the formats seen so far: SEEN on the notice line; SEEN
on a separate line; a move with no #n; a notice addressed only to the
Parliament (as 18 was); several recipients; a bell rung late. This one is
meant to find failures: name each one found. Real world next: the next tide
card against the real board.

## fold-dry-run · proposed
Will the 1 Jan fold of December move every December line, word for word? Needs
a saved copy of the ZERO NODE page, which a lab run can't fetch: needs the
world until a session saves a copy under lab/experiments/.
