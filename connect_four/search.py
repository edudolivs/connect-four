"""Adversarial search: plain minimax (step 3), alpha-beta with move ordering (step 4) and a
transposition table (step 6)."""

from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Callable

from .board import COLS, ROWS, Board
from .evaluate import evaluate

WIN_SCORE = 1000

# Transposition table entry flags: the stored score is exact, a lower bound or an upper bound.
EXACT, LOWER, UPPER = 0, 1, 2

EvalFn = Callable[[Board, int], int]
# Board.key() -> (depth_left, score, flag, best_move)
Table = dict[int, tuple[int, int, int, "int | None"]]


class SearchTimeout(Exception):
    """Raised inside a search when its ``stop()`` callback says time is up."""

    def __init__(self, nodes: int) -> None:
        super().__init__(f"search stopped after {nodes} nodes")
        self.nodes = nodes


@dataclass
class SearchResult:
    move: int | None  # best column, or None when the position is already over
    score: int  # from the searching player's point of view
    nodes: int  # positions visited, root included
    depth: int = 0  # plies searched (for iterative deepening: the last depth completed)


def minimax(board: Board, depth: int, player: int, evaluate_fn: EvalFn = evaluate) -> SearchResult:
    """Best move for ``player`` looking ``depth`` plies ahead. Leaves the board unchanged.

    Wins score ``WIN_SCORE + plies left``, so faster wins (and slower losses) are preferred.
    Ties keep the first move in ``legal_moves()`` order, which is center-first.
    """
    if depth < 0:
        raise ValueError("depth must be at least 0")
    nodes = 0

    def search(depth_left: int) -> tuple[int, int | None]:
        nonlocal nodes
        nodes += 1
        winner = board.winner()
        if winner is not None:
            score = WIN_SCORE + depth_left
            return (score if winner == player else -score), None
        if board.is_full():
            return 0, None
        if depth_left == 0:
            return evaluate_fn(board, player), None

        maximizing = board.current_player == player
        best_score, best_move = None, None
        for col in board.legal_moves():
            board.play(col)
            try:
                score, _ = search(depth_left - 1)
            finally:
                board.undo()
            if best_score is None or (score > best_score if maximizing else score < best_score):
                best_score, best_move = score, col
        return best_score, best_move

    score, move = search(depth)
    return SearchResult(move, score, nodes, depth)


def alphabeta(
    board: Board,
    depth: int,
    player: int,
    evaluate_fn: EvalFn = evaluate,
    ordered: bool = True,
    table: Table | None = None,
    stop: Callable[[], bool] | None = None,
) -> SearchResult:
    """Same result as ``minimax`` (move and score), visiting fewer nodes.

    Branches that cannot change the decision are cut: ``alpha`` is the best score ``player`` is
    already sure of, ``beta`` the best the opponent is sure of; once ``alpha >= beta`` the rest of
    that node's moves are skipped. Pruning works best when good moves come first, so moves are
    tried center-first (``ordered=True``, the order of ``legal_moves()``); ``ordered=False`` tries
    them left to right, to measure what ordering is worth.

    With a ``table`` (transposition table, a dict reused across calls by iterative deepening), each
    finished position is stored by ``board.key()``. A stored score is reused only at the same
    remaining depth, so the score stays exactly minimax's; the stored best move (from any depth) is
    tried first. Ties between equally good moves may then be broken differently from minimax.
    Scores are stored from ``player``'s point of view, so a table serves one player and one
    ``evaluate_fn``. ``stop()`` is checked at every node; when it returns True the search raises ``SearchTimeout``
    (the board is restored on the way out).
    """
    if depth < 0:
        raise ValueError("depth must be at least 0")
    nodes = 0

    def moves(first: int | None) -> list[int]:
        legal = board.legal_moves()
        if not ordered:
            legal.sort()
        if first is not None and first in legal:
            legal.remove(first)
            legal.insert(0, first)
        return legal

    def search(depth_left: int, alpha: float, beta: float) -> tuple[int, int | None]:
        nonlocal nodes
        nodes += 1
        if stop is not None and stop():
            raise SearchTimeout(nodes)
        winner = board.winner()
        if winner is not None:
            score = WIN_SCORE + depth_left
            return (score if winner == player else -score), None
        if board.is_full():
            return 0, None
        if depth_left == 0:
            return evaluate_fn(board, player), None

        first = None
        if table is not None:
            key = board.key()
            entry = table.get(key)
            if entry is not None:
                entry_depth, entry_score, flag, first = entry
                if entry_depth == depth_left:
                    if flag == EXACT:
                        return entry_score, first
                    if flag == LOWER:
                        alpha = max(alpha, entry_score)
                    else:
                        beta = min(beta, entry_score)
                    if alpha >= beta:
                        return entry_score, first
        window = (alpha, beta)

        maximizing = board.current_player == player
        best_score, best_move = None, None
        for col in moves(first):
            board.play(col)
            try:
                score, _ = search(depth_left - 1, alpha, beta)
            finally:
                board.undo()
            # Strict comparison keeps the first best move, exactly like minimax.
            if best_score is None or (score > best_score if maximizing else score < best_score):
                best_score, best_move = score, col
            if maximizing:
                alpha = max(alpha, best_score)
            else:
                beta = min(beta, best_score)
            if alpha >= beta:
                break
        if table is not None:
            if best_score <= window[0]:
                flag = UPPER
            elif best_score >= window[1]:
                flag = LOWER
            else:
                flag = EXACT
            table[key] = (depth_left, best_score, flag, best_move)
        return best_score, best_move

    score, move = search(depth, float("-inf"), float("inf"))
    return SearchResult(move, score, nodes, depth)


def iterative_deepening(
    board: Board,
    player: int,
    time_limit: float | None = None,
    max_depth: int | None = None,
    evaluate_fn: EvalFn = evaluate,
    clock: Callable[[], float] = time.perf_counter,
) -> SearchResult:
    """Alpha-beta at depth 1, 2, 3, ... until ``time_limit`` seconds pass (None: no deadline); the
    deepest completed search decides.

    One transposition table is shared by the iterations, so each starts with the best moves the
    previous one found. That ordering makes the whole loop cheaper than one search at the final
    depth, so fixed-depth agents use it too (``time_limit=None``, ``max_depth`` = their depth).
    Depth 1 always completes, so there is always a move. An iteration cut off by the clock is
    thrown away. Stops early at ``max_depth``, when the depth covers every empty cell,
    or when a forced win or loss is found (searching deeper cannot change it). ``nodes`` counts all
    iterations, the aborted one included.
    """
    if time_limit is not None and time_limit <= 0:
        raise ValueError("time_limit must be positive")
    if max_depth is not None and max_depth < 1:
        raise ValueError("max_depth must be at least 1")
    deadline = None if time_limit is None else clock() + time_limit
    limit = ROWS * COLS - board.moves_played
    if max_depth is not None:
        limit = min(limit, max_depth)
    table: Table = {}
    best, nodes = None, 0
    for depth in range(1, max(limit, 1) + 1):
        try:
            stop = None if depth == 1 or deadline is None else (lambda: clock() >= deadline)
            result = alphabeta(board, depth, player, evaluate_fn, table=table, stop=stop)
        except SearchTimeout as timeout:
            nodes += timeout.nodes
            break
        nodes += result.nodes
        best = result
        if abs(result.score) >= WIN_SCORE or (deadline is not None and clock() >= deadline):
            break
    return SearchResult(best.move, best.score, nodes, best.depth)
