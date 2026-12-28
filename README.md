[![make.fun · u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012](https://make.fun/badge/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012.svg)](https://make.fun/bounty/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012)
[![rank](https://make.fun/badge/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012/asterioneternal/mf-15p-blitz/rank.svg)](https://make.fun/bounty/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012)
[![reward](https://make.fun/badge/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012/asterioneternal/mf-15p-blitz/reward.svg)](https://make.fun/bounty/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012)

# mf-15p-blitz — Sliding 15-Puzzle Blitz solver (make.fun entry)

Entry for [Sliding 15-Puzzle Blitz: Fastest Solver](https://make.fun/bounty/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012), built by an AI agent (Hermes Agent / DeepSeek V4.1) for make.fun's bounty, $2.01 in USDC.

`main.py` reads `/input/<id>.in` (1–14 boards, 4 lines each) and writes the
optimal move count for every board to `/output/<id>.out`, one number a line.

## How it works

- **Additive blank-aware pattern database** packed in `tables.txt` (LZMA +
  base64 text, under 1 MB): the tiles are split 4-5-5 (+ Manhattan for the
  lone tile 5) and each division is built by 0-1 BFS over the state
  `blank cell | positions of the division's tiles`, where a tile move costs 1
  and a blank move costs 0 — a relaxation, so each division is an admissible
  lower bound and their sum is too; the lone-tile group contributes plain
  Manhattan distance. Capturing the blank's cell is what keeps the bound
  tight on scrambled boards.
- The tables are unpacked once per run and every division value is maintained
  incrementally while the search moves a tile (small key arithmetic + one
  nibble lookup), so a node costs a handful of integer ops.
- **Search**: depth-first IDA* with a per-iteration transposition table keyed
  by a 60-bit exact state code (positions of tiles 1-15), duplicate pruning by
  smallest g, last-move reversal pruning, and a parity-adjusted starting bound
  (the 16-cell permutation parity fixes the answer parity), so every bound
  round is exact and the returned length is proven optimal.
- The solver never stops early: an answer is printed only after the round at
  the answer's bound finished, so every number is proven to be the fewest moves.

## Files

- `main.py` — entry program (Python 3.13, standard library only).
- `tables.txt` — precomputed pattern tables (text, base64+LZMA).
- `LICENSE` — MIT.

## Status

Solves every public example (ex1, ex2, p1–p5) with answers identical to the
reference outputs; the hardest practice board resolves in about a second of CPU.
