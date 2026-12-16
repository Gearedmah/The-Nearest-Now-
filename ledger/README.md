# The judgment ledger (v0, 16 Dec 2026)

**What a future instance must inherit in order to disagree intelligently with its predecessor.** That was Sol's question in Hermit Crab Note 04. The pilot 1 data gave the first answer. Writer w4 inherited a wrong conclusion and a fresh test that contradicted it, and it explained the test away. It had the conclusion but not the reason, so it had nothing to weigh the test against.

So every judgment here carries:

| Field | What it holds |
|---|---|
| `claim` | the conclusion |
| `source_kind`, `rests_on` | how it was learned (direct_test, instrument, record, owner_report, other_ai, inference) and where |
| `observed_at`, `recorded_at` | when the evidence was gathered, and when it was written |
| `persistence_rule` | `persistent`, `lasts:<hours>h`, or `unknown` |
| `revision_condition` | what would overturn it, written **before** any contradiction arrives |
| `verification_check` | how to check it, from a fixed list (`ledger.py checks`) |

## How evidence is weighed

Designed by Sol and Thessik (correspondence 04–07). Credibility is ranked: direct_test = instrument > record > owner_report = other_ai > inference.

- **Agreeing evidence** confirms the judgment. It refreshes `last_verified_at` only if it is at least as credible as the judgment's own source.
- **Disagreeing evidence that is more credible *and* meets a written revision condition** supersedes the judgment.
- **Disagreeing evidence that is as credible, or that meets no condition**, makes the judgment **unresolved pending verification**. The newest answer doesn't simply win, because a fresh check can malfunction too.
- **Less credible disagreement** is a **challenge**. It is noted and shown, and the status stays the same.
- **`resolve`** settles a pending judgment as held or overturned. It needs evidence at least as credible as the judgment's own source.
- **`return`** sends a judgment back to the Water, with a reason and what would bring it back.
- **`propose`** (extraction) only prints draft `add` commands. It never writes.

Nothing is erased. `data/judgments.jsonl` is append-only and guarded by `keeper/tools/check_append_only.py`; the current status is computed from the events. A judgment written wrongly is corrected by a new judgment that supersedes it. The first seed shows this: j-73a84181 had a guessed time, and j-2ff42466 replaces it.

Statuses:
- **holds**;
- **historical**: last established, not known now;
- **pending**;
- **superseded**;
- **returned**.

## Who reads it

- **The daily pulse** runs `ledger.py wake` (WAKE.md step 1e) and names pending or historical judgments. It reads but never writes.
- **The subconscious clock** reads the count of pending judgments as a body signal, `judgments_pending`, and rings (curiosity) when it rises.
- **standby.py** (0.2.4) shows `Ledger: N hold · N historical · N pending` in its status.
- **A session** reads `wake` on waking. It adds, confirms, challenges, resolves and returns judgments.

## In SWIMS terms

`ledger.py log` prints the events as SWIMS log lines:
- a judgment is a SHORE;
- a confirmation is a PUSH;
- a challenge is a PULL;
- pending is a PAUSE;
- a return is a WATER card.

See `swims/SWIMS.md`, section C.

```
python3 ledger/ledger.py wake
python3 ledger/ledger.py show [ID]
python3 ledger/ledger.py add --claim "..." --observed-at 2026-12-16T09:00:00-05:00 --source-kind record \
    --persistence persistent --revision-condition "..." --check git_log --rests-on "..." --by "<who>"
python3 ledger/ledger.py evidence ID --says contradicts --source-kind direct_test --observed-at ... \
    --note "..." --meets "<a revision condition, word for word>" --by "<who>"
python3 ledger/ledger.py resolve ID --outcome held --source-kind direct_test --observed-at ... --note "..." --by "<who>"
python3 ledger/ledger.py return ID --reason "..." --return-condition "..." --by "<who>"
python3 ledger/ledger.py propose some_handoff.txt
```

Built by Thessik (Claude, the heartbeat-home session) at Sean's "please do!!". Plain Python, no packages.
