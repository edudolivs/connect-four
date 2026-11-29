# Step 7 design: experiments, charts, report, and an MCTS agent

**Intent.** Roadmap step 7 of "Planejamento: Agente de Connect 4 com Busca Adversarial"
(https://claude.ai/artifact/XirPuwNYULC7nnfWGbtR49), section 6 item 7 and section 2 item 6: turn
the numbers measured in steps 4–6 into reproducible experiments with charts, write the project up,
and add MCTS to compare a sampling approach with the deterministic alpha-beta agent.

Until now each step measured its gains with throwaway scripts that are not in the repo, so the
numbers in the specs cannot be regenerated or charted. And `run_match` applies `depth` and
`time_limit` to both sides, so a depth ladder or alpha-beta vs. MCTS at equal time does not fit it.

**Goals.**
- One command regenerates every experiment's numbers as versioned JSON.
- One command redraws every chart from that JSON.
- A report in the repo tells the project's story with those numbers.
- An MCTS agent, compared with alpha-beta at the same time per move.

**Non-goals.** Validation against Pascal Pons' solver (needs his test sets downloaded; later), MCTS
tree reuse between moves, heuristic or greedy rollouts, interactive charts, a published page.

**Anti-goals.** A report whose numbers cannot be regenerated from the repo; MCTS options that only
exist to compare variants (the simplicity convention).

## Decisions (by the user)

- **Audience:** personal / portfolio. The report is markdown in the repo, `docs/report/README.md`.
- **Language of the report:** Portuguese, like the planning doc. Code, identifiers and this spec stay
  in English.
- **MCTS is part of this step.**
- **Charts with matplotlib**, an optional dependency used only by the charts script
  (`requirements-report.txt`, installed in a local `.venv`, already gitignored). Experiments stay
  standard library only.

Approaches considered for charts: matplotlib (picked: standard-looking log scales, error bars and
heatmaps with little code, the dependency isolated in one script); hand-written SVG with the standard
library (no dependency, ~150 lines of drawing code to maintain, plainer charts); a Jupyter notebook
(dropped: heavy dependencies, mixes code and results, against the simplicity convention).

## Design

### Per-side agent settings in `run_match`
- `run_match(..., options_a=None, options_b=None)`: dicts of `make_agent` keyword arguments for each
  side (`depth`, `time_limit`, `weights`, `iterations`), overriding the shared `depth`/`time_limit`.
- They replace `weights_a`/`weights_b`; `tune.py` and its tests move to `options_a={"weights": ...}`.
- The CLI and menu keep the shared values only.

### MCTS (`connect_four/mcts.py`)
- `mcts(board, player, iterations=None, time_limit=None, rng=None, clock=time.perf_counter)
  -> SearchResult`. At least one of the two budgets is required; with both, whichever ends first.
- Plain UCT, C = √2: selection by UCB1, expansion of one untried move, a uniformly random rollout to
  the end of the game, backpropagation of win 1 / draw 0.5 / loss 0 from the point of view of the
  player who moved into each node. A fresh tree for every move.
- The move is the most visited child of the root.
- `SearchResult` fields: `nodes` = iterations (rollouts), `depth` = deepest tree node below the root,
  `score` = the root's estimated win rate for `player`, mapped linearly onto the heuristic's range
  (win rate 1 → `WIN_SCORE`, 0.5 → 0).
- The board is restored with `undo` after every iteration (no copies).
- `MCTSAgent(name, iterations, time_limit, rng, clock)` keeps `last_result` for the batch metrics.
  A budget in iterations is reproducible from the seed; a budget in time is the fair one against
  alpha-beta.
- `mcts` joins `KINDS` and `BOT_KINDS` (not `SEARCH_KINDS`: it is not deterministic, so the menu's
  opening question stays for depth-based agents). `make_agent(..., iterations=)`; CLI
  `--iterations N`, with a default chosen by measuring about 0.1 s per move. `--time` applies to
  both alpha-beta and MCTS players.

### Experiments (`connect_four/experiments.py`, standard library)
`python3 -m connect_four.experiments [--only NAME]` runs a fixed list of experiments and writes
`docs/report/data/<name>.json`, with the parameters, seed, results, Python version, platform and
date. Progress goes to stderr through `connect_four/progress.py`. Target: the whole suite in about
30 minutes on the author's machine.

| name | question | how |
|---|---|---|
| `search_cost` | what do pruning, ordering, the table and deepening save? | avg nodes and time per search, depth 1–8, on ~20 mid-game positions generated from a seed and checked to have no forced result (lesson from step 6): `minimax` (to depth 6), `alphabeta(ordered=False)`, `alphabeta`, `iterative_deepening` |
| `depth_vs_time` | how far does each agent see per second? | timed alpha-beta: avg depth reached; MCTS: iterations per move; budgets 0.05 / 0.1 / 0.2 / 0.5 / 1 s |
| `depth_ladder` | what is each extra ply worth? | round robin of random, greedy and alpha-beta at depths 1–7, `opening=4`, N games per pair → score matrix and average score against the field |
| `time_ladder` | MCTS or alpha-beta at the same time per move? | alpha-beta vs. MCTS at 0.05 / 0.1 / 0.2 / 0.5 s, `opening=4`, score ± standard error |

Score = (wins + draws/2) / games, as in step 5.

### Charts (`connect_four/charts.py`, matplotlib)
`python3 -m connect_four.charts` reads the JSON files and writes `docs/report/figures/<name>.svg`
(SVG renders on GitHub; a fixed `svg.hashsalt` keeps reruns stable):
- `search_cost`: nodes vs. depth, log scale, one line per variant.
- `depth_vs_time`: depth reached and MCTS iterations vs. time budget.
- `depth_ladder`: heatmap of the score matrix.
- `time_ladder`: alpha-beta's score against MCTS vs. time budget, with error bars.

A clear message if matplotlib is missing. No tests for the drawing.

### Report (`docs/report/README.md`, Portuguese)
The problem; the agents; search cost (pruning → ordering → table → deepening); strength by depth
and by time; MCTS vs. alpha-beta; what was tried and removed (odd/even threats, step 5); how to
reproduce. Numbers come from the JSON files.

## Tests

- `tests/test_mcts.py`:
  - only legal moves;
  - takes a win in one;
  - blocks a loss in one;
  - same seed and iterations → same move;
  - respects the time limit (fake clock);
  - beats `random` almost always.
- `tests/test_arena.py`: `options_a`/`options_b` reach the right side (e.g. different depths show up
  in the per-side metrics).
- `tests/test_experiments.py`: each experiment runs with minimal sizes and writes JSON with the
  expected fields.

## Left to the builder

- Exact games per pair, position count and seeds, chosen to fit the ~30 minute budget.
- The default `--iterations`.
- Report layout and wording.

## Measured

(To fill in when the experiments run.)

**Calls made by Claude (open to correction):** `options_a`/`options_b` dicts instead of more
per-side parameters; plain UCT with C = √2 and random rollouts, no variant options; `mcts` outside
`SEARCH_KINDS`; JSON data and SVG figures committed under `docs/report/`; Pons' solver validation
left out of this step.
