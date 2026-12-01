# Plan and preregistration: the finer sweep along the ridge

Written 2026-12-01 (about 02:45 ET), before any sweep code, at Sean's call
("run the finer sweep along the ridge"). Model, measures, thresholds, starts
and seed are unchanged from `plan.md` (frozen, sha256 `b8fa6ac8…`); only the
grid is finer. The coarse grid found 2 band cells of 64, (κ 3, λ 0) and
(κ 6, λ 0.5), and κ = 5 jumping from dissolving to frozen between λ 0.1 and
0.2.

## Grid

κ from 2.5 to 8.0 in steps of 0.25 (23 values); λ from 0 to 0.9 in steps of
0.025 (37 values): 851 cells, 16 starts each, 3,000 steps. Band cell: at
least 12 of 16 starts balanced (moving, generating, recognisable), as before.

## Frozen predictions (all guesses)

- **R1 · the ridge rises.** Among κ values with at least one band cell, the
  middle λ of the band cells increases with κ: Spearman ρ > 0.8.
- **R2 · it is one piece.** The band cells form one connected set (cells
  touching side by side or corner to corner count as connected), or at most
  two pieces.
- **R3 · κ = 5 has a band.** At least one band cell at κ = 5 with λ between
  0.1 and 0.2.
- **R4 · it is narrow.** At every κ ≥ 5 the band cells span at most 0.1 in λ
  (at most 5 consecutive grid steps).
- **R5 · it is rare.** Band cells are fewer than 10% of the 851.
- **R6 · reproduction.** The two coarse band cells, (3, 0) and (6, 0.5), are
  band cells here too (same starts, same code).

If R1 or R2 fails, the "ridge" reading from the coarse grid is wrong or
incomplete, and that is reported first. Nothing in the model or thresholds
changes after the run.
