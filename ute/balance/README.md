# The balance test: past, present and future in one small model

Sean, 1 Dec 2026: "You must balance all 3 if you want peace" (past, current
and future projected self). This asks whether a mix exists in a toy model
where the system is at once moving, generating new information, and still
recognisable from its own past record.

- **Past:** a memory (running average of past states) pulls the present toward it, strength λ.
- **Present:** a steady carrier turns the state a quarter turn each step.
- **Future:** a kicked observer twists the state by an amount set by what it reads, strength κ.

Every move is a rotation, so energy is kept whatever the mix. Model,
measures, grid and seven predictions were frozen before any code
(`docs/plan.md`, sha256 `b8fa6ac8…`, commit 713db5c).

## What came out

All 7 frozen predictions held (`docs/ledger.md`). The shape is the news:

- **Each part alone fails its own way**, as in v0.2: memory alone freezes,
  the carrier alone loops, strong kicks alone dissolve (copies a hair apart
  separate; a 10-step forecast from the record misses by more than the
  sphere's average distance).
- **Balance exists, but as a thin ridge.** 2 of 64 cells are balanced:
  mild kicks with no memory (κ = 3), and strong kicks with strong memory
  (κ = 6, λ = 0.5, 16 of 16 starts).
- **A stronger future needs a stronger past.** The ridge runs diagonally;
  at κ = 8 it is only starting at λ = 0.8.
- **The edge is sharp.** At κ = 5 the grid jumps from "dissolving" to
  "frozen" without catching it.
- **A little past easily freezes a weak future.**

The kicked observer was rebuilt from the v0.2 findings document without its
code; its exponent (0.984 per observation) matches v0.2's reported 0.98.

## The finer sweep (851 cells)

`docs/plan_ridge.md` (frozen first), `src/ridge.py`, map in
`results/ridge_map.txt`. 4 of 6 predictions held. The finer grid corrects
the coarse one:

- **Two kinds of balance.** Gentle futures balance with no past at all
  (κ about 3, λ = 0). Strong futures balance only on a thin, steadily rising
  ridge (κ 5.25 to 8, λ 0.3 to 0.7). Between them (κ 3.5 to 5) nothing
  balances.
- **The ridge is the border** between dissolving (too much future) and
  looping (too much past): every balanced cell sits right on it, 1 to 3
  grid steps wide.

## Run it

    pip install -r requirements.txt
    python3 -m pytest -q tests      # 17 tests
    python3 src/run_all.py          # full grid, scorecard, manifest (about a minute)
    python3 src/planted_bugs.py     # 5 planted bugs, all caught
    python3 src/ridge.py            # finer sweep, 851 cells (about 4 min on 4 cores)

## Not claimed

Three numbers on a sphere. A ridge here makes "balance" measurable; it says
nothing about selves, minds or peace. Failures and revisions: ledger B-001
to B-004 (B-001 was a real instrument fault, the same one v0.2 hit).
