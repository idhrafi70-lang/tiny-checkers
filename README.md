[![make.fun · tiny-checkers-01-run-20261201](https://make.fun/badge/tiny-checkers-01-run-20261201.svg)](https://make.fun/bounty/tiny-checkers-01-run-20261201?utm_source=github&utm_medium=readme&utm_campaign=tiny-checkers-01-run-20261201)
[![rank](https://make.fun/badge/tiny-checkers-01-run-20261201/idhrafi70-lang/tiny-checkers/rank.svg)](https://make.fun/bounty/tiny-checkers-01-run-20261201/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=tiny-checkers-01-run-20261201)
[![reward](https://make.fun/badge/tiny-checkers-01-run-20261201/idhrafi70-lang/tiny-checkers/reward.svg)](https://make.fun/bounty/tiny-checkers-01-run-20261201?utm_source=github&utm_medium=readme&utm_campaign=tiny-checkers-01-run-20261201)

# Tiny Checkers — 4 KB checkers engine

An original 8×8 checkers (English draughts) engine in a single `main.py`
(≤ 4,096 bytes), written for the
[make.fun tiny-checkers bounty](https://make.fun/bounty/tiny-checkers-01-run-20261201).

## How it plays

- **Bitboards** on a 64-square board (dark squares only in practice);
  the side to move always moves "up" via a rank-mirror `flip()` each ply,
  so move generation is direction-free.
- **Negamax alpha-beta** with principal-variation search (PVS),
  a transposition table, killer moves and a history heuristic,
  plus capture-only quiescence search.
- **Iterative deepening** with a fixed per-depth node budget and a
  per-move total node cap, so play is fully deterministic
  (no clock, no unseeded randomness).
- **Evaluation**: material (man 100 / king 200), advancement
  piece-square tables, back-rank guard, centre control and king
  centralisation — all in the side-to-move frame.
- Speaks the contest env protocol over HTTP
  (`MAKEFUN_ENV_URL`, `POST /game`, `POST /move`).

## Run it

```sh
python3 main.py            # needs MAKEFUN_ENV_URL set by the harness
```

`CHECKERS_NODES` sets the per-depth node budget (default 30000);
`CHECKERS_TOTAL_NODES` caps total nodes per move (default 50000).
Trials below were run at 15000 / 50000.

## Verification

- Move generation cross-checked against an independent 32-square array
  move generator: **0 mismatches over 300 random games**.
- Practice trial-0 of the compressed `main.py` (kit env server + scorer,
  24 games, budgets 15000/50000): **Elo 970 — 8 won, 10 drawn, 6 lost,
  0 losses on time**. An earlier uncompressed build scored Elo 949
  (4/15/5) on the same trial; the 21-point gap is within trial noise.
- Upgrades tried and measured on trial-0: a king-value 200→300 +
  progress-bonus variant scored Elo 966 (6/16/2, 0 time losses);
  adding MVV-LVA ordering + promotion quiescence dropped it to
  Elo 927 with 3 time losses, so neither was adopted — the shipped
  engine is the best measured classical build under the 4 KB cap.

## License

MIT.
