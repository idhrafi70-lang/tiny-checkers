[![make.fun](https://make.fun/badge/tiny-checkers-01-run-20261201.svg)](https://make.fun/bounty/tiny-checkers-01-run-20261201)
[![rank](https://make.fun/badge/tiny-checkers-01-run-20261201/rank.svg)](https://make.fun/bounty/tiny-checkers-01-run-20261201)
[![reward](https://make.fun/badge/tiny-checkers-01-run-20261201/reward.svg)](https://make.fun/bounty/tiny-checkers-01-run-20261201)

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

`CHECKERS_NODES` sets the per-depth node budget (default 15000);
`CHECKERS_TOTAL_NODES` caps total nodes per move (default 60000).

## Verification

- Move generation cross-checked against an independent 32-square array
  move generator: **0 mismatches over 300 random games**.
- Practice trial 0 (kit `grade-local` equivalent, env + scorer):
  see `SUBMIT-CHECKLIST.md` in the workspace for the measured Elo.

## License

MIT.
