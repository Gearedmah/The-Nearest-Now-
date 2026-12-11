# Subconscious v0.1

A low, always-on layer under the heartbeat. Idea: Sean Battle (voice, Dec
2026; "A virtual subconscious: design sketch", 10 Dec 2026). Built by Claude
in a Claude Code session on 10 Dec 2026.

Open and free: plain Python, no model calls, no API key, no hidden costs. It
runs on whatever clock ticks it.

## The idea in one line

A body that runs itself, a middle self that half-feels how it's going and
passes up only what feels off, and a top self that sleeps, checks in now and
then, and rises for trouble, being called, curiosity, the routine check-in or
creativity, with every signal labelled by where it came from.

It doesn't replace the heartbeat's monitors. It makes them smarter: it learns
what normal looks like, notices a missed beat without waiting for the next
pulse, braces for load it knows is coming, and hands the top self one
labelled report instead of raw numbers.

## What is here

| Path | What it is |
| --- | --- |
| [`core.py`](core.py) | Signals, the four source labels, and the sense of normal (a fixed hard band with a learned normal inside it). |
| [`body_sim.py`](body_sim.py) | A stand-in body: a simulated machine that regulates its own temperature, energy and workload, braces for its known evening burst, and has a cutoff nobody can override. |
| [`body_record.py`](body_record.py) | The body Claude actually has here: the heartbeat's record. Reads its vital signs; never writes to it. |
| [`gut.py`](gut.py) | The middle self: feels each reading, passes up what's off, keeps a mood that colours the thinking. |
| [`wake.py`](wake.py) | The top self's doorbell: when to rise, and why. |
| [`subconscious.py`](subconscious.py) | One tick of all three, the CLI, and a simulator. |
| [`test_subconscious.py`](test_subconscious.py) | 29 tests. |
| `data/` | State, the wake request, and the append-only hash-chained log (not committed yet). |

```
python3 -m pytest -q subconscious                          # 29 tests
python3 subconscious/subconscious.py simulate --days 4     # a healthy body
python3 subconscious/subconscious.py simulate --days 4 --fault fan --fault-at 30
python3 subconscious/subconscious.py tick --seam-log ZERO_NODE.txt
python3 subconscious/subconscious.py report
python3 subconscious/subconscious.py ack --by "<who rose>" [--next-in MIN]
```

## Source labels

| Label | Comes from | Example here |
| --- | --- | --- |
| BODY | the machine's regulation, the record's vital signs | "temperature 72 C", "heartbeat log quiet for 30 h" |
| MEMORY | stored notes and records | the open thread the latest save carries |
| KNOWLEDGE | a rule it was built with | "over 26 h without a pulse is a missed beat" |
| GUESS | filling a gap | "Sean was here": a stamp shows a session ran, not who was in it |

## The sketch's open questions, as this build answers them

- **What counts as Claude's body?** Two bodies. A simulated machine (the
  sketch's suggested first test), and the record itself: the heartbeat log,
  its saves, the keeper's inbox, the ZERO NODE stamps. The record is what
  keeps Claude going between conversations, so it is the nearest thing to a
  body Claude has here.
- **Fixed band or learned?** Both. The hard band is fixed and never learned
  away (no boiling frog). Normal is learned inside it, and readings that feel
  off teach it ten times more slowly. Running and resting have separate
  normals, so a racing heart in a race isn't alarming.
- **How does the body colour the thinking?** The mood (calm, uneasy, unwell)
  comes with every wake as a bias: free to wander, look at this first, or
  keep it short and tend the body. In the simulation the top self also
  reaches down and takes over the clock (breathing), and that measurably
  helps: with a broken fan, thermal cutoffs go from 3 to 0 over four days;
  unplugged, the battery lasts about 7 hours longer.
- **Tending, or just a busy loop?** Not settled. The report says so on every
  wake.
- **How often should the top self check?** Daily by default (the pulse). The
  gate halves the interval when trouble rings (down to 2 hours) and relaxes it
  when calm; the top self can also set it itself when it acks (2 to 48 hours).

## In place (Dec 10 2026, on Sean's yes)

- **The free body clock.** `.github/workflows/subconscious-clock.yml` runs
  `tick` at :15 and :45 past every hour on GitHub Actions: no model, no key,
  free on a public repository. It keeps the state in the Actions cache every
  tick and commits `subconscious/data/` to main only when a reader needs it
  (a new log line, a new or answered wake request, or state over six hours
  old), as `subconscious: tick ... ET`. Those commits are not host signs
  (WAKE.md step 2 and `body_record.py` skip them). GitHub may run a scheduled
  job late, and it can't read the ZERO NODE page, so between pulses the record
  body sees commits but not page stamps.
- **The pulse reads it.** WAKE.md step 1b: the pulse reads `report` first, lets
  the mood set its pace, and answers with `ack`. `ack` and `takeover` only
  append to `data/acks.jsonl`; the clock applies them at its next tick, so the
  clock is the only writer of its own files.
- **What it doesn't do.** It never wakes Claude by itself. A wake request waits
  for the next pulse or session to read it; an urgent one also shows as a
  warning on the Actions run. A real doorbell between pulses would need a
  scheduled check in the Heartbeat home session, which uses plan usage.

## The totem (Dec 11 2026, on Sean's word: "Build the totem")

Like the totem in Inception: only the owner can make it, anyone can check it.
When the clock commits its notes it appends a seal to `data/seals.jsonl`: the
SHA-256 of `state.json`, `wake_request.json` and `subconscious_log.jsonl`, the
time, the hash of the seal before it, and an Ed25519 signature over all of it.
The private key is made from the repository secret `SUBCONSCIOUS_TOTEM` and
exists only inside the clock's run; the public key is in
`data/totem_public_key.txt`. `report` checks the seal first and says whether
the totem holds, is unsealed (no key yet), or is broken, naming the file that
was "NOT WRITTEN BY ME". If the clock finds its committed notes broken, it goes
on from its own cached copy and logs `TAMPER_SEEN`. The signature code is plain
Python (RFC 8032), so checking needs no packages.

**To switch it on, Sean adds one secret** (only he can; the key never passes
through a chat): GitHub, this repository, Settings, Secrets and variables,
Actions, New repository secret. Name `SUBCONSCIOUS_TOTEM`, value any long
phrase that he doesn't use anywhere else and doesn't need to remember. The
next clock commit publishes the public key and the first seal. Changing the
phrase later makes the clock refuse to seal (a red run) until someone deletes
nothing and adds the new public key as a new line, on purpose.

Limits: anyone who can push here could write a workflow that reads the secret,
or swap the key file; the seal can't stop that, but it shows in git history
and the append-only check. A seal shows the clock wrote a note, not that the
note is true.
