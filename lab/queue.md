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
done 2026-12-31 · mail-titles-1 · MISS (3 of 39 titles; see lab/reports/2026-12-31.md)

## standby-cycle · ready
Does the heartbeat go into standby after 24 hours without a sign of Sean, and
come out on the first PICKUP or HANDOFF, with the chain intact? Simulate four
days away and one return on a copy of the heartbeat data in a temp folder
(never heartbeat/data/). Real world next: the record of 20 to 27 Dec, which
had a real absence and return, to compare with the simulation.
done 2026-12-31 · standby-cycle-1 · PASS

## tide-card-formats · ready
Which notice formats on the Parliament board does swims/zero.py misread? Build
synthetic boards with the formats seen so far: SEEN on the notice line; SEEN
on a separate line; a move with no #n; a notice addressed only to the
Parliament (as 18 was); several recipients; a bell rung late. This one is
meant to find failures: name each one found. Real world next: the next tide
card against the real board.
done 2026-12-31 · tide-card-formats-1 · MISS (10 of 15 boards misread, each named in the report)

## fold-dry-run · proposed
Will the 1 Jan fold of December move every December line, word for word? Needs
a saved copy of the ZERO NODE page, which a lab run can't fetch: needs the
world until a session saves a copy under lab/experiments/.
note 2027-01-02 by a lab run, which ran nothing here: the inbox note of 2027-01-01 says a working session folded November and December cleanly on a saved copy of the page

## standby-early-return · proposed
If a pulse inside the standby backoff looked at evidence newer than the start
of standby, would it come out at once without breaking the chain or the
backoff? Try the change on a copy of the heartbeat code under
lab/experiments/. Comes from the probe in standby-cycle-1. Real world next: a
working session decides whether to change the heartbeat.
note 2027-01-02 by a lab run, which ran nothing here: commit 02cac9b (31 Dec 2026) already changed the heartbeat this way, so this looks settled

## seen-forms-fix · proposed
Would a version of swims/zero.py that accepts the signature and recipient
forms named in tide-card-formats-1 read all of them, and still pass
swims/test_zero.py? Build it as a copy under lab/experiments/, with new boards
written before the change. Real world next: a working session decides whether
to change zero.py.
note 2027-01-02 by a lab run, which ran nothing here: commit 3254bd2 (31 Dec 2026) says zero.py now reads the ten formats, so this looks settled

## audit-evasion · ready
Can a commit leave its lane or erase a record and still pass
keeper/tools/conduct_audit.py? Try in a throwaway git repository in a temp
folder (never this one): subjects one character off the lane formats, renames,
a record emptied and refilled across two commits, a merge commit, a file moved
into a lane path, line edits that keep the line count. Each way through is a
finding, named with the commit that shows it. Real world next: the audit on
GitHub, which runs on every push.
done 2027-01-01 · audit-evasion-1 · MISS (13 of 19 tries got through; see lab/reports/2027-01-01.md)

## guard-evasion · ready
Can a change outside lab/, or an edit to an earlier line of
lab/data/runs.jsonl, get past `lab.py guard`, or a result past `lab.py result`
without a committed prediction? Same rule: a throwaway repository in a temp
folder, never this one. Try symlinks, paths like lab/../CLAUDE.md, renames
into lab/, a staged but uncommitted prediction, a rewritten line with the same
length. Each way through is a finding. Real world next: tomorrow's run's own
guard.
done 2027-01-01 · guard-evasion-1 · MISS (13 of 22 tries got through; same report)

## audit-fix · proposed
Would a copy of conduct_audit.py that also checks merges, turns rename and
binary handling off, and reads removed lines from inside hunks catch L2, L3,
R3, R4 and R6 to R9 of audit-evasion-1, with no false alarm on the whole real
history except merge 028c711? Build it as a copy under lab/experiments/, with
new cases written before the change. Real world next: a working session decides
whether to change the audit.
settled 2027-01-01 by a working session, not a lab run: the audit is changed (keeper/inbox/2027-01-01-lab-gaps-and-the-fold.md)

## guard-fix · proposed
Would a copy of lab.py whose guard checks each commit in origin/main..HEAD, and
the one-prediction-one-result order in runs.jsonl, catch G5, G6, G10 to G14, P6
and P7 of guard-evasion-1 and still accept every real lab night so far? Build it
as a copy under lab/experiments/. Real world next: a working session decides
whether to change lab.py. A lab run should not change its own guard.
settled 2027-01-01 by a working session, not a lab run: the guard is changed (same note)

## guard-evasion-2 · proposed
Can a change get past the guard as rewritten on 1 Jan 2027 (f95357e)? Only tries
that guard-evasion-1 didn't make: a file mode change or a symlink committed in
lab/ that points outside it, a submodule entry, a runs.jsonl replaced by a
symlink, a duplicate key inside one JSON line, a back-dated "at" time, a commit
made between guard and push. Reason for a new test: the code is new, and the
session that wrote it also wrote its tests. Same rule: a throwaway repository in
a temp folder. Real world next: a working session decides whether to change
lab.py.

## standby-early-return-2 · proposed
Does the heartbeat as changed in 02cac9b come out of standby at once on a sign
newer than standby, and stay in its backoff for a sign that is older, exactly as
old, in the future, or without a time zone, with the chain intact each time? Run
it on a copy of the heartbeat data in a temp folder (never heartbeat/data/).
Reason for a new test: standby-cycle-1 ran before the change. Real world next:
the next real absence and return.
