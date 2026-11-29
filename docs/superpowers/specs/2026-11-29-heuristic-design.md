# Step 5 design: refined heuristic (odd/even row threats) — tried, measured, removed

**Intent.** Roadmap step 5 of "Planejamento: Agente de Connect 4 com Busca Adversarial"
(https://claude.ai/artifact/XirPuwNYULC7nnfWGbtR49), section 3: add odd/even row threats to the
heuristic and tune `Weights` with experiments rather than by hand.

**Outcome.** The threat heuristic was built, tuned and measured against the step 3 heuristic. It
was not significantly better (table below) and cost more nodes per move, so it was **removed** to
keep the code simple. What stays: random openings in batches (`--opening N`) and the tuning script
(`python3 -m connect_four.tune`), both useful beyond this heuristic. `evaluate.py` is unchanged
from step 4.

## What stays

- **Random openings.** `run_match(..., opening=N)`: each pair of games (2k, 2k+1) starts from the
  same N random moves, once per side (with an even number of games). Fair, reproducible from the seed (openings use their own RNG,
  `"opening-{seed}"`, so random/greedy moves are unchanged), and the agents stay deterministic.
  Without it, two search agents replay the same two games. `--opening N` on the CLI (batches only),
  a menu question for batches with a search agent. `MatchResult.openings` records them.
- **Tuning.** `run_match(..., weights_a, weights_b)` lets each side use its own
  weights. `connect_four/tune.py` runs a coordinate search: for each weight, nearby values (±1 below
  4, else ×0.5 and ×1.5) play alpha-beta against the champion; a candidate scoring > 0.55 is
  adopted, where score = (wins + draws/2) / games. Each trial has its own seed (fresh openings).
  Rounds repeat until one changes nothing.

## What was tried (removed)

- **Threat**: empty cell completing a window with 3 pieces of one player, not playable yet
  (`row > height(col)`), dropped if the opponent has a lower threat in the same column.
- **Parity**: Red (first player) tends to get odd rows (1/3/5 from the bottom), Yellow even ones;
  separate weights for own/opponent threats on good/bad rows.
  Starting weights: good 12, bad 4, opponent good 15, opponent bad 4.
- Search agents had to name their heuristic (`--red-heuristic`/`--yellow-heuristic`, a menu
  question), so `refined` and `baseline` could play each other.
- Detection ran inside the existing window pass, so the evaluation itself was no slower (~17 µs).

## Measured

Tuning (depth 4, 200 games per trial, 4 opening moves, seed 1000): no candidate cleared 0.55, so
the starting weights stood. Best neighbours: `two` 2→3 (0.535), `good_threat` 12→18 (0.527).
Clearly worse: `two` 2→1 (0.435), `opp_three` 4→6 (0.443).

Validation, threats vs. step 3 heuristic, alpha-beta, 4 random opening moves, seed 2000:

| depth | games | threats W–D–L | score | ≈ std. error | nodes per move (threats / plain) | time per move |
|------:|------:|--------------:|------:|-------------:|---------------------------------:|--------------:|
| 4 | 400 | 191–21–188 | 0.504 | ±0.025 | 278 / 247 | 3.6 / 3.0 ms |
| 5 | 400 | 206–9–185 | 0.526 | ±0.025 | 1,057 / 891 | 14 / 11 ms |
| 6 | 200 | 104–12–84 | 0.550 | ±0.035 | 2,944 / 2,321 | 37 / 27 ms |

Against `greedy` (depth 4, 200 games, seed 3000): threats 95.5%, plain 98.0% wins.

**Reading.** No significant gain at depths 4–6, and 12–27% more nodes per move (scores spread
more, so alpha-beta prunes a little less). The edge grew with depth (0.50 → 0.53 → 0.55), which
fits the theory (parity decides zugzwang endgames a shallow search does not reach); if deeper search
in step 6 makes that worth revisiting, this spec and PR #6 (commit `ddf8423`, threat detection
and its tests) have the design and numbers.

## Found along the way

- `three`, `two` and `opp_three` are sensitive: halving `two` or raising `opp_three` lost clearly.
- A validation script lost its runs silently: zsh does not word-split `$var` in `set -- $spec`, and
  stderr went to `/dev/null`. Keep stderr in experiment logs.

**Decision by the user:** remove the threat heuristic for simplicity; keep `--opening` and
`tune.py`. **Calls made by Claude (open to correction):** `--opening` rejected outside batches;
the opening question asked only for batches with a search agent.
