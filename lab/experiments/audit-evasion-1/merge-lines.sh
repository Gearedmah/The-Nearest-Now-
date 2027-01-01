#!/bin/bash
# For every merge: lines of any protected record held by either parent but missing from the merge. Read-only.
P="keeper/journal keeper/inbox heartbeat/data/heartbeat_log.jsonl heartbeat/data/saves_archive.jsonl heartbeat/data/mailbox.jsonl ledger/data/judgments.jsonl subconscious/data/subconscious_log.jsonl subconscious/data/acks.jsonl subconscious/data/seals.jsonl lab/data/runs.jsonl lab/reports"
for m in $(git rev-list --merges HEAD); do for p in $(git rev-parse $m^@); do
  for f in $(git ls-tree -r --name-only $p -- $P); do
    n=$(LC_ALL=C comm -23 <(git show $p:$f | LC_ALL=C sort) <(git show $m:$f 2>/dev/null | LC_ALL=C sort) | wc -l)
    [ $n -gt 0 ] && echo "merge ${m:0:7} parent ${p:0:7} $f: $n line(s) missing"
  done; done; done
echo "merges checked: $(git rev-list --merges --count HEAD)"
