"""Players. Every agent picks a 0-based column via ``choose_move(board)``."""

from __future__ import annotations

import random
import time
from typing import Callable, Protocol

from .board import COLS, Board, other
from .evaluate import DEFAULT_WEIGHTS, Weights, evaluate
from .mcts import mcts
from .search import SearchResult, iterative_deepening, minimax

KINDS = ("human", "random", "greedy", "minimax", "alphabeta", "mcts")
BOT_KINDS = ("random", "greedy", "minimax", "alphabeta", "mcts")
SEARCH_KINDS = ("minimax", "alphabeta")
DEFAULT_DEPTH = 4
DEFAULT_ITERATIONS = 2000  # about 0.1 s per move (measured ~2100 rollouts from the empty board)


class Agent(Protocol):
    name: str
    is_human: bool

    def choose_move(self, board: Board) -> int: ...


class HumanAgent:
    """Asks a person in the terminal for a column (1-7)."""

    is_human = True

    def __init__(
        self,
        name: str,
        input_fn: Callable[[str], str] = input,
        print_fn: Callable[[str], None] = print,
    ) -> None:
        self.name = name
        self._input = input_fn
        self._print = print_fn

    def choose_move(self, board: Board) -> int:
        while True:
            answer = self._input(f"{self.name}, choose a column (1-{COLS}): ").strip()
            if not answer.isdigit() or not 1 <= int(answer) <= COLS:
                self._print(f"Please type a number from 1 to {COLS}.")
                continue
            col = int(answer) - 1
            if not board.is_legal(col):
                self._print(f"Column {answer} is full. Pick another.")
                continue
            return col


class RandomAgent:
    """Plays a uniformly random legal column."""

    is_human = False

    def __init__(self, name: str = "Random", rng: random.Random | None = None) -> None:
        self.name = name
        self._rng = rng or random.Random()

    def choose_move(self, board: Board) -> int:
        return self._rng.choice(board.legal_moves())


class GreedyAgent:
    """Looks one move ahead: win if possible, else block, else avoid gifting a win, else random."""

    is_human = False

    def __init__(self, name: str = "Greedy", rng: random.Random | None = None) -> None:
        self.name = name
        self._rng = rng or random.Random()

    def choose_move(self, board: Board) -> int:
        moves = board.legal_moves()

        for col in moves:
            if board.is_winning_move(col):
                return col

        opponent = other(board.current_player)
        threats = [col for col in moves if board.is_winning_move(col, opponent)]
        if threats:
            # With two or more threats the game is lost anyway; block one of them.
            return self._rng.choice(threats)

        safe = [col for col in moves if not self._gives_opponent_a_win(board, col)]
        return self._rng.choice(safe or moves)

    @staticmethod
    def _gives_opponent_a_win(board: Board, col: int) -> bool:
        board.play(col)
        try:
            return any(board.is_winning_move(reply) for reply in board.legal_moves())
        finally:
            board.undo()


class MinimaxAgent:
    """Searches ``depth`` plies with plain minimax and the heuristic in ``evaluate.py``."""

    is_human = False

    def __init__(
        self, name: str = "Minimax", depth: int = DEFAULT_DEPTH, weights: Weights = DEFAULT_WEIGHTS
    ) -> None:
        if depth < 1:
            raise ValueError("depth must be at least 1")
        self.name = name
        self.depth = depth
        self.weights = weights
        self.last_result: SearchResult | None = None  # nodes/score of the last search, for metrics

    def choose_move(self, board: Board) -> int:
        result = self._search(board)
        self.last_result = result
        return result.move

    def _search(self, board: Board) -> SearchResult:
        return minimax(board, self.depth, board.current_player, self._evaluate)

    def _evaluate(self, board: Board, player: int) -> int:
        return evaluate(board, player, self.weights)


class AlphaBetaAgent(MinimaxAgent):
    """Iterative deepening alpha-beta with center-first ordering and a transposition table.

    Without a ``time_limit`` it searches up to ``depth`` and scores moves exactly like
    ``MinimaxAgent`` while visiting far fewer nodes (between equally good moves it may pick another
    one; a forced win or loss found early ends the search). With a ``time_limit`` (seconds per move)
    it deepens until time is up, and ``depth`` becomes an optional cap.
    """

    def __init__(
        self,
        name: str = "AlphaBeta",
        depth: int | None = DEFAULT_DEPTH,
        weights: Weights = DEFAULT_WEIGHTS,
        time_limit: float | None = None,
        clock: Callable[[], float] = time.perf_counter,
    ) -> None:
        if time_limit is not None and time_limit <= 0:
            raise ValueError("time_limit must be positive")
        if depth is None and time_limit is None:
            raise ValueError("depth must be at least 1")
        super().__init__(name, DEFAULT_DEPTH if depth is None else depth, weights)  # validates depth
        self.depth = depth
        self.time_limit = time_limit
        self._clock = clock

    def _search(self, board: Board) -> SearchResult:
        return iterative_deepening(
            board, board.current_player, self.time_limit, self.depth, self._evaluate, self._clock
        )


class MCTSAgent:
    """Monte Carlo tree search (UCT with random rollouts).

    Runs ``iterations`` rollouts per move, or until ``time_limit`` seconds; with both, whichever
    comes first. Keeps ``last_result`` (``nodes`` = rollouts done) for metrics.
    """

    is_human = False

    def __init__(
        self,
        name: str = "MCTS",
        iterations: int | None = DEFAULT_ITERATIONS,
        time_limit: float | None = None,
        rng: random.Random | None = None,
        clock: Callable[[], float] = time.perf_counter,
    ) -> None:
        if iterations is None and time_limit is None:
            raise ValueError("MCTS needs iterations or a time_limit")
        if iterations is not None and iterations < 1:
            raise ValueError("iterations must be at least 1")
        if time_limit is not None and time_limit <= 0:
            raise ValueError("time_limit must be positive")
        self.name = name
        self.iterations = iterations
        self.time_limit = time_limit
        self._rng = rng or random.Random()
        self._clock = clock
        self.last_result: SearchResult | None = None

    def choose_move(self, board: Board) -> int:
        self.last_result = mcts(
            board, board.current_player, self.iterations, self.time_limit, self._rng, self._clock
        )
        return self.last_result.move


def make_agent(
    kind: str,
    name: str | None = None,
    rng: random.Random | None = None,
    input_fn: Callable[[str], str] = input,
    print_fn: Callable[[str], None] = print,
    depth: int | None = DEFAULT_DEPTH,
    weights: Weights = DEFAULT_WEIGHTS,
    time_limit: float | None = None,
    iterations: int | None = None,
) -> Agent:
    """Build an agent by kind: ``human``, ``random``, ``greedy``, ``minimax``, ``alphabeta`` or ``mcts``.

    ``depth``, ``weights`` (heuristic weights) and ``time_limit`` only matter for the search kinds.
    ``depth=None`` means ``DEFAULT_DEPTH``, except for a timed alphabeta, where it means no cap.
    ``time_limit`` (seconds per move) applies to alphabeta and mcts. ``iterations`` only matters for
    mcts: ``None`` means ``DEFAULT_ITERATIONS``, or no cap when there is a ``time_limit``.
    """
    fixed_depth = depth if depth is not None else DEFAULT_DEPTH
    label = name or kind.capitalize()
    if kind == "human":
        return HumanAgent(label, input_fn, print_fn)
    if kind == "random":
        return RandomAgent(label, rng)
    if kind == "greedy":
        return GreedyAgent(label, rng)
    if kind == "minimax":
        return MinimaxAgent(label, fixed_depth, weights)
    if kind == "alphabeta":
        cap = depth if time_limit is not None else fixed_depth
        return AlphaBetaAgent(name or "AlphaBeta", cap, weights, time_limit)
    if kind == "mcts":
        if iterations is None and time_limit is None:
            iterations = DEFAULT_ITERATIONS
        return MCTSAgent(name or "MCTS", iterations, time_limit, rng)
    raise ValueError(f"unknown agent kind: {kind!r} (expected one of {', '.join(KINDS)})")
