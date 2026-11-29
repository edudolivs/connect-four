# Step 6 design: transposition table and iterative deepening with a time limit

**Intent.** Roadmap step 6 of "Planejamento: Agente de Connect 4 com Busca Adversarial"
(https://claude.ai/artifact/XirPuwNYULC7nnfWGbtR49), section 2 items 4–5: stop recomputing
positions reached by different move orders, and let the agent use a time budget per move instead of
a fixed depth, always with a move ready.

**Goals.** A transposition table (TT) keyed by an exact position key; iterative deepening (ID) with a
time limit; `--time` for alphabeta; per-move depth in batch metrics; the gains measured (doc
section 5: nodes saved by the TT, depth reached).

**Non-goals.** Bitboards for the whole board, a persistent table across moves, aspiration windows,
killer/history heuristics.

**Anti-goals.** A score different from minimax's at the same depth.

## Decisions (by the user)

- **Exact bit key**, not Zobrist: one bit per cell for each player, updated in `play`/`undo`;
  `Board.key() = red | yellow << 42`. No collisions, no random table.
- **Scores reused only at the same remaining depth**, so the search still returns minimax's exact
  score (tested). Reusing deeper results would play slightly stronger but breaks that check.
- **`--time` on `alphabeta`**, not a new agent kind.
- **Time limit**, not a node budget: natural against humans, at the price of reproducibility (the
  depth reached depends on the machine), which the docs state.

## Design

- `alphabeta(..., table=None, stop=None)`:
  - Table entry: `key → (depth_left, score, flag, best_move)`, with `flag` EXACT / LOWER (score ≥ β)
    / UPPER (score ≤ α), relative to the window the node was searched with. It is stored when a
    node finishes, so only complete subtrees are stored.
  - Use: at the same `depth_left`, EXACT answers, while LOWER/UPPER narrow α/β and cut if α ≥ β.
    The stored best move (any depth) is tried first.
  - Within one fixed-depth search a position always sits at the same ply, so it has the same
    `depth_left`, and a full root window keeps the root score exact. Ties between equally good moves
    may be broken differently from minimax.
  - `stop()` is checked at every node (a clock read, ~0.1 µs against ~10 µs per node) and raises
    `SearchTimeout`. The existing `try/finally` around `play`/`undo` restores the board.
- `iterative_deepening(board, player, time_limit=None, max_depth=None, ...)`:
  - Depths 1, 2, 3, … share one table. Depth 1 always completes; an iteration cut off by the clock
    is discarded.
  - It stops at `max_depth`, at the number of empty cells, or on a forced win/loss.
  - `SearchResult.depth` is the last completed depth, and `nodes` counts every iteration.
- **Found while measuring:** deepening to depth d costs *less* than one table-backed search at depth
  d, because each pass leaves the best moves in the table to order the next. So `AlphaBetaAgent`
  always uses `iterative_deepening`:
  - up to `depth` without a time limit (same score as minimax, far fewer nodes);
  - until `time_limit` with `depth` as an optional cap.

  One code path, faster. `MinimaxAgent` stays the plain reference.
- CLI and Arena:
  - `--time S` (> 0). `--depth` now defaults to None, meaning 4 without `--time` and no cap with it.
  - `run_match(..., time_limit=)`, `Menu(time_limit=)`.
  - `MoveMetrics` and `format_result` gain `avg depth`.

## Measured

Same 10 mid-game positions (8–14 moves in) as the step 4 spec; averages per position.

| depth | plain alpha-beta | with table | iterative deepening to depth (the agent) | agent vs plain |
|------:|-----------------:|-----------:|-----------------------------------------:|---------------:|
| 4 | 562 nodes · 8 ms | 520 · 7 ms | 304 · 4 ms | 1.8× |
| 5 | 1,940 · 25 ms | 1,549 · 23 ms | 797 · 11 ms | 2.4× |
| 6 | 7,920 · 107 ms | 4,844 · 63 ms | 1,791 · 23 ms | 4.4× |
| 7 | 24,932 · 306 ms | 12,274 · 136 ms | 4,365 · 58 ms | 5.7× |
| 8 | 102,894 · 1.34 s | 33,710 · 391 ms | 8,749 · 104 ms | 11.8× |

The table alone saves 1.1–3× nodes. Together with the move ordering from shallower passes the saving
reaches ~12× at depth 8.

Depth reached with a time limit (same positions):

| time per move | avg depth | min–max | avg nodes |
|--------------:|----------:|--------:|----------:|
| 0.2 s | 7.0 | 1–10 | 13,588 |
| 0.5 s | 8.1 | 1–12 | 34,646 |
| 1.0 s | 9.2 | 1–13 | 72,167 |

(Depth 1 means a forced win or loss was found right away.)

Timed vs. fixed (100 games, 4 random opening moves, seed 4000): `alphabeta` with 0.2 s per move
(average depth 8.1 during games) against `alphabeta` at depth 5: **73–3–24, score 0.745** (std.
error ≈ ±0.044), a clear win.

The exact key costs ~5% on a depth-6 search without a table (135 → 142 ms), the price of updating
the bits in `play`/`undo`.

**Reading.** Iterative deepening plus the table is the biggest speed gain since alpha-beta itself.
At 1 s per move the agent now looks 9 plies ahead on average, against 4 by default before. With
0.2 s per move it already beats a depth-5 searcher three games out of four.

## Found along the way

- A test position meant as a quiet mid-game had a win in one; deepening correctly stopped at depth
  1. Test positions for search now get checked for forced results first.
- Batches with `--time` apply the limit to every alphabeta player, so timed-vs-fixed alphabeta was
  measured with a script that builds the two agents directly. `run_match` per-side limits can come in
  step 7 if tournaments need them.

**Calls made by Claude (open to correction):** the fixed-depth agent uses iterative deepening (same
score, fewer nodes); `stop()` checked at every node rather than every N; no new menu question (the
menu takes `--time` from the command line); `--time` applies to every alphabeta player in a batch.
