# Step 5 design: refined heuristic (odd/even row threats) and weight tuning

**Intent.** Roadmap step 5 of "Planejamento: Agente de Connect 4 com Busca Adversarial"
(https://claude.ai/artifact/XirPuwNYULC7nnfWGbtR49), section 3: add odd/even row threats to the
heuristic and tune `Weights` with experiments rather than by hand.

**Goals.** Threat detection with row parity and cancellation; named heuristics (`baseline`,
`refined`) that the user always picks explicitly for search agents; batches with variety (random
openings) so two deterministic search agents can be compared; a tuning script; measured results.

**Non-goals.** Transposition table, iterative deepening, time limits (step 6); bitboards.

**Anti-goals.** Changing the old heuristic's numbers: `baseline` must reproduce step 3 exactly
(checked against the old `evaluate` on 300 random positions, both players).

## Approaches

- **Random openings (chosen).** Each pair of games starts from the same N random moves, once per
  side. Fair, reproducible from the seed, agents stay deterministic (alpha-beta == minimax still
  holds and is still tested).
- Random tie-breaks between equal moves. Would make agents non-deterministic and the minimax
  comparison tests need fixed RNGs.
- **Coordinate search script (chosen)** vs. CLI weight flags and a hand-run grid: the script is
  repeatable and its output goes straight into this doc.

## Design

- **Threat**: empty cell that completes a window holding 3 pieces of one player, found in the same
  window pass as before (no extra loop; cost per leaf unchanged, ~17 µs).
  - Only threats that are **not playable yet** count (`row > height(col)`); a playable one is
    tactics, left to the search and to `three`/`opp_three`.
  - **Cancellation**: a threat is dropped if the opponent has a lower threat in the same column
    (nobody can safely play under it, so the column never reaches the upper one). Threats on the
    same cell both count.
  - **Parity**: Red (first player) gets odd rows as columns fill up (rows 1/3/5 from the bottom,
    indexes 0/2/4), Yellow even ones. `good_threat`/`bad_threat` for own threats on own/other rows,
    `opp_good_threat`/`opp_bad_threat` (subtracted) for the opponent's.
- `Weights()` defaults keep the threat terms at 0, so `BASELINE_WEIGHTS = Weights()`.
  `REFINED_WEIGHTS = Weights(good_threat=12, bad_threat=4, opp_good_threat=15, opp_bad_threat=4)`
  is the library default (`DEFAULT_WEIGHTS`). `HEURISTICS` maps the names.
- **Explicit choice**: `--red-heuristic`/`--yellow-heuristic` are required for search sides and
  rejected for others; the menu asks after each search kind, with no default.
- **Arena**: `run_match(..., opening=N, weights_a, weights_b, label_a, label_b)`; openings come from
  their own RNG (`"opening-{seed}"`) so random/greedy moves are unchanged; `MatchResult.openings`
  records them. `--opening N` on the CLI, a menu question for batches with a search agent.
- **Tuning**: `python3 -m connect_four.tune`: for each weight, try nearby values (±1 below 4,
  else ×0.5 and ×1.5) against the champion; adopt a candidate scoring > 0.55, where
  score = (wins + draws/2) / games. Each trial has its own seed, so candidates are judged on fresh
  openings. Rounds repeat until one changes nothing.

## Measured

Tuning run (depth 4, 200 games per trial, 4 opening moves, seed 1000): **no candidate cleared
0.55** in round 1, so the starting weights stand. Best neighbours: `two` 2→3 (0.535),
`good_threat` 12→18 (0.527). Several were clearly worse: `two` 2→1 (0.435), `opp_three` 4→6 (0.443).

Validation, `refined` vs `baseline`, alpha-beta, 4 random opening moves, seed 2000 (new openings):

| depth | games | refined W–D–L | score | ≈ std. error | refined / baseline nodes per move | time per move |
|------:|------:|--------------:|------:|-------------:|---------------------------------:|--------------:|
| 4 | 400 | 191–21–188 | 0.504 | ±0.025 | 278 / 247 | 3.6 / 3.0 ms |
| 5 | 400 | 206–9–185 | 0.526 | ±0.025 | 1,057 / 891 | 14 / 11 ms |
| 6 | 200 | 104–12–84 | 0.550 | ±0.035 | 2,944 / 2,321 | 37 / 27 ms |

Against `greedy` (depth 4, 200 games, seed 3000): refined 95.5%, baseline 98.0% wins (both
near the ceiling; greedy cannot tell them apart).

**Reading.** The refined heuristic is not significantly better than the baseline at these depths.
The edge grows with depth (0.50 → 0.53 → 0.55), which fits the idea: parity threats pay off late,
in zugzwang endgames that a shallow search does not reach. It costs ~12–27% more nodes per
move (the evaluation itself is no slower; scores differ more, so alpha-beta prunes a little less).
Worth re-measuring with deeper, cheaper search in step 6, and with 1,000+ games at depth 6+ to
settle whether the trend is real.

## Found along the way

- `three`, `two` and `opp_three` are sensitive: halving `two` or raising `opp_three` lost clearly.
- A first validation script lost its depth runs silently: zsh does not word-split `$var` in
  `set -- $spec`, and stderr went to `/dev/null`. Experiments now keep stderr.

**Calls made by Claude (open to correction):** one flag per side rather than a shared
`--heuristic`, so a batch can pit `refined` against `baseline`; `--opening` rejected outside
batches; the opening question asked only for batches with a search agent; `refined` stays the
library default even though its edge is not yet significant (it is never worse within noise).
