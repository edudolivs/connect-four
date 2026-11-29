"""Batch matches between bots, alternating who plays first."""

from __future__ import annotations

import random
import time
from collections import Counter
from dataclasses import dataclass, field
from typing import Callable

from .agents import BOT_KINDS, DEFAULT_DEPTH, Agent, make_agent
from .board import COLS, RED, ROWS, YELLOW, Board
from .game import run_game

OUTCOMES = ("wins", "draws", "losses")
ROLES = ("red", "yellow")
# At 42 moves the board is full, so a longer opening could never be found.
MAX_OPENING = ROWS * COLS - 1


@dataclass
class MoveMetrics:
    """Per-player cost of choosing moves over a match (doc section 5 metrics)."""

    moves: int = 0
    seconds: float = 0.0
    max_seconds: float = 0.0
    nodes: int = 0
    depth: int = 0  # sum of the depths searched (iterative deepening: depth completed)
    searched: bool = False  # True when the agent reports search nodes (minimax, alphabeta, mcts)

    def record(self, seconds: float, nodes: int | None, depth: int = 0) -> None:
        self.moves += 1
        self.seconds += seconds
        self.max_seconds = max(self.max_seconds, seconds)
        if nodes is not None:
            self.nodes += nodes
            self.depth += depth
            self.searched = True

    @property
    def avg_seconds(self) -> float:
        return self.seconds / self.moves if self.moves else 0.0

    @property
    def avg_nodes(self) -> float:
        return self.nodes / self.moves if self.moves else 0.0

    @property
    def avg_depth(self) -> float:
        return self.depth / self.moves if self.moves else 0.0


class _Measured:
    """Wraps an agent to time each ``choose_move`` and read its search node count."""

    def __init__(self, agent: Agent, metrics: MoveMetrics, clock: Callable[[], float]) -> None:
        self._agent = agent
        self._metrics = metrics
        self._clock = clock
        self.name = agent.name
        self.is_human = agent.is_human

    def choose_move(self, board: Board) -> int:
        start = self._clock()
        col = self._agent.choose_move(board)
        elapsed = self._clock() - start
        last = getattr(self._agent, "last_result", None)
        if last is None:
            self._metrics.record(elapsed, None)
        else:
            self._metrics.record(elapsed, last.nodes, last.depth)
        return col


@dataclass
class MatchResult:
    kind_a: str
    kind_b: str
    games: int
    seed: int
    opening: int = 0  # random moves played before the agents take over
    total_moves: int = 0  # moves chosen by the agents (opening moves not counted)
    # openings[k]: the moves shared by games 2k and 2k+1 (one with each side as Red).
    openings: list[tuple[int, ...]] = field(default_factory=list)
    # stats[i][role] counts outcomes for player i (0 = A, 1 = B) when playing that role.
    stats: list[dict[str, Counter]] = field(
        default_factory=lambda: [{role: Counter() for role in ROLES} for _ in range(2)]
    )
    # metrics[i]: time and search nodes per move for player i.
    metrics: list[MoveMetrics] = field(default_factory=lambda: [MoveMetrics(), MoveMetrics()])

    def totals(self, i: int) -> Counter:
        return self.stats[i]["red"] + self.stats[i]["yellow"]

    @property
    def avg_length(self) -> float:
        return self.total_moves / self.games if self.games else 0.0


def random_opening(rng: random.Random, plies: int) -> tuple[int, ...]:
    """``plies`` random legal moves that do not end the game."""
    while True:
        board = Board()
        moves = []
        for _ in range(plies):
            col = rng.choice(board.legal_moves())
            board.play(col)
            moves.append(col)
            if board.is_terminal():
                break
        if not board.is_terminal():
            return tuple(moves)


def run_match(
    kind_a: str,
    kind_b: str,
    games: int,
    seed: int | None = None,
    depth: int | None = DEFAULT_DEPTH,
    on_game: Callable[[int, MatchResult], None] | None = None,
    clock: Callable[[], float] = time.perf_counter,
    opening: int = 0,
    time_limit: float | None = None,
    options_a: dict | None = None,
    options_b: dict | None = None,
) -> MatchResult:
    """Play ``games`` games between two bot kinds. A plays Red in even games, B in odd ones.

    Without a seed one is picked and recorded, so every run can be reproduced.
    ``depth`` is the search depth; ``time_limit`` makes alphabeta players use iterative deepening and gives mcts players
    a time budget (``depth`` then caps alphabeta; results then depend on machine speed).
    ``options_a``/``options_b`` are extra ``make_agent`` options for one side (e.g. ``weights``,
    used by ``tune.py``) and override the shared ``depth``/``time_limit``.
    With ``opening=N`` each pair of games (2k, 2k+1) starts from the same N random moves, once with
    each side as Red, so deterministic agents still play varied, fair games (with an odd ``games``
    the last opening is played once).
    ``on_game(done, result)`` runs after each game with the number of games finished and the
    partial result (e.g. for a progress bar). Each player's time per move (and search nodes, for
    search agents) goes in ``metrics``.
    """
    for kind in (kind_a, kind_b):
        if kind not in BOT_KINDS:
            raise ValueError(f"batch matches need bots ({', '.join(BOT_KINDS)}), got {kind!r}")
    if games < 1:
        raise ValueError("games must be at least 1")
    if not 0 <= opening <= MAX_OPENING:
        raise ValueError(f"opening must be between 0 and {MAX_OPENING}")
    if seed is None:
        seed = random.randrange(1_000_000)

    rng = random.Random(seed)
    # A separate stream, so openings do not change the moves of random/greedy players.
    opening_rng = random.Random(f"opening-{seed}")
    result = MatchResult(kind_a, kind_b, games, seed, opening)
    shared = {"depth": depth, "time_limit": time_limit}
    agent_a = _Measured(make_agent(kind_a, rng=rng, **{**shared, **(options_a or {})}), result.metrics[0], clock)
    agent_b = _Measured(make_agent(kind_b, rng=rng, **{**shared, **(options_b or {})}), result.metrics[1], clock)

    for game in range(games):
        a_is_red = game % 2 == 0
        if a_is_red:
            result.openings.append(random_opening(opening_rng, opening))
        red, yellow = (agent_a, agent_b) if a_is_red else (agent_b, agent_a)
        board = run_game(red, yellow, opening=result.openings[-1])
        result.total_moves += board.moves_played - opening
        winner = board.winner()
        for i in (0, 1):
            plays_red = (i == 0) == a_is_red
            color = RED if plays_red else YELLOW
            if winner is None:
                outcome = "draws"
            else:
                outcome = "wins" if winner == color else "losses"
            result.stats[i]["red" if plays_red else "yellow"][outcome] += 1
        if on_game:
            on_game(game + 1, result)
    return result


def format_result(result: MatchResult) -> str:
    names = [result.kind_a, result.kind_b]
    if names[0] == names[1]:
        names = [f"{names[0]} (A)", f"{names[1]} (B)"]
    width = max(12, *(len(n) + 2 for n in names))

    def row(label: str, counts: Counter, pct: bool) -> str:
        cells = "".join(f"{counts[o]:>8}" for o in OUTCOMES)
        total = sum(counts[o] for o in OUTCOMES)
        rate = f"{100 * counts['wins'] / total:>7.1f}%" if pct and total else ""
        return f"{label:<{width}}{cells}{rate}".rstrip()

    opening = f"{result.opening} random opening moves, " if result.opening else ""
    lines = [
        f"{result.kind_a} vs {result.kind_b}: {result.games} game{'s' if result.games != 1 else ''}, "
        f"sides alternate, {opening}seed {result.seed}",
        f"{'':<{width}}{'wins':>8}{'draws':>8}{'losses':>8}{'win%':>8}",
    ]
    for i, name in enumerate(names):
        lines.append(row(name, result.totals(i), pct=True))
        lines.append(row("  as Red", result.stats[i]["red"], pct=False))
        lines.append(row("  as Yellow", result.stats[i]["yellow"], pct=False))
    after = f" after the {result.opening}-move opening" if result.opening else ""
    lines.append(f"avg length: {result.avg_length:.1f} moves{after}")
    lines.append("")
    lines.append(f"{'per move':<{width}}{'avg time':>11}{'max time':>11}{'avg nodes':>12}{'avg depth':>11}")
    for name, m in zip(names, result.metrics):
        nodes = f"{m.avg_nodes:,.0f}" if m.searched else "-"
        depth = f"{m.avg_depth:.1f}" if m.searched else "-"
        lines.append(
            f"{name:<{width}}{format_ms(m.avg_seconds):>11}{format_ms(m.max_seconds):>11}{nodes:>12}{depth:>11}"
        )
    return "\n".join(lines)


def format_ms(seconds: float) -> str:
    ms = seconds * 1000
    return f"{ms:.2f} ms" if ms < 10 else f"{ms:,.0f} ms"
