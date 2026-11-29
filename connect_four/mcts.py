"""Monte Carlo tree search (plain UCT with random rollouts), for comparison with alpha-beta."""

from __future__ import annotations

import math
import random
import time
from typing import Callable

from .board import Board
from .search import WIN_SCORE, SearchResult

EXPLORATION = math.sqrt(2)


class _Node:
    __slots__ = ("move", "mover", "children", "untried", "visits", "wins")

    def __init__(self, move: int | None, mover: int, untried: list[int]) -> None:
        self.move = move  # column that led here
        self.mover = mover  # player who played it
        self.children: dict[int, _Node] = {}
        self.untried = untried
        self.visits = 0
        self.wins = 0.0  # from ``mover``'s point of view; a draw counts 0.5


def mcts(
    board: Board,
    player: int,
    iterations: int | None = None,
    time_limit: float | None = None,
    rng: random.Random | None = None,
    clock: Callable[[], float] = time.perf_counter,
) -> SearchResult:
    """Pick the most visited move after ``iterations`` iterations and/or ``time_limit`` seconds.

    ``player`` must be the side to move on ``board`` (anything else raises ``ValueError``). ``score`` maps the chosen child's win rate to
    ``[-WIN_SCORE, WIN_SCORE]``; ``nodes`` counts iterations; ``depth`` is the deepest node
    reached below the root. The board is left unchanged.
    """
    if iterations is None and time_limit is None:
        raise ValueError("give iterations, time_limit or both")
    if iterations is not None and iterations < 1:
        raise ValueError("iterations must be at least 1")
    if time_limit is not None and time_limit <= 0:
        raise ValueError("time_limit must be positive")
    if board.is_terminal():
        raise ValueError("the game is already over")
    if player != board.current_player:
        raise ValueError("player must be the side to move")
    rng = rng or random.Random()
    deadline = None if time_limit is None else clock() + time_limit

    root = _Node(None, -1, board.legal_moves())
    done = 0
    max_depth = 0
    while True:
        node = root
        path = [root]
        # Select: descend through fully expanded nodes by UCT.
        while not node.untried and node.children:
            log_n = math.log(node.visits)
            node = max(
                node.children.values(),
                key=lambda c: c.wins / c.visits + EXPLORATION * math.sqrt(log_n / c.visits),
            )
            board.play(node.move)
            path.append(node)
        # Expand: add the first untried move (center-first).
        if not board.is_terminal() and node.untried:
            mover = board.current_player
            col = node.untried.pop(0)
            board.play(col)
            child = _Node(col, mover, board.legal_moves())
            node.children[col] = child
            node = child
            path.append(node)
        max_depth = max(max_depth, len(path) - 1)
        plies = len(path) - 1
        # Rollout: random moves to the end.
        while not board.is_terminal():
            board.play(rng.choice(board.legal_moves()))
            plies += 1
        winner = board.winner()
        # Backpropagate.
        root.visits += 1
        for n in path[1:]:
            n.visits += 1
            if winner is None:
                n.wins += 0.5
            elif winner == n.mover:
                n.wins += 1
        # Undo this iteration's moves.
        for _ in range(plies):
            board.undo()
        done += 1
        if iterations is not None and done >= iterations:
            break
        if deadline is not None and clock() >= deadline:
            break

    best = max(root.children.values(), key=lambda c: c.visits)  # ties: first inserted = center-first
    q = best.wins / best.visits
    return SearchResult(best.move, round((2 * q - 1) * WIN_SCORE), done, max_depth)
