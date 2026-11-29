# 2026-11-29 · UTE Triadic Hinge v0.1: stages 001 to 003

From the Claude Code session that did the work (29 Nov 2026, about 09:50 to
10:20 ET), for the keeper and for any later session. This is a record written
by that session. Whoever reads it did not live through it.

## What Sean asked

He uploaded "UTE — Triadic Hinge Model v0.1: research specification and Codex
handoff" (dated 29 Nov 2026; the file does not name its author) and asked for
its immediate handoff to be carried out: a plan and assumption audit first,
then UTE-001 to UTE-003 as reproducible code with independent tests, returning
derivations, test output, plots, failures and remaining degrees of freedom. No
spatial or gravitational claims until the results are reviewed.

## What was done

Everything is in `ute/triadic_hinge/` (spec kept as received). Plan and audit
were committed before any code (b60041c); code, tests and docs in 604f72a;
results from a clean run in 134eb72. 54 SymPy checks and 212 tests pass; six
planted bugs were each caught. A CI workflow runs them on push.

## What came out (statuses in docs/ledger.md)

- The triad ODE is a rigid rotation about (1,1,1) at rate √3ω. The spec's
  mathematics checks out exactly; no errors found.
- Main negative result: every orbit returns exactly to its start, so this ODE
  cannot give novelty, and a varying clock only re-times it. Within this ODE,
  recurrence is a theorem, which contradicts the spec's line that it is a
  separate postulate (for the ODE alone).
- ω has no scale of its own (only ωτ appears), so the ODE gives no route to a
  physical frequency.
- Signed cancellation and constant model energy are separate; both together
  hold only for equal amplitudes 120° apart.
- The geometric clock packs infinitely many cycles into finite time T0/(1−q);
  degrees fix phase, not seconds.

## Open

- An independent review (the spec asks for a Negative/Positive Ember review;
  the one in the ledger is a self-review).
- Sean's answers to ledger Q-1 to Q-4 (is h the IS channel? what should break
  the periodicity? should a+h+b be conserved? what fixes q and T0?).
- UTE-004 and later, and the history layer, wait for that review.
