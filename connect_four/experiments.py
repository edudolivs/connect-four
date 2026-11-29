"""Reproducible search-level experiments; each writes JSON into ``docs/report/data``."""

from __future__ import annotations

import argparse
import datetime
import json
import platform
import random
import sys
import time
from pathlib import Path
from typing import Callable

from .arena import random_opening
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


EXPERIMENTS: dict[str, Callable[[], dict]] = {
    "search_cost": search_cost,
    "depth_vs_time": depth_vs_time,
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
