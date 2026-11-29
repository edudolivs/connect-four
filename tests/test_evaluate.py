import unittest

from connect_four.board import RED, YELLOW, Board
from connect_four.evaluate import (
    BASELINE_WEIGHTS,
    DEFAULT_WEIGHTS,
    HEURISTICS,
    REFINED_WEIGHTS,
    WINDOWS,
    Weights,
    evaluate,
    threats,
)


def board_from_moves(moves):
    """Play 0-based columns alternately, Red first. Cells are (row, col), row 0 = bottom."""
    board = Board()
    for col in moves:
        board.play(col)
    return board


# Only the threat terms, so a test sees exactly one feature.
NO_FEATURES = Weights(three=0, two=0, opp_three=0, center=0)


def only(**fields):
    return Weights(**{**NO_FEATURES.__dict__, **fields})


# Row 2 (third row, odd): Red threat at (2,3), cell below it empty -> good parity for Red.
#   row 2: R R R .
#   row 1: R Y Y .
#   row 0: Y R Y .
RED_ODD = [1, 0, 0, 2, 0, 1, 1, 2, 2]

# Row 1 (second row, even): Red threat at (1,3), cell below it empty -> bad parity for Red.
#   row 1: R R R .
#   row 0: Y Y R .  ... Y in column 6
RED_EVEN = [2, 0, 0, 1, 1, 6, 2]

# The same shape with colours swapped: Yellow threat at (1,3), good parity for Yellow.
YELLOW_EVEN = [6, 2, 0, 0, 1, 1, 6, 2]

# Red three on the bottom row: the threat at (0,3) is playable right now.
RED_PLAYABLE = [0, 6, 1, 6, 2]

# Yellow threat at (1,3) sits below Red's threat at (2,3): Red's never comes into play.
#   row 2: R R R .
#   row 1: Y Y Y .
#   row 0: R Y R .
CANCELLED = [0, 0, 2, 1, 0, 1, 1, 2, 2]


class TestEvaluate(unittest.TestCase):
    def test_window_count(self):
        # 24 horizontal + 21 vertical + 12 per diagonal direction.
        self.assertEqual(len(WINDOWS), 69)

    def test_empty_board_is_neutral(self):
        for weights in (BASELINE_WEIGHTS, REFINED_WEIGHTS):
            self.assertEqual(evaluate(Board(), RED, weights), 0)
            self.assertEqual(evaluate(Board(), YELLOW, weights), 0)

    def test_center_piece_beats_edge_piece(self):
        center, edge = board_from_moves([3]), board_from_moves([0])
        self.assertGreater(evaluate(center, RED, BASELINE_WEIGHTS), evaluate(edge, RED, BASELINE_WEIGHTS))

    def test_three_scores_more_than_two(self):
        # Red on row 0: columns 0-1 vs 0-1-2 (Yellow stacks column 6 meanwhile).
        two = board_from_moves([0, 6, 1, 6])
        three = board_from_moves([0, 6, 1, 6, 2])
        self.assertGreater(evaluate(three, RED, BASELINE_WEIGHTS), evaluate(two, RED, BASELINE_WEIGHTS))

    def test_good_for_red_is_bad_for_yellow(self):
        board = board_from_moves([0, 6, 1, 6, 2])  # Red has an open three on row 0
        for weights in (BASELINE_WEIGHTS, REFINED_WEIGHTS):
            self.assertGreater(evaluate(board, RED, weights), 0)
            self.assertLess(evaluate(board, YELLOW, weights), 0)

    def test_weights_are_parameters(self):
        board = board_from_moves([3])
        self.assertEqual(evaluate(board, RED, Weights(center=10)), 10)
        self.assertEqual(evaluate(board, RED, Weights(center=0)), 0)


class TestThreats(unittest.TestCase):
    def test_threat_with_empty_cell_below(self):
        self.assertEqual(threats(board_from_moves(RED_ODD)), {RED: {(2, 3)}, YELLOW: set()})
        self.assertEqual(threats(board_from_moves(RED_EVEN)), {RED: {(1, 3)}, YELLOW: set()})
        self.assertEqual(threats(board_from_moves(YELLOW_EVEN)), {RED: set(), YELLOW: {(1, 3)}})

    def test_playable_threat_is_left_to_the_search(self):
        self.assertEqual(threats(board_from_moves(RED_PLAYABLE)), {RED: set(), YELLOW: set()})

    def test_threat_above_a_lower_opponent_threat_is_cancelled(self):
        self.assertEqual(threats(board_from_moves(CANCELLED)), {RED: set(), YELLOW: {(1, 3)}})

    def test_red_prefers_odd_rows(self):
        weights = only(good_threat=7, bad_threat=1)
        self.assertEqual(evaluate(board_from_moves(RED_ODD), RED, weights), 7)
        self.assertEqual(evaluate(board_from_moves(RED_EVEN), RED, weights), 1)

    def test_yellow_prefers_even_rows(self):
        weights = only(good_threat=7, bad_threat=1)
        self.assertEqual(evaluate(board_from_moves(YELLOW_EVEN), YELLOW, weights), 7)

    def test_opponent_threats_are_subtracted_by_their_parity(self):
        weights = only(opp_good_threat=7, opp_bad_threat=1)
        self.assertEqual(evaluate(board_from_moves(RED_ODD), YELLOW, weights), -7)
        self.assertEqual(evaluate(board_from_moves(RED_EVEN), YELLOW, weights), -1)
        self.assertEqual(evaluate(board_from_moves(YELLOW_EVEN), RED, weights), -7)

    def test_cancelled_threat_scores_nothing(self):
        weights = only(good_threat=7, bad_threat=7)
        self.assertEqual(evaluate(board_from_moves(CANCELLED), RED, weights), 0)


class TestPresets(unittest.TestCase):
    def test_baseline_is_the_step_3_heuristic(self):
        self.assertEqual(BASELINE_WEIGHTS, Weights(three=5, two=2, opp_three=4, center=3))
        self.assertEqual(
            (BASELINE_WEIGHTS.good_threat, BASELINE_WEIGHTS.bad_threat,
             BASELINE_WEIGHTS.opp_good_threat, BASELINE_WEIGHTS.opp_bad_threat),
            (0, 0, 0, 0),
        )

    def test_refined_rewards_a_good_threat(self):
        board = board_from_moves(RED_ODD)
        self.assertGreater(evaluate(board, RED, REFINED_WEIGHTS), evaluate(board, RED, BASELINE_WEIGHTS))

    def test_named_heuristics(self):
        self.assertEqual(HEURISTICS, {"baseline": BASELINE_WEIGHTS, "refined": REFINED_WEIGHTS})
        self.assertEqual(DEFAULT_WEIGHTS, REFINED_WEIGHTS)


if __name__ == "__main__":
    unittest.main()
