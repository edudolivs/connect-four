# Step 7: Experiments, Charts and Report — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Reproducible experiments (JSON), charts (SVG) and a Portuguese report for the Connect Four agents.

**Architecture:** `run_match` gains per-side `make_agent` options, so one batch can pit different depths, time limits or weights. `experiments.py` (stdlib) runs a fixed list of experiments into `docs/report/data/*.json`; `charts.py` (matplotlib) turns them into `docs/report/figures/*.svg` for `docs/report/README.md`.

**Tech Stack:** Python 3.10+, standard library, `unittest`; matplotlib only in `charts.py`.

**Spec:** `docs/superpowers/specs/2026-11-29-experiments-report-design.md`

## Global Constraints

- Python 3.10+, standard library only, except `connect_four/charts.py` (matplotlib, listed in `requirements-report.txt`, installed in the gitignored `.venv`).
- Code, identifiers, docstrings, spec in English; `docs/report/README.md` in Portuguese.
- Tests with stdlib `unittest` under `tests/`; run with `python3 -m unittest -v`.
- Simplicity: no options that only exist to compare variants.
- Score = (wins + draws/2) / games.
- Columns are 0–6 internally.

## Review Focus

- A misspelled key in `options_a`/`options_b` raises `TypeError` instead of being silently ignored (Task 1).
- `python3 -m connect_four.experiments --only nope` exits with an argparse error naming the valid experiments (Task 2).
- `python3 -m connect_four.charts` with some JSON files missing draws the others and names the missing ones; without matplotlib it prints how to install it and exits 1 (Task 4).

---

### Task 1: Per-side agent options in `run_match`

**Files:**
- Modify: `connect_four/arena.py` (`run_match`)
- Modify: `connect_four/tune.py` (`tune`, the `match_fn` call)
- Modify: `connect_four/progress.py` (docstring of `run_match_with_progress` mentions `weights_a`)
- Test: `tests/test_arena.py`, `tests/test_tune.py`

**Interfaces:**
- Produces: `run_match(kind_a, kind_b, games, seed=None, depth=DEFAULT_DEPTH, on_game=None, clock=time.perf_counter, opening=0, time_limit=None, options_a: dict | None = None, options_b: dict | None = None) -> MatchResult`. Each side's agent is `make_agent(kind, rng=rng, **{"depth": depth, "time_limit": time_limit, **(options or {})})`. `weights_a`/`weights_b` are removed.

- [ ] **Step 1: Rewrite `test_weights_follow_their_side` to use options, and add two tests**

```python
def test_weights_follow_their_side(self):
    other = Weights(center=0, two=6)
    one = run_match("alphabeta", "alphabeta", 2, seed=1, depth=2, options_a={"weights": other})
    two = run_match("alphabeta", "alphabeta", 2, seed=1, depth=2, options_b={"weights": other})
    self.assertEqual(one.stats[0], two.stats[1])
    self.assertEqual(one.stats[1], two.stats[0])

def test_depth_follows_its_side(self):
    result = run_match("alphabeta", "alphabeta", 2, seed=1, depth=1, opening=4, options_b={"depth": 3})
    self.assertEqual(result.metrics[0].avg_depth, 1.0)
    self.assertGreater(result.metrics[1].avg_depth, 1.0)

def test_unknown_option_is_an_error(self):
    with self.assertRaises(TypeError):
        run_match("alphabeta", "random", 2, seed=1, options_a={"dept": 3})
```

In `tests/test_tune.py`, `fake_match` reads `options["options_a"]["weights"]` and `options["options_b"]["weights"]` instead of `weights_a`/`weights_b`.

- [ ] **Step 2: Run** `python3 -m unittest tests.test_arena tests.test_tune -v` — expect FAIL (unexpected keyword `options_a`).

- [ ] **Step 3: Implement** the new `run_match` signature above; update the docstring (options override the shared `depth`/`time_limit`). In `tune.py` pass `options_a={"weights": candidate}, options_b={"weights": champion}`. Update the `progress.py` docstring example to `options_a`.

- [ ] **Step 4: Run** `python3 -m unittest -v` — expect all PASS.

- [ ] **Step 5: Commit** `git commit -am "Per-side agent options in run_match"` (plus the spec, if not committed yet: `git add docs/superpowers`).

---

### Task 2: Search-level experiments (`connect_four/experiments.py`)

**Files:**
- Create: `connect_four/experiments.py`
- Test: `tests/test_experiments.py`

**Interfaces:**
- Consumes: `random_opening` (`arena.py`); `minimax`, `alphabeta`, `iterative_deepening`, `WIN_SCORE` (`search.py`); `ProgressBar` (`progress.py`).
- Produces:
  - `mid_game_positions(count: int, seed: int, plies: tuple[int, int] = (8, 14), check_depth: int = 8) -> list[tuple[int, ...]]`. Random openings of a random length in `plies`. A position is rejected when `iterative_deepening(..., max_depth=check_depth)` finds `abs(score) >= WIN_SCORE`.
  - `search_cost(positions=20, max_depth=8, minimax_max_depth=6, unordered_max_depth=7, seed=500) -> dict`. Its `results` is a list of rows `{"variant", "depth", "avg_nodes", "avg_ms"}`, with variants `"minimax"`, `"alphabeta_unordered"`, `"alphabeta"`, `"deepening"`.
  - `depth_vs_time(positions=20, budgets=(0.05, 0.1, 0.2, 0.5, 1.0), seed=600) -> dict`. Its `results` is a list of rows `{"agent": "alphabeta", "budget", "avg_depth", "avg_nodes"}` (timed iterative deepening).
  - `EXPERIMENTS: dict[str, Callable[[], dict]]`, in run order.
  - `save(name: str, data: dict, out_dir: Path) -> Path` writes `out_dir/<name>.json` (indent 2) after adding a `meta` block: `{"name", "date" (ISO, seconds), "python", "platform"}`.
  - `main(argv: list[str] | None = None) -> int` with `--only NAME` (repeatable, `choices` = `EXPERIMENTS` keys) and `--out DIR` (default `docs/report/data`).
  - Every experiment returns `{"params": {...}, "results": ...}`; `params` holds every argument, the seed included.

- [ ] **Step 1: Write tests**
  - `test_positions_are_quiet_and_reproducible`: `mid_game_positions(3, seed=1, check_depth=4)` twice → equal; each has 8–14 moves and no forced result at depth 4.
  - `test_search_cost_rows`: `search_cost(positions=2, max_depth=3, minimax_max_depth=2, unordered_max_depth=3, seed=1)` has a row for every variant/depth (minimax only to 2).
    - Alphabeta never visits more nodes than minimax at the same depth.
  - `test_depth_vs_time_rows`: `depth_vs_time(positions=1, budgets=(0.01,), seed=1)` → one row, `avg_depth ≥ 1`, `avg_nodes ≥ 1`.
  - `test_save_adds_meta`: `save("x", {"params": {}, "results": []}, tmpdir)` → the file's JSON has `meta.name == "x"` and the original keys.
  - `test_only_rejects_unknown_names`: `main(["--only", "nope"])` raises `SystemExit`.

- [ ] **Step 2: Run** `python3 -m unittest tests.test_experiments -v` — expect FAIL.

- [ ] **Step 3: Implement** the interfaces above.
  - Times: `time.perf_counter` around each search call.
  - `search_cost` measures each search from the position's side to move. `alphabeta_unordered` is `alphabeta(..., ordered=False)`; `deepening` is `iterative_deepening(board, player, max_depth=d)`.
  - Progress: one `ProgressBar` per experiment, over positions × variants or positions × budgets.

- [ ] **Step 4: Run** `python3 -m unittest -v` — expect PASS.

- [ ] **Step 5: Commit** `git add connect_four/experiments.py tests/test_experiments.py && git commit -m "Add search-cost and depth-vs-time experiments"`

---

### Task 3: Match-level experiment (depth ladder)

**Files:**
- Modify: `connect_four/experiments.py`
- Test: `tests/test_experiments.py`

**Interfaces:**
- Consumes: `run_match(..., options_a=, options_b=)` (Task 1).
- Produces:
  - `score_and_error(counts: Counter) -> tuple[float, float]`: the score, and the standard error of the per-game outcomes (1 / 0.5 / 0), i.e. `sqrt(variance / n)`.
  - `depth_ladder(games_per_pair=40, max_depth=7, opening=4, seed=700) -> dict`. Its `results` is `{"players": [...], "score": [[...]], "field_score": [...], "avg_ms": [...], "avg_nodes": [...]}`.
    - Players: `"random"`, `"greedy"`, `"ab1"` … `f"ab{max_depth}"`.
    - `score[i][j]` is i's score against j (`None` on the diagonal); `field_score[i]` is the mean over j ≠ i.
    - `avg_ms` and `avg_nodes` are per move over all of a player's matches (`None` nodes for random/greedy).
  - It is added to `EXPERIMENTS` after Task 2's.

- [ ] **Step 1: Write tests**
  - `test_score_and_error`: `Counter(wins=1, losses=1)` → `(0.5, 0.5 / sqrt(2))` (outcomes 1 and 0: variance 0.25, n = 2);
    - `Counter(wins=3)` → `(1.0, 0.0)`.
  - `test_depth_ladder_shape`: `depth_ladder(games_per_pair=2, max_depth=2, opening=2, seed=1)`:
    - 4 players;
    - `score[i][j] + score[j][i] == 1` for i ≠ j;
    - diagonal `None`.

- [ ] **Step 2: Run** `python3 -m unittest tests.test_experiments -v` — expect FAIL.

- [ ] **Step 3: Implement** the interfaces above.
  - Ladder entries are `(label, kind, options)`: `("ab3", "alphabeta", {"depth": 3})`.
  - Each pair runs one `run_match` with its own seed (`seed + pair index`).
  - Show progress with `run_match(..., on_game=...)` feeding a `ProgressBar` over the total games.

- [ ] **Step 4: Run** `python3 -m unittest -v` — expect PASS.

- [ ] **Step 5: Time the suite.**
  - Run `time python3 -m connect_four.experiments --out "$SCRATCH"` (scratch dir).
  - If it takes much over 30 minutes, lower the `games_per_pair` default (keep ≥ 30 per pair) and note the change.
  - Keep stderr visible (step 5 lesson).

- [ ] **Step 6: Commit** `git commit -am "Add the depth ladder experiment"`

---

### Task 4: Charts (`connect_four/charts.py`)

**Files:**
- Create: `connect_four/charts.py`, `requirements-report.txt` (one line: `matplotlib>=3.8`)

**Interfaces:**
- Consumes: the JSON shapes produced in Tasks 2–3.
- Produces:
  - `CHARTS: dict[str, Callable[[dict, Path], None]]`, one function per experiment name, each writing `<out>/<name>.svg`.
  - `main(argv=None) -> int` with `--data DIR` (default `docs/report/data`) and `--out DIR` (default `docs/report/figures`).

- [ ] **Step 1: Set up the environment.** Run `python3 -m venv .venv && .venv/bin/pip install -r requirements-report.txt`.

- [ ] **Step 2: Implement.**
  - Import matplotlib inside `main`. If it is missing, print `matplotlib is needed for charts: python3 -m venv .venv && .venv/bin/pip install -r requirements-report.txt` to stderr and return 1.
  - Setup: `matplotlib.use("Agg")`, `rcParams["svg.hashsalt"] = "connect-four"`, `savefig(..., metadata={"Date": None})` (stable reruns).
  - A missing JSON is skipped with a line naming it; return 0 if at least one chart was drawn.
  - The charts, with Portuguese axis labels and titles (they appear in the report):
    - `search_cost`: avg nodes vs. depth, log y, one line per variant;
    - `depth_vs_time`: alpha-beta depth vs. budget, log x;
    - `depth_ladder`: score heatmap with values in the cells, players on both axes;

- [ ] **Step 3: Verify.** Generate small data with `python3 -m connect_four.experiments --only search_cost --out "$SCRATCH/data"`, then run `.venv/bin/python -m connect_four.charts --data "$SCRATCH/data" --out "$SCRATCH/fig"`. Expect `search_cost.svg`, plus two "missing" lines.

- [ ] **Step 4: Run** `python3 -m connect_four.charts` with the system Python (no matplotlib). Expect the install hint and exit code 1.

- [ ] **Step 5: Commit** `git add connect_four/charts.py requirements-report.txt && git commit -m "Add matplotlib charts for the experiments"`

---

### Task 5: Run everything, write the report, update docs

**Files:**
- Create: `docs/report/README.md`, `docs/report/data/*.json`, `docs/report/figures/*.svg`
- Modify: `docs/superpowers/specs/2026-11-29-experiments-report-design.md` ("Measured"), `CLAUDE.md`

- [ ] **Step 1: Run** `python3 -m connect_four.experiments 2> docs/report/data/run.log`, then `.venv/bin/python -m connect_four.charts`. Expect 3 JSON + 3 SVG files. Delete `run.log` if clean, or keep it out of the commit.

- [ ] **Step 2: Sanity-check against earlier specs.**
  - `search_cost` deepening vs. plain alpha-beta at depth 8 should be ~10× (step 6: 11.8×).
  - Alpha-beta vs. minimax at depth 6 should be ~30× (step 4: 33×).
  - A large mismatch is a bug to investigate before writing.

- [ ] **Step 3: Write `docs/report/README.md` in Portuguese.**
  - Sections: Problema; Agentes; Custo da busca (poda → ordenação → tabela → aprofundamento); Força por profundidade; Profundidade por tempo; O que foi tentado e removido (ameaças ímpar/par, step 5 spec); Como reproduzir (the two commands).
  - Embed each figure with a relative link (`figures/search_cost.svg`).
  - Quote numbers from the JSON, with seeds and game counts.

- [ ] **Step 4: Fill "Measured" in the spec.** Include headline numbers, suite run time, and any default changed in Task 3.

- [ ] **Step 5: Update `CLAUDE.md`.**
  - Roadmap step 7 done, with the headline result.
  - Commands: `python3 -m connect_four.experiments`, `.venv/bin/python -m connect_four.charts`.
  - Architecture: `run_match(options_a=, options_b=)` replacing `weights_a/b`.
  - Remove the "timed-vs-fixed comparisons need per-side limits" caveat.

- [ ] **Step 6: Final check.** Run `python3 -m unittest -v` (all pass), then open `docs/report/README.md` in a markdown preview and confirm all three figures render.

- [ ] **Step 7: Commit** `git add docs CLAUDE.md && git commit -m "Step 7 report: experiments data, charts and write-up"`
