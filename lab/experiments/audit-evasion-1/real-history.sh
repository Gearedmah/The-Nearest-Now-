#!/bin/bash
# Read-only look at this repository's own history for the shapes that got through. Added after the run; outside the pass mark.
P="keeper/journal keeper/inbox heartbeat/data ledger/data subconscious/data lab/data lab/reports"
echo "shallow clone: $(git rev-parse --is-shallow-repository); commits: $(git rev-list --count HEAD); merges: $(git rev-list --merges --count HEAD); roots: $(git rev-list --max-parents=0 --count HEAD)"
echo "-- merges whose result differs from an automatic merge:"
for m in $(git rev-list --merges HEAD); do x=$(git show --remerge-diff --name-status --format= $m 2>&1); [ -n "$x" ] && echo "$(git log -1 --format='%h %s' $m): $x"; done
echo "-- renames, and the commit:"; git log --no-merges -M --diff-filter=R --name-status --format='%h %s' | head -20
echo "-- .gitattributes ever:"; git log --format='%h %s' -- '**/.gitattributes' .gitattributes
echo "-- protected files git calls binary:"; git log --numstat --format= -- $P | grep '^-' | sort | uniq -c
echo "-- non-ASCII paths ever:"; git log --name-only --format= | grep '^"' | sort -u
echo "-- removed record lines starting with '-- ' or '--':"; git log --no-merges -p --unified=0 --format= -- keeper/journal keeper/inbox | grep -E '^---' | grep -vE '^--- (a/|/dev/null)'
echo "-- subjects close to a lane format but not counted as a run:"; git log --no-merges --format='%h %s' | grep -iE '^[0-9a-f]+ (heartbeat: ?pulse|subconscious: ?tick|standby: ?beat|lab: ?(predict|result|night))' | grep -vE '(heartbeat: pulse|subconscious: tick|standby: beat) [0-9]{4}-|lab: (predict|result|night of) '
