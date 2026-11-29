"""Reproducible search-level experiments; each writes JSON into ``docs/report/data``."""

from __future__ import annotations

import argparse
import datetime
import json
import math
import platform
import random
import sys
import time
from collections import Counter
from pathlib import Path
from typing import Callable

from .arena import random_opening, run_match
from .board import Board
from .mcts import mcts
from .progress import ProgressBar
from .search import WIN_SCORE, alphabeta, iterative_deepening, minimax

DEFAULT_OUT = "docs/report/data"


def _board_after(moves: tuple[int, ...]) -> Board:
    board = Board()
    for col in moves:
        board.play(col)
    return board


def mid_game_positions(
    count: int, seed: int, plies: tuple[int, int] = (8, 14), check_depth: int = 8
) -> list[tuple[int, ...]]:
    """Random mid-game openings with no forced result within ``check_depth`` plies."""
    rng = random.Random(seed)
    positions: list[tuple[int, ...]] = []
    while len(positions) < count:
        moves = random_opening(rng, rng.randint(*plies))
        board = _board_after(moves)
        result = iterative_deepening(board, board.current_player, max_depth=check_depth)
        if abs(result.score) < WIN_SCORE:
            positions.append(moves)
    return positions


def search_cost(
    positions: int = 20,
    max_depth: int = 8,
    minimax_max_depth: int = 6,
    unordered_max_depth: int = 7,
    seed: int = 500,
) -> dict:
    """Average nodes and milliseconds per search, by variant and depth."""
    variants: dict[str, tuple[int, Callable]] = {
        "minimax": (minimax_max_depth, lambda b, p, d: minimax(b, d, p)),
        "alphabeta_unordered": (unordered_max_depth, lambda b, p, d: alphabeta(b, d, p, ordered=False)),
        "alphabeta": (max_depth, lambda b, p, d: alphabeta(b, d, p)),
        "deepening": (max_depth, lambda b, p, d: iterative_deepening(b, p, max_depth=d)),
    }
    boards = [_board_after(m) for m in mid_game_positions(positions, seed)]
    runs = [(name, depth) for name, (top, _) in variants.items() for depth in range(1, top + 1)]
    bar = ProgressBar(len(runs) * len(boards))
    rows = []
    done = 0
    try:
        for name, depth in runs:
            nodes = seconds = 0.0
            for board in boards:
                start = time.perf_counter()
                result = variants[name][1](board, board.current_player, depth)
                seconds += time.perf_counter() - start
                nodes += result.nodes
                done += 1
                bar.update(done, f"{name} depth {depth}")
            rows.append({
                "variant": name,
                "depth": depth,
                "avg_nodes": nodes / len(boards),
                "avg_ms": seconds / len(boards) * 1000,
            })
    finally:
        bar.close()
    params = {
        "positions": positions, "max_depth": max_depth, "minimax_max_depth": minimax_max_depth,
        "unordered_max_depth": unordered_max_depth, "seed": seed,
    }
    return {"params": params, "results": rows}


def depth_vs_time(
    positions: int = 20, budgets: tuple[float, ...] = (0.05, 0.1, 0.2, 0.5, 1.0), seed: int = 600
) -> dict:
    """Depth reached (alphabeta) and iterations done (MCTS) within a time budget per move."""
    boards = [_board_after(m) for m in mid_game_positions(positions, seed)]
    bar = ProgressBar(len(budgets) * len(boards))
    rows = []
    done = 0
    try:
        for budget in budgets:
            totals = {"alphabeta": [0, 0], "mcts": [0, 0]}
            for i, board in enumerate(boards):
                player = board.current_player
                results = {
                    "alphabeta": iterative_deepening(board, player, time_limit=budget),
                    "mcts": mcts(board, player, time_limit=budget, rng=random.Random(seed + i)),
                }
                for agent, result in results.items():
                    totals[agent][0] += result.depth
                    totals[agent][1] += result.nodes
                done += 1
                bar.update(done, f"budget {budget}s")
            for agent, (depth_sum, node_sum) in totals.items():
                rows.append({
                    "agent": agent,
                    "budget": budget,
                    "avg_depth": depth_sum / len(boards),
                    "avg_nodes": node_sum / len(boards),
                })
    finally:
        bar.close()
    return {"params": {"positions": positions, "budgets": list(budgets), "seed": seed}, "results": rows}


def score_and_error(counts: Counter) -> tuple[float, float]:
    """Score (wins + draws / 2) / games and the standard error of the per-game outcomes."""
    wins, draws, losses = counts["wins"], counts["draws"], counts["losses"]
    games = wins + draws + losses
    score = (wins + draws / 2) / games
    variance = (wins * (1 - score) ** 2 + draws * (0.5 - score) ** 2 + losses * score**2) / games
    return score, math.sqrt(variance / games)


def depth_ladder(games_per_pair: int = 40, max_depth: int = 7, opening: int = 4, seed: int = 700) -> dict:
    """Round robin between random, greedy and alpha-beta at depths 1..``max_depth``."""
    players: list[tuple[str, str, dict]] = [("random", "random", {}), ("greedy", "greedy", {})]
    players += [(f"ab{d}", "alphabeta", {"depth": d}) for d in range(1, max_depth + 1)]
    n = len(players)
    pairs = [(i, j) for i in range(n) for j in range(i + 1, n)]
    bar = ProgressBar(len(pairs) * games_per_pair)
    score: list[list[float | None]] = [[None] * n for _ in range(n)]
    seconds, moves, nodes = [0.0] * n, [0] * n, [0] * n
    try:
        for k, (i, j) in enumerate(pairs):
            label = f"{players[i][0]} vs {players[j][0]}"
            result = run_match(
                players[i][1], players[j][1], games_per_pair, seed + k, opening=opening,
                options_a=players[i][2], options_b=players[j][2],
                on_game=lambda done, _r, base=k * games_per_pair, label=label: bar.update(base + done, label),
            )
            score[i][j] = score_and_error(result.totals(0))[0]
            score[j][i] = score_and_error(result.totals(1))[0]
            for player, metrics in ((i, result.metrics[0]), (j, result.metrics[1])):
                seconds[player] += metrics.seconds
                moves[player] += metrics.moves
                nodes[player] += metrics.nodes
    finally:
        bar.close()
    results = {
        "players": [label for label, _, _ in players],
        "score": score,
        "field_score": [sum(s for s in row if s is not None) / (n - 1) for row in score],
        "avg_ms": [seconds[p] / moves[p] * 1000 for p in range(n)],
        "avg_nodes": [nodes[p] / moves[p] if players[p][1] == "alphabeta" else None for p in range(n)],
    }
    params = {"games_per_pair": games_per_pair, "max_depth": max_depth, "opening": opening, "seed": seed}
    return {"params": params, "results": results}


def time_ladder(
    games: int = 80,  # 80 games: stderr ~0.056 on the score (40 gave ~0.078)
    budgets: tuple[float, ...] = (0.05, 0.1, 0.2, 0.5), opening: int = 4, seed: int = 800,
) -> dict:
    """Alpha-beta against MCTS, both given the same time budget per move (alpha-beta's side)."""
    bar = ProgressBar(len(budgets) * games)
    rows = []
    try:
        for k, budget in enumerate(budgets):
            result = run_match(
                "alphabeta", "mcts", games, seed + k, depth=None, opening=opening, time_limit=budget,
                on_game=lambda done, _r, base=k * games, budget=budget: bar.update(base + done, f"budget {budget}s"),
            )
            counts = result.totals(0)
            score, error = score_and_error(counts)
            rows.append({
                "budget": budget,
                "alphabeta_score": score,
                "stderr": error,
                "wins": counts["wins"],
                "draws": counts["draws"],
                "losses": counts["losses"],
                "alphabeta_depth": result.metrics[0].avg_depth,
                "mcts_iterations": result.metrics[1].avg_nodes,
            })
    finally:
        bar.close()
    params = {"games": games, "budgets": list(budgets), "opening": opening, "seed": seed}
    return {"params": params, "results": rows}


EXPERIMENTS: dict[str, Callable[[], dict]] = {
    "search_cost": search_cost,
    "depth_vs_time": depth_vs_time,
    "depth_ladder": depth_ladder,
    "time_ladder": time_ladder,
}


def save(name: str, data: dict, out_dir: Path) -> Path:
    """Write ``out_dir/<name>.json`` with a ``meta`` block added."""
    meta = {
        "name": name,
        "date": datetime.datetime.now().isoformat(timespec="seconds"),
        "python": platform.python_version(),
        "platform": platform.platform(),
    }
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"{name}.json"
    path.write_text(json.dumps({"meta": meta, **data}, indent=2) + "\n")
    return path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run the report experiments and save JSON results.")
    parser.add_argument("--only", action="append", choices=list(EXPERIMENTS), help="run only this experiment (repeatable)")
    parser.add_argument("--out", default=DEFAULT_OUT, help=f"output directory (default {DEFAULT_OUT})")
    args = parser.parse_args(argv)
    for name in args.only or list(EXPERIMENTS):
        print(save(name, EXPERIMENTS[name](), Path(args.out)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
