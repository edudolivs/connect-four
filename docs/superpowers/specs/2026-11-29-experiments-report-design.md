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
  `score` = the chosen child's estimated win rate for `player`, mapped linearly onto the heuristic's range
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

All numbers are in `docs/report/data/*.json` (Apple Silicon Mac, `macOS-27.2.1-arm64`, Python
3.13.7); the write-up is `docs/report/README.md`. Defaults as built: `search_cost` 20 positions,
seed 500; `depth_vs_time` 20 positions, seed 600; `depth_ladder` 40 games per pair, seed 700 + pair index;
`time_ladder` 80 games per budget, seed 800 + budget index (raised from 40, see below).

**MCTS.** A random rollout from the empty board averages ~21 plies, ~47 µs per iteration: ~2,150
iterations per 0.1 s, so `--iterations` defaults to 2000 (about 0.1 s per move). On the mid-game
positions it does 29–32k iterations per second; during games ~70k (late rollouts are short). With
2000 iterations it beat `random` 100–0 in 100 games at ~67 ms per move
(`python3 -m connect_four --red mcts --yellow random --games 100 --seed 1`).

Search cost (20 quiet mid-game positions, 8–14 moves in; averages per search):

| depth | minimax | alpha-beta unordered | alpha-beta ordered | deepening + table (the agent) | agent vs ordered |
|------:|--------:|---------------------:|-------------------:|------------------------------:|-----------------:|
| 4 | 2,607 · 41 ms | 679 · 10 ms | 386 · 5 ms | 325 · 4 ms | 1.2× |
| 5 | 17,344 · 276 ms | 2,939 · 42 ms | 1,506 · 20 ms | 933 · 12 ms | 1.6× |
| 6 | 113,852 · 1.8 s | 10,236 · 142 ms | 4,851 · 61 ms | 2,097 · 26 ms | 2.3× |
| 7 | — | 40,519 · 557 ms | 17,375 · 223 ms | 5,250 · 66 ms | 3.3× |
| 8 | — | — | 56,864 · 692 ms | 10,555 · 123 ms | 5.4× |

Alpha-beta vs. minimax: 6.8× / 11.5× / 23× at depth 4 / 5 / 6 (step 4: 8× / 13× / 33×). Ordering
alone: 1.8–2.3× (step 4: 2.1–4.3×). Agent vs. plain alpha-beta at depth 8: 5.4× (step 6: 11.8×).
Not a regression: the gains vary a lot between position sets. Minimax and the agent cost about the
same here as before (minimax 114k vs. step 4's 106k nodes at depth 6; the agent 10.6k vs. step 6's
8.7k at depth 8). Plain ordered alpha-beta is what moves, in opposite directions for the two gaps: at
depth 6 it needs more nodes here than in step 4 (4,851 vs. 3,182, so 23× instead of 33×), at depth 8
fewer than in step 6 (56,864 vs. 102,894, so 5.4× instead of 11.8×). Steps 4 and 6 themselves
disagree on plain alpha-beta by 2.5–3.5× (3,182 vs. 7,920 at depth 6, 29,634 vs. 102,894 at depth 8),
although step 6 says it used step 4's positions. The 20 positions here, certified quiet to depth 8,
are the more reliable measurement.

Depth vs. time (20 other positions, seed 600):

| time per move | alpha-beta depth | alpha-beta nodes | MCTS iterations | MCTS tree depth |
|--------------:|-----------------:|-----------------:|----------------:|----------------:|
| 0.05 s | 6.40 | 4,015 | 1,613 | 5.50 |
| 0.1 s | 7.20 | 8,170 | 3,169 | 6.30 |
| 0.2 s | 8.15 | 16,738 | 6,221 | 7.05 |
| 0.5 s | 9.60 | 41,789 | 15,024 | 8.35 |
| 1 s | 10.85 | 86,421 | 28,990 | 9.45 |

About one ply per doubling of time. MCTS does 2.5–3× fewer iterations than alpha-beta visits nodes,
and its tree is 0.9–1.4 plies shallower, but that is the deepest node of an uneven tree, not a
full-width depth. Positions are certified quiet to depth 8 only, so at 0.5–1 s alpha-beta can find a
deeper forced result and stop early, which lowers its average depth a little.

Depth ladder (round robin, 40 games per pair, 4 opening moves, 1,440 games; score against the field
= mean of the row):

| player | random | greedy | ab1 | ab2 | ab3 | ab4 | ab5 | ab6 | ab7 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| field score | 0.019 | 0.206 | 0.250 | 0.489 | 0.611 | 0.666 | 0.686 | 0.759 | 0.814 |
| ms per move | <0.01 | 0.06 | 0.13 | 0.41 | 1.4 | 3.2 | 8.4 | 17 | 39 |

Every extra ply raises the field score; against the next shallower depth the deeper agent scores
0.51–0.70 (each ±0.08 at 40 games). `greedy` ≈ `ab1` (0.525).

Time ladder, alpha-beta vs. MCTS at the same time per move (80 games per budget, 4 opening moves):

| time per move | alpha-beta W–D–L | score | ≈ std. error | alpha-beta depth | MCTS iterations |
|--------------:|-----------------:|------:|-------------:|-----------------:|----------------:|
| 0.05 s | 46–0–34 | 0.575 | ±0.055 | 6.6 | 3,402 |
| 0.1 s | 45–3–32 | 0.581 | ±0.054 | 7.4 | 7,147 |
| 0.2 s | 44–3–33 | 0.569 | ±0.054 | 8.3 | 13,395 |
| 0.5 s | 40–1–39 | 0.506 | ±0.056 | 9.4 | 34,748 |

**Reading.** Pruning, ordering and the table took a depth-6 search from 1.8 s (minimax) to 26 ms;
each extra ply buys strength steadily up to depth 7. Against MCTS, alpha-beta has a slight edge at
short budgets, not a decisive one: 1.3–1.5 standard errors per budget, 0.575 ± 0.031 pooled over the
three short budgets (135–6–99 in 240 games, ≈2.4 standard errors; that grouping was chosen after
seeing the data), tied at 0.5 s (0.506). Over all four budgets: 175–7–138 in 320 games, 0.558 ± 0.027
(≈2.1 standard errors).

**Run time.** Run 1 (all four experiments, `time_ladder` at 40 games) took 19 min 17 s. Run 2
(`depth_vs_time` and `time_ladder` at 80 games, alone on the machine) took 26 min 30 s, of which
`time_ladder` 25 min 13 s; `depth_vs_time` came out identical to run 1, so the overlap with other
work in run 1 did not matter. A full suite now takes about 34 min, a little over the ~30 min target,
almost all of it `time_ladder`.

## Found along the way

- The 40-game `time_ladder` was inconclusive (0.575 / 0.525 / 0.537 / 0.45, ±0.078), so its default
  went to 80 games (±0.056, commit `c7a2a6d`) and that experiment was rerun.
- `random` beat `ab7` once in 40 games: the opening (columns 2, 5, 1, 5, 0-based) left Red two
  adjacent pieces on the bottom row, and `random`'s first move made an open three. Four random moves
  can decide a game; playing each opening from both sides keeps batches fair.
- MCTS iterations per second during games are about twice the mid-game rate (rollouts near the end
  are short), so the `--iterations` default (measured on the empty board) means less than 0.1 s per
  move late in a game.
- The first charts labelled log time axes as `5×10⁻²`; they now show the budgets themselves (0,05,
  0,1, …), the MCTS iterations axis uses plain 1-2-5 ticks, and the time ladder's legend says the
  error bars are ±1 standard error.

**Calls made by Claude (open to correction):** `options_a`/`options_b` dicts instead of more
per-side parameters; plain UCT with C = √2 and random rollouts, no variant options; `mcts` outside
`SEARCH_KINDS`; JSON data and SVG figures committed under `docs/report/`; Pons' solver validation
left out of this step; `time_ladder` raised to 80 games for tighter error bars at ~34 min per full
suite; the MCTS result reported as a slight, not decisive, alpha-beta edge.
