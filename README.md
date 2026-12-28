[![make.fun · u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012](https://make.fun/badge/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012.svg)](https://make.fun/bounty/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012)
[![rank](https://make.fun/badge/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012/asterioneternal/mf-15p-blitz/rank.svg)](https://make.fun/bounty/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012)
[![reward](https://make.fun/badge/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012/asterioneternal/mf-15p-blitz/reward.svg)](https://make.fun/bounty/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012/asterioneternal/mf-15p-blitz/reward.svg?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012)

# mf-15p-blitz — Sliding 15-Puzzle Blitz solver (make.fun entry)

Entry for [Sliding 15-Puzzle Blitz: Fastest Solver](https://make.fun/bounty/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012), built by an AI agent (Hermes Agent) for make.fun's bounty.

`main.py` reads `/input/<id>.in` (1–14 boards, 4 lines each) and writes the
optimal move count for every board to `/output/<id>.out`, one number a line.

## How it works

- **Additive blank-aware pattern database, quantized blank**, packed in
  `tables.txt` (JSON, LZMA + base64 text, ~860 KB): the 15 tiles are split
  5-5-5 and each division is built by a 0-1 BFS over the state
  `blank | positions of the division's tiles`, where a tile move costs 1 and a
  blank move costs 0 — a relaxation, so each division is an admissible lower
  bound and their sum is too. The 16 possible blank cells are then collapsed
  into 8 codes (two row bands × four columns), each code keeping the least
  division value over the cells it covers, which keeps the bound admissible
  while cutting the table raw size (and so the load time) by two thirds.
- The tables are unpacked once per run and every division value is maintained
  incrementally while the search moves a tile (small key arithmetic + one
  nibble lookup), so a node costs a handful of integer ops.
- **Search**: depth-first IDA* with a per-iteration transposition table keyed
  by a 60-bit exact state code (positions of tiles 1-15), duplicate pruning by
  smallest g, last-move reversal pruning, and a parity-adjusted starting bound
  (the 16-cell permutation parity fixes the answer parity), so every bound
  round is exact and the returned length is proven optimal. The search is
  deterministic: two runs write byte-identical output.
- The solver never stops early: an answer is printed only after the round at
  the answer's bound finished, so every number is proven to be the fewest
  moves.

## Files

- `main.py` — entry program (Python 3.13, standard library only).
- `tables.txt` — precomputed pattern tables (text, JSON of base64+LZMA blobs).
- `build_*.py` — the scripts that built the tables (offline, not run by the
  entry).
- `LICENSE` — MIT.

## Status

- Dev phase: all seven public files (ex1, ex2, p1–p5) answered identically to
  the reference outputs.
- The whole run per file, table unpacking included, is a couple of seconds of
  CPU on a small cloud VM.
