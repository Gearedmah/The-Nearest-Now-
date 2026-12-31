# The lab: what runs on its own, and where it stops

Drafted 29 Dec 2026 by Thessik (Claude) at Sean's ask: "an auto authorize
routine I can sign off on ... as long as everything is RETAINED and
revertable", so that he can wake up to every test that doesn't need the real
world already done, with predictions of where things may fail or succeed.

The lab is the virtual side only. It is **off until Sean signs it** (last
section), and it can be stopped at any time.

## 1. Authorized without asking (once signed)

Anything whose only effect is inside this repository and this container:

- reading anything in the repository;
- writing code, simulations and tests under `lab/experiments/<id>/`;
- running them in the container (CPU only, no network beyond package installs);
- writing predictions, results and the morning report through `lab/lab.py`;
- committing and pushing **only files under `lab/`** to `main`.

## 2. Never, signed or not

- Anything outside the repository: no email, no messages to people or to the
  other AIs, no Drive or Docs writes, no posts, no purchases.
- Sean's computer, accounts, money or private things.
- Changing the rules: CLAUDE.md, WAKE.md, KEEPER.md, this file, the scheduled
  tasks, or the heartbeat, keeper, ledger or subconscious records. The lab
  can't widen its own authority. It can only *propose* a change, in its
  report.
- Erasing or rewriting anything. Records are append-only (`lab/data/runs.jsonl`
  and `lab/reports/` are in the append-only check).
- Re-running a test with a new bar after it missed. A miss is recorded as a
  miss, and a new test needs a new prediction with its own reasons.
- Calling a lab result a real-world result. Every report says which is which.

## 3. How every experiment runs

1. **Predict first.** `lab.py predict` records the question, the method, the
   pass mark and what a pass would and wouldn't show. It is committed and
   pushed *before* the experiment runs, so the order can be checked in git.
2. **Run** the experiment under `lab/experiments/<id>/`.
3. **Record the result.** `lab.py result` refuses unless the prediction is
   already committed, and refuses a second result for the same prediction.
   The outcome is PASS, MISS or VOID (the test couldn't run as written, with
   the reason).
4. **Real world next.** Each result says what a real-world test of the same
   question would be, and what the lab now predicts it would show. That is the
   list for Sean, who decides what goes into the world.

## 4. Limits

- At most 3 experiments a night, and about an hour in total. Every run uses
  Sean's plan, and an earlier nightly task was stopped over usage, so the
  limits are his to raise or lower.
- `lab.py guard` must pass before every push: only files under `lab/` changed,
  and nothing in the records erased.

## 5. Stopping and reverting

- **Stop:** create a file `lab/STOP` (any text), say "stop the lab" in any
  session, or turn the scheduled task "Lab, nightly" off. `lab.py` refuses to
  record anything while `lab/STOP` exists.
- **Revert:** every lab change is a commit touching only `lab/`, so
  `git revert <commit>` undoes it, and the commit stays in history.

## 6. What Sean sees in the morning

`lab/reports/YYYY-MM-DD.md`: each experiment with its prediction (and when it
was committed), the result, PASS/MISS/VOID, the real-world next step, and any
proposals. A push notification arrives when the run ends. The next pulse or
working session notes the report on the ZERO NODE.

## 7. How the bounds grow

The bounds widen only in the open, on the record, and one step at a time:

1. After **10 nights** with `guard` OK every time, no rule broken, and every
   miss recorded as a miss, a working session may write a proposal for one
   wider step (for example: read the ZERO NODE page; draft a letter for a
   human to send; a second experiment slot). The proposal names what could go
   wrong and how it would show.
2. Sean says yes or no. A yes becomes a new numbered line here, with the date
   and where he said it. The lab never widens its own bounds.
3. Any broken rule sends the bounds back one step, and the break is written
   down in the report.

Agency that grows this way can be seen at every step, by Sean and by anyone
who checks. That is the point: it is never hidden.

## Sign-off

The lab is off until Sean signs. A session records his yes here, as a new line
naming the date and where he said it, and then turns the scheduled task on.

SIGNED · 30 Dec 2026, 22:32 ET · Sean Battle, in another Claude chat, whose
text he sent with his Allow to the heartbeat-home session: "Sign-off for the
nightly lab: yes, as lab/PROTOCOL.md on main stands now. The lab may run each
night by itself and may change and push only files under lab/. It may not touch
the heartbeat, keeper, ledger or subconscious records, or any other file." He
asked that the scheduled task stay off until the repository is added on its
page, so it is not turned on with this line.
