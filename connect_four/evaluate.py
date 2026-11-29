"""Heuristic for non-terminal positions: 4-cell windows, center column and odd/even row threats."""

from __future__ import annotations

from dataclasses import dataclass

from .board import COLS, CONNECT, EMPTY, RED, ROWS, YELLOW, Board, other

Cell = tuple[int, int]


@dataclass(frozen=True)
class Weights:
    """Points per feature, kept as parameters so they can be tuned in experiments.

    A *threat* is an empty cell that would complete four in a row, with an empty cell below it
    (a threat that can be played right now is tactics, left to the search and to ``three``).
    As columns fill up, the first player (Red) tends to get the odd rows (1, 3, 5 counting from
    the bottom, row indexes 0, 2, 4) and Yellow the even ones, so a threat on its owner's rows is
    "good" and one on the other rows "bad". The threat terms default to 0, so ``Weights()`` is the
    plain window heuristic of step 3 (``BASELINE_WEIGHTS``).
    """

    three: int = 5  # own window with 3 pieces and 1 empty cell
    two: int = 2  # own window with 2 pieces and 2 empty cells
    opp_three: int = 4  # opponent window with 3 pieces and 1 empty cell (subtracted)
    center: int = 3  # per own piece in the center column
    good_threat: int = 0  # own threat on own parity rows
    bad_threat: int = 0  # own threat on the other rows
    opp_good_threat: int = 0  # opponent threat on the opponent's parity rows (subtracted)
    opp_bad_threat: int = 0  # opponent threat on the other rows (subtracted)


BASELINE_WEIGHTS = Weights()
REFINED_WEIGHTS = Weights(good_threat=12, bad_threat=4, opp_good_threat=15, opp_bad_threat=4)
HEURISTICS = {"baseline": BASELINE_WEIGHTS, "refined": REFINED_WEIGHTS}
DEFAULT_WEIGHTS = REFINED_WEIGHTS
CENTER_COL = COLS // 2
# Row index parity (row % 2) of each player's good rows: Red 0, 2, 4; Yellow 1, 3, 5.
GOOD_PARITY = {RED: 0, YELLOW: 1}


def _windows() -> tuple[tuple[Cell, ...], ...]:
    """Every line of four cells on the board: 24 horizontal, 21 vertical, 12 + 12 diagonal."""
    windows = []
    for dr, dc in ((0, 1), (1, 0), (1, 1), (1, -1)):
        for row in range(ROWS):
            for col in range(COLS):
                cells = tuple((row + i * dr, col + i * dc) for i in range(CONNECT))
                if all(0 <= r < ROWS and 0 <= c < COLS for r, c in cells):
                    windows.append(cells)
    return tuple(windows)


WINDOWS = _windows()


def _effective(board: Board, mine: set[Cell], theirs: set[Cell]) -> tuple[set[Cell], set[Cell]]:
    """Keep threats that are not playable yet and have no opponent threat lower in their column.

    A lower opponent threat comes first: nobody can safely play under it, so the column never
    reaches the threat above. Threats on the same cell both count.
    """
    mine = {(r, c) for r, c in mine if r > board.height(c)}
    theirs = {(r, c) for r, c in theirs if r > board.height(c)}
    lowest_mine = _lowest_per_column(mine)
    lowest_theirs = _lowest_per_column(theirs)
    mine_kept = {(r, c) for r, c in mine if r <= lowest_theirs.get(c, ROWS)}
    theirs_kept = {(r, c) for r, c in theirs if r <= lowest_mine.get(c, ROWS)}
    return mine_kept, theirs_kept


def _lowest_per_column(cells: set[Cell]) -> dict[int, int]:
    lowest: dict[int, int] = {}
    for r, c in cells:
        if r < lowest.get(c, ROWS):
            lowest[c] = r
    return lowest


def _scan(board: Board, player: int) -> tuple[int, int, int, set[Cell], set[Cell]]:
    """One pass over the windows: own threes and twos, opponent threes, and the threat cells."""
    opponent = other(player)
    threes = twos = opp_threes = 0
    mine: set[Cell] = set()
    theirs: set[Cell] = set()
    for window in WINDOWS:
        pieces = [board.cell(r, c) for r, c in window]
        own = pieces.count(player)
        opp = pieces.count(opponent)
        if opp == 0:
            if own == 3:
                threes += 1
                mine.add(window[pieces.index(EMPTY)])
            elif own == 2:
                twos += 1
        elif own == 0 and opp == 3:
            opp_threes += 1
            theirs.add(window[pieces.index(EMPTY)])
    return threes, twos, opp_threes, mine, theirs


def threats(board: Board) -> dict[int, set[Cell]]:
    """Threats that count for each player: not playable yet and not under-cut by the opponent."""
    _, _, _, red, yellow = _scan(board, RED)
    red, yellow = _effective(board, red, yellow)
    return {RED: red, YELLOW: yellow}


def evaluate(board: Board, player: int, weights: Weights = DEFAULT_WEIGHTS) -> int:
    """Score the position from ``player``'s point of view (positive = good for ``player``)."""
    threes, twos, opp_threes, mine, theirs = _scan(board, player)
    score = (
        weights.center * sum(board.cell(row, CENTER_COL) == player for row in range(ROWS))
        + weights.three * threes
        + weights.two * twos
        - weights.opp_three * opp_threes
    )
    if (mine or theirs) and (
        weights.good_threat or weights.bad_threat or weights.opp_good_threat or weights.opp_bad_threat
    ):
        mine, theirs = _effective(board, mine, theirs)
        good = GOOD_PARITY[player]
        opp_good = GOOD_PARITY[other(player)]
        for r, _ in mine:
            score += weights.good_threat if r % 2 == good else weights.bad_threat
        for r, _ in theirs:
            score -= weights.opp_good_threat if r % 2 == opp_good else weights.opp_bad_threat
    return score
