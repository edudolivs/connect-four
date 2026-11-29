# Connect Four — adversarial search agent

Personal project: build a Connect Four agent using adversarial search, starting from a playable
terminal game and layering search techniques on top. The full plan lives in the doc
"Planejamento: Agente de Connect 4 com Busca Adversarial":
https://claude.ai/artifact/XirPuwNYULC7nnfWGbtR49 (read it through the Claude Docs connector).

## Commands

```bash
python3 -m connect_four                                   # menu: play/watch a game or run a batch
python3 -m connect_four --red human --yellow greedy       # single game, skips the menu
python3 -m connect_four --red human --yellow alphabeta --time 1  # play against the search agent (1 s/move)
python3 -m connect_four --red greedy --yellow random --games 1000 --seed 42   # batch of bot games
python3 -m connect_four --red alphabeta --yellow minimax --games 10 --depth 5  # compare search cost
python3 -m connect_four --red alphabeta --yellow alphabeta --games 200 --opening 4  # varied games
python3 -m connect_four --red alphabeta --yellow greedy --games 20 --time 0.2 --opening 4  # timed search
python3 -m connect_four --red mcts --yellow alphabeta --games 20 --time 0.1 --opening 4  # MCTS vs alpha-beta
python3 -m connect_four.tune --depth 4 --games 200 --opening 4 --seed 1000    # tune Weights
python3 -m connect_four.experiments                       # regenerate docs/report/data (~34 min; --only NAME)
.venv/bin/python -m connect_four.charts                   # redraw docs/report/figures (needs requirements-report.txt)
NO_COLOR=1 python3 -m connect_four                        # without ANSI colors
python3 -m unittest -v                                    # run the test suite
```

Agent kinds: `human`, `random`, `greedy`, `minimax`, `alphabeta`, `mcts` (`--depth` sets the search
depth in plies for both search agents, default 4; `--time S` makes alphabeta use iterative deepening
for S seconds per move, with `--depth` then an optional cap; `mcts` runs `--iterations N` rollouts
per move (default 2000, ≤0.1 s per move) or, with `--time`, until time is up (`--iterations` then an
optional cap); `--delay` sets the pause between bot moves when watching). Batches alternate who
plays Red, print wins/draws/losses per side plus avg/max time, avg search nodes and avg depth per
move, and always report the seed so a run can be reproduced (not with `--time`: the depth reached
depends on machine speed).
Fixed-depth search agents are deterministic: without `--opening N` a batch between two of them
repeats the same two games. With it, each pair of games starts from the same N random moves, once per side
(even `--games`; at most 41 moves).
While a batch runs, a progress bar with ETA and running score is drawn on stderr
(only when it is a terminal; `connect_four/progress.py`, fed by `run_match(..., on_game=...)`).

## Roadmap (doc section 6)

1. Board, rules, human vs. human — done (colored CLI game)
2. Random and greedy agents — done, plus start menu and batch matches (start of the Arena)
3. Minimax with fixed depth — done
4. Alpha-beta pruning and move ordering (center columns first) — done, plus per-move time/node
   metrics in batches (8× fewer nodes than minimax at depth 4, 33× at depth 6, on mid-game positions)
5. Refined heuristic — done: odd/even row threats tried and removed (score 0.50 / 0.53 / 0.55 vs the
   plain heuristic at depth 4 / 5 / 6, not significant, more nodes); kept random openings in
   batches (`--opening`) and `tune.py`. See `docs/superpowers/specs/2026-11-29-heuristic-design.md`
6. Iterative deepening (time limit) and transposition table — done: exact bit key, table reused at the
   same remaining depth only (scores still equal minimax's), `--time` for alphabeta. Deepening plus
   the table visits 12× fewer nodes than plain alpha-beta at depth 8; 1 s per move reaches depth 9.2
   on average; 0.2 s per move beats depth 5 by 0.745. See
   `docs/superpowers/specs/2026-11-29-iterative-deepening-design.md`
7. Experiments, charts, report, and MCTS — done: `docs/report/README.md` (Portuguese) from versioned
   JSON. Each extra ply raises alpha-beta's score against the field (depth 7: 0.81); against MCTS at
   equal time alpha-beta has a slight, not decisive edge (0.558 ± 0.027 over 0.05–0.5 s, ≈2.1 std.
   errors; tied at 0.5 s, 0.506). See `docs/superpowers/specs/2026-11-29-experiments-report-design.md`
8. Optional: validate the search against Pascal Pons' solver test positions.

## Architecture (doc section 4)

Keep responsibilities separate so algorithms can be swapped:

- `Board` / State (`connect_four/board.py`): representation, legal moves, play/undo, win check.
  Pure logic, **no I/O**. Plain 6×7 grid, plus one bit per cell for each player (updated on
  play/undo) behind `key()`, the exact position key used by the transposition table.
- `Evaluator` (`connect_four/evaluate.py`): heuristic for non-terminal states — 4-cell windows with 2–3 own
  pieces, center-column bonus, opponent threat penalty. **Keep weights as parameters** (`Weights`);
  tune them with `connect_four/tune.py`. Odd/even row threats were tried in step 5 and removed
  (no significant gain, more nodes; see `docs/superpowers/specs/2026-11-29-heuristic-design.md`).
- `Search` (`connect_four/search.py`): `minimax(board, depth, player, evaluate_fn)`,
  `alphabeta(..., ordered=True, table=None, stop=None)` and `iterative_deepening(board, player,
  time_limit=None, max_depth=None, evaluate_fn, clock)` → `SearchResult(move, score, nodes, depth)`.
  Alpha-beta must return the same score as minimax (tested on random positions); without a table it
  also returns the same move, with one it may break ties differently. `ordered=False` tries columns
  left to right, to measure the ordering gain. The table (`dict` by `Board.key()`) reuses a score
  only at the same remaining depth, and its best move from any depth is tried first. `stop()` raises
  `SearchTimeout`; iterative deepening keeps the last completed depth (depth 1 always completes).
- MCTS (`connect_four/mcts.py`): `mcts(board, player, iterations=None, time_limit=None, rng, clock)`
  → `SearchResult` (nodes = iterations, depth = deepest tree node, not comparable to alpha-beta's).
  Plain UCT, C = √2, uniformly random rollouts, fresh tree per move; no variant options.
- `Agent` (`connect_four/agents.py`): single interface `choose_move(board) -> int` (the doc's
  `escolher_jogada(estado)`) plus `name` and `is_human`. Reference agents: `HumanAgent`,
  `RandomAgent`, `GreedyAgent` (win → block → avoid giving the opponent a win on top → random),
  `MinimaxAgent(depth, weights)` (keeps `last_result` for metrics) and `AlphaBetaAgent(depth,
  weights, time_limit=None)` (subclass: iterative deepening with a fresh table per move, up to
  `depth`, or until `time_limit` with `depth` as an optional cap; deepening is cheaper than one
  search at the final depth because each pass orders the next), and `MCTSAgent(iterations,
  time_limit)` (UCT from `mcts.py`, keeps `last_result`; default 2000 iterations, no cap when only
  a time limit is given).
  Bots take a `random.Random` for reproducibility; build them with `make_agent(kind, ..., weights=,
  time_limit=, iterations=)` (`depth=None` means 4, or no cap for a timed alphabeta).
  New agents: add a class and register its kind in `KINDS`/`BOT_KINDS` and `make_agent`.
- `Game` (`connect_four/game.py`): `run_game(red, yellow, on_move, opening)` (no I/O, used by
  batches/search experiments) and `play_game` (on-screen wrapper).
- `Arena` (`connect_four/arena.py`): `run_match(kind_a, kind_b, games, seed, depth, opening=,
  options_a=, options_b=, time_limit=)` → `MatchResult` with outcomes, the openings used, and
  per-player `MoveMetrics` (moves, avg/max seconds, avg nodes, avg depth; agents are wrapped to time
  `choose_move` and read `last_result`). `format_result` prints the table.
  Extend here for tournaments (doc section 5).
- Experiments (`connect_four/experiments.py`, stdlib): `search_cost`, `depth_vs_time`,
  `depth_ladder`, `time_ladder` → `docs/report/data/<name>.json` (params, seed, machine).
  `connect_four/charts.py` (the only matplotlib user) draws `docs/report/figures/<name>.svg`.
- Menu/CLI (`connect_four/menu.py`, `connect_four/__main__.py`): menu with no args, argparse flags otherwise.
- Rendering (`connect_four/render.py`): ANSI-colored board text, kept out of `Board`.

## Rules of the game model

- Columns are 0–6 internally; humans see and type 1–7.
- Utility for search: +win / −loss / 0 draw (use large values like ±1000 to combine with the heuristic).
- `Board.legal_moves()` returns columns center-first so search gets move ordering for free.

## Conventions

- **Simplicity is a requirement.** Measure new features; remove the ones without a clear, significant
  gain (step 5's threat heuristic was dropped this way) and avoid options that only exist to
  compare variants.
- Python 3.10+, standard library only unless a dependency is clearly worth it.
- Code and identifiers in English (the planning doc is in Portuguese).
- Tests with stdlib `unittest` under `tests/`. Cover win detection in all four directions,
  full columns, and draws; add tests for every new agent/search feature.
- Validate search correctness against known positions — Connect Four is solved (first player wins
  by playing the center); Pascal Pons' public solver is a good reference.
- Metrics (doc section 5): win rate, nodes expanded, time per move, depth reached, gains from
  pruning and the transposition table. Batches report the per-move ones; record measured gains
  in the step's spec. Use `--opening` for win rates between search agents.
- Design docs go in `docs/superpowers/specs/`.
