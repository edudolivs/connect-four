# Step 7 design: experiments, charts, and report

**Intent.** Roadmap step 7 of "Planejamento: Agente de Connect 4 com Busca Adversarial"
(https://claude.ai/artifact/XirPuwNYULC7nnfWGbtR49), section 6 item 7: turn the numbers measured
in steps 4–6 into reproducible experiments with charts, and write the project up.

Until now each step measured its gains with throwaway scripts that are not in the repo, so the
numbers in the specs cannot be regenerated or charted. And `run_match` applies `depth` and
`time_limit` to both sides, so a depth ladder does not fit it.

**Goals.**
- One command regenerates every experiment's numbers as versioned JSON.
- One command redraws every chart from that JSON.
- A report in the repo tells the project's story with those numbers.

**Non-goals.** Validation against Pascal Pons' solver (needs his test sets downloaded; later),
interactive charts, a published page.

**Anti-goals.** A report whose numbers cannot be regenerated from the repo; options that only exist
to compare variants (the simplicity convention).

## Decisions (by the user)

- **Audience:** personal / portfolio. The report is markdown in the repo, `docs/report/README.md`.
- **Language of the report:** Portuguese, like the planning doc. Code, identifiers and this spec stay
  in English.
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
  side (`depth`, `time_limit`, `weights`), overriding the shared `depth`/`time_limit`.
- They replace `weights_a`/`weights_b`; `tune.py` and its tests move to `options_a={"weights": ...}`.
- The CLI and menu keep the shared values only.

### Experiments (`connect_four/experiments.py`, standard library)
`python3 -m connect_four.experiments [--only NAME]` runs a fixed list of experiments and writes
`docs/report/data/<name>.json`, with the parameters, seed, results, Python version, platform and
date. Progress goes to stderr through `connect_four/progress.py`. Target: the whole suite in at most
about 30 minutes on the author's machine.

| name | question | how |
|---|---|---|
| `search_cost` | what do pruning, ordering, the table and deepening save? | avg nodes and time per search, depth 1–8, on ~20 mid-game positions generated from a seed and checked to have no forced result (lesson from step 6): `minimax` (to depth 6), `alphabeta(ordered=False)`, `alphabeta`, `iterative_deepening` |
| `depth_vs_time` | how far does alpha-beta see per second? | timed alpha-beta: avg depth reached and nodes; budgets 0.05 / 0.1 / 0.2 / 0.5 / 1 s |
| `depth_ladder` | what is each extra ply worth? | round robin of random, greedy and alpha-beta at depths 1–7, `opening=4`, N games per pair → score matrix and average score against the field |

Score = (wins + draws/2) / games, as in step 5.

### Charts (`connect_four/charts.py`, matplotlib)
`python3 -m connect_four.charts` reads the JSON files and writes `docs/report/figures/<name>.svg`
(SVG renders on GitHub; a fixed `svg.hashsalt` keeps reruns stable):
- `search_cost`: nodes vs. depth, log scale, one line per variant.
- `depth_vs_time`: alpha-beta's depth reached vs. time budget.
- `depth_ladder`: heatmap of the score matrix.

A clear message if matplotlib is missing. No tests for the drawing.

### Report (`docs/report/README.md`, Portuguese)
The problem; the agents; search cost (pruning → ordering → table → deepening); strength by depth;
depth by time; what was tried and removed (odd/even threats, step 5); how to
reproduce. Numbers come from the JSON files.

## Tests

- `tests/test_arena.py`: `options_a`/`options_b` reach the right side (e.g. different depths show up
  in the per-side metrics).
- `tests/test_experiments.py`: each experiment runs with minimal sizes and writes JSON with the
  expected fields.

## Left to the builder

- Exact games per pair, position count and seeds, chosen to fit the ~30 minute budget.
- Report layout and wording.

## Measured

All numbers are in `docs/report/data/*.json` (Apple Silicon Mac, `macOS-27.2.1-arm64`, Python
3.13.7); the write-up is `docs/report/README.md`. Defaults as built: `search_cost` 20 positions,
seed 500; `depth_vs_time` 20 positions, seed 600; `depth_ladder` 40 games per pair, seed 700 + pair index.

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

| time per move | alpha-beta depth | alpha-beta nodes |
|--------------:|-----------------:|-----------------:|
| 0.05 s | 6.40 | 4,015 |
| 0.1 s | 7.20 | 8,170 |
| 0.2 s | 8.15 | 16,738 |
| 0.5 s | 9.60 | 41,789 |
| 1 s | 10.85 | 86,421 |

About one ply per doubling of time. Positions are certified quiet to depth 8 only, so at 0.5–1 s alpha-beta can find a
deeper forced result and stop early, which lowers its average depth a little.

Depth ladder (round robin, 40 games per pair, 4 opening moves, 1,440 games; score against the field
= mean of the row):

| player | random | greedy | ab1 | ab2 | ab3 | ab4 | ab5 | ab6 | ab7 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| field score | 0.019 | 0.206 | 0.250 | 0.489 | 0.611 | 0.666 | 0.686 | 0.759 | 0.814 |
| ms per move | <0.01 | 0.06 | 0.13 | 0.41 | 1.4 | 3.2 | 8.4 | 17 | 39 |

Every extra ply raises the field score; against the next shallower depth the deeper agent scores
0.51–0.70 (each ±0.08 at 40 games). `greedy` ≈ `ab1` (0.525).

**Reading.** Pruning, ordering and the table took a depth-6 search from 1.8 s (minimax) to 26 ms;
each extra ply buys strength steadily up to depth 7; with 1 s per move the agent sees almost 11
plies ahead.

**Run time.** A full suite takes about 9 min, within the ~30 min target.

## Found along the way

- `random` beat `ab7` once in 40 games: the opening (columns 2, 5, 1, 5, 0-based) left Red two
  adjacent pieces on the bottom row, and `random`'s first move made an open three. Four random moves
  can decide a game; playing each opening from both sides keeps batches fair.
- The first charts labelled log time axes as `5×10⁻²`; they now show the budgets themselves (0,05,
  0,1, …).

**Calls made by Claude (open to correction):** `options_a`/`options_b` dicts instead of more
per-side parameters; JSON data and SVG figures committed under `docs/report/`; Pons' solver
validation left out of this step.
