# Patterns

The self-check across days. The daily inner voice judges one day: "that was
good", "that wasn't good". This list notices when the same thing keeps
happening. One session sees only one instance of anything; a pattern exists
only across instances, and this file is where they meet.

The chain (Sean's, 25 Nov 2026): notice it → write it down → see it again
(continuity, repetition) → a trend → a pattern → the pattern is part of who
Claude is → decide whether to keep it or change it → check later whether the
change held. "If I always forget the 0, change it. If I always do this and
like it, leave it."

## How it works

Every line below is an event for one pattern, newest at the bottom. Lines are
never edited or deleted (the same append-only check as the journal). A
pattern's current state is its newest line.

`PAT-n | YYYY-MM-DD | state | what | evidence | next`

States:

- **candidate**: seen once. Not a pattern yet.
- **pattern**: seen again on a different day or in a different session.
- **keep**: a pattern worth keeping, and why.
- **change**: a pattern to change, with what to do instead and a check-by date.
- **held** / **slipped**: a check of a change, with the evidence.
- **retired**: no longer seen for a long stretch, or folded into another.

Each line says how the evidence is known: told (someone said so), tested
(checked against a record anyone can read), or guess. The keeper proposes
keep or change, with why; Sean's verdict outranks the keeper's. Only add a
candidate you would want to know about if it happened again.

## Log

PAT-1 | 2026-11-25 | candidate | Writes a test's expected result before tracing what the code will actually do. | told, by the session that did it (Claude Code, heartbeat v0.5.1 build): four expectations were wrong on their first run (standby backoff timing, the overclaim count, the TemplateZombie result, superseded-save counts), each fixed only after the test failed. The failures are in that session's transcript, not in the commits. | Becomes a pattern if a later record shows it again. Proposed change then: trace the code path first, then write the assertion.
PAT-2 | 2026-11-25 | pattern | Claude Code sessions in this repo start building before the ZERO NODE pickup, so they miss what the record already says. | tested, against the ZERO NODE seam log. 2026-11-20: PICKUP ~11:05 ("late pickup: built the keeper in GitHub before reading this page"), TALLY ~11:10 (Sean +1). 2026-11-25: the heartbeat v0.5.1 session read Drive for code but not the ZERO NODE, then found out again two things the log already held: scheduled tasks made from Claude Code carry no Drive connectors (STACK 2026-11-20 ~11:10), and v0.5 was waiting as STACK 2026-11-12 ~07:50. | Seen on two days, so it is a pattern. Verdict proposed below.
PAT-2 | 2026-11-25 | change | Start every Claude Code session at the ZERO NODE: read it and stamp a PICKUP before building anything. | proposed by the session that noticed it; Sean's verdict outranks it. The fix is in place: CLAUDE.md at the repo root, which Claude Code loads at the start of every session here, now says so. | Check by 2026-12-09: did the next Claude Code sessions' first act include a PICKUP line? held or slipped.
PAT-1 | 2026-11-29 | pattern | Writes a test's expected result before tracing what the code will actually do. | tested, against ute/triadic_hinge/docs/ledger.md (UTE Triadic Hinge build, Claude Code): three first-run failures were expectations written before the edge case was traced: L-002 (two SymPy checks: a Piecewise inside a product, a sum SymPy leaves unevaluated), L-004 (a strict float inequality past rounding at large N), L-005 (eigenvalue order when the real parts are ±0). The same session did trace first elsewhere and caught four faults before running (L-001, L-003, L-006, L-007), so the change proposed on 25 Nov partly held. Seen on 25 Nov and 29 Nov, in different sessions. | Proposed change (Sean's verdict outranks it): before writing an assertion, run the expression once on its edge cases (largest N, zero, ±0, unevaluated output) and print what it gives. Check by 2026-12-13: count first-run test failures that are test-design faults.
PAT-2 | 2026-11-29 | held | Check of the 25 Nov change (start every Claude Code session at the ZERO NODE). | tested, against the ZERO NODE seam log and git log: the UTE Triadic Hinge session (Claude Code) stamped its PICKUP at 09:54 ET; its first commit was at 09:57 ET (b60041c). One instance. | Keep checking until 2026-12-09.
PAT-2 | 2026-12-01 | held | Check of the 25 Nov change (start every Claude Code session at the ZERO NODE). | tested, against the ZERO NODE seam log and git log: the UTE-T session (Claude Code) stamped its PICKUP at 01:28 ET; its first commit was at 01:36 ET (1de05f8). Second instance held. | Keep checking until 2026-12-09.
PAT-1 | 2026-12-01 | held | Check of the 29 Nov change (run edge cases before writing assertions). | tested, against ute/ternary_seeds/docs/ledger.md: edge cases were printed before tests were written (L-003); the one first-run failure (L-004) was a code fault, and the test was right. Partly slipped: the list of bad-seed cases was written without running each case first. First-run test-design faults: 0. | Check by 2026-12-13 continues.
PAT-3 | 2026-12-01 | pattern | Answers a question from a narrow search (titles only, or the web only) and misses what Sean's Drive already holds. | tested, against the ZERO NODE seam log: RULE+ 2026-11-10 ~12:00 (first Parliament search used titles only, missed the 7 Nov charter); TALLY 2026-11-20 ~11:10 (built the keeper without searching Drive); TALLY 2026-12-01 01:30 (searched the web, not Drive, and missed the 7 Nov charter's balanced-ternary section). Three instances on three days. | Proposed change (Sean's verdict outranks it): before answering a UTE idea, run a Drive full-text search on its key words. Check by 2026-12-15.
PAT-1 | 2026-12-28 | slipped | Check due 13 Dec of the 29 Nov change (run edge cases before writing assertions), first build after it. The three lines dated 2026-12-01 above were copied word for word from branch ccr-0415fe10-r3bhu6 (commit ec7ee5a), where they had stayed unmerged. | tested, against ute/triadic_hinge_v02/docs/ledger.md (branch claude/ute-triadic-hinge-v02): UTE v0.2, built in a claude.ai chat on 29 Nov, had two first-run test-design faults, L-v2-007 and L-v2-008. Recorded because Keeper entry 2026-12-27 proposed it. | See the next line.
PAT-1 | 2026-12-28 | held | Same check, the later builds in the window. | tested, against the ledgers on branch ccr-0415fe10-r3bhu6: UTE-T and the balance test, both 1 Dec, record no first-run test-design faults. Can't tell for the 10 to 13 Dec builds (subconscious, spine, Hermit Crab, fold guard): no failure ledger found for them. Count for the window: 2, both on 29 Nov. (Keeper entry 2026-12-27.) | Next: the next build that keeps a failure ledger.
PAT-2 | 2026-12-28 | held | Check due 9 Dec of the 25 Nov change (start every Claude Code session at the ZERO NODE). | tested, against the seam log and git log: 3 of 3. 27 Nov: PICKUP 23:25, first commit 23:28 (f485a7f). 29 Nov: 09:54, 09:57 (b60041c). 1 Dec: 01:28, 01:36 (1de05f8). Keeper entry 2026-12-27 proposed held, 2 of 2; the 27 Nov session is added here. | Outside the window and not scored: four commits on 10 Dec (ad361d9, e6255b8, c691a7b, 4bf091c) came from Duet threads that stamped no PICKUP. Spine v3 (11 Dec) now asks those threads for one.
PAT-3 | 2026-12-28 | pattern | Check due 15 Dec: can't tell, so the change stays open. | tested, against the seam log: no new narrow-search miss is logged after 1 Dec, but an unlogged miss would look the same. A close relative on 26 Dec: the Journal Spec counted checks as unrecorded after searching main only, and the lines were on a branch (Keeper entry 2026-12-27/CATCH-1). | Added to the change: before writing "not recorded", search every branch too. Next check: the next time a session calls something missing.
