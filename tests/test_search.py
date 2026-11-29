import itertools
import unittest

from connect_four.board import COLS, RED, YELLOW, Board
from connect_four.search import WIN_SCORE, alphabeta, iterative_deepening, minimax


def board_from_moves(moves):
    """Play 0-based columns alternately, Red first. Cells are (row, col), row 0 = bottom."""
    board = Board()
    for col in moves:
        board.play(col)
    return board


class TestMinimax(unittest.TestCase):
    def test_finds_win_in_one(self):
        # Red: (0,0) (1,0) (2,0). Red to move.
        board = board_from_moves([0, 1, 0, 1, 0, 1])
        result = minimax(board, 1, RED)
        self.assertEqual(result.move, 0)
        self.assertGreaterEqual(result.score, WIN_SCORE)

    def test_faster_win_scores_higher(self):
        # Same position searched deeper: the win comes with 2 plies to spare.
        board = board_from_moves([0, 1, 0, 1, 0, 1])
        result = minimax(board, 3, RED)
        self.assertEqual(result.move, 0)
        self.assertEqual(result.score, WIN_SCORE + 2)

    def test_blocks_immediate_threat(self):
        # Red: (0,0) (1,0) (2,0). Yellow to move must block column 0.
        board = board_from_moves([0, 1, 0, 2, 0])
        self.assertEqual(minimax(board, 2, YELLOW).move, 0)

    def test_sets_up_double_threat(self):
        # Red: (0,1) (0,2). Playing column 3 threatens both (0,0) and (0,4): a forced win in 3 plies.
        board = board_from_moves([1, 6, 2, 6])
        result = minimax(board, 3, RED)
        self.assertEqual(result.move, 3)
        self.assertGreaterEqual(result.score, WIN_SCORE)

    def test_leaves_board_unchanged(self):
        moves = [3, 3, 2, 4, 2]
        board = board_from_moves(moves)
        minimax(board, 3, board.current_player)
        self.assertEqual(board, board_from_moves(moves))
        self.assertEqual(board.moves_played, len(moves))

    def test_node_count_includes_root(self):
        self.assertEqual(minimax(Board(), 1, RED).nodes, 1 + COLS)
        self.assertEqual(minimax(Board(), 2, RED).nodes, 1 + COLS + COLS**2)

    def test_finished_game_has_no_move(self):
        board = board_from_moves([0, 1, 0, 1, 0, 1, 0])  # Red already won
        result = minimax(board, 3, YELLOW)
        self.assertIsNone(result.move)
        self.assertLessEqual(result.score, -WIN_SCORE)

    def test_depth_zero_is_the_heuristic(self):
        result = minimax(board_from_moves([3]), 0, RED, evaluate_fn=lambda b, p: 42)
        self.assertEqual((result.move, result.score, result.nodes), (None, 42, 1))

    def test_negative_depth_raises(self):
        with self.assertRaises(ValueError):
            minimax(Board(), -1, RED)

    def test_result_reports_its_depth(self):
        self.assertEqual(minimax(Board(), 2, RED).depth, 2)
        self.assertEqual(alphabeta(Board(), 3, RED).depth, 3)


def ticking_clock():
    """Fake clock: every reading is one unit later, so a time limit is a budget of clock reads
    (the search reads the clock once per node)."""
    ticks = itertools.count()
    return lambda: next(ticks)


MIDGAME = [3, 2, 3, 3, 4, 2]  # Red to move, no forced result within 7 plies


class TestIterativeDeepening(unittest.TestCase):
    def test_reaches_max_depth_with_the_fixed_depth_score(self):
        board = board_from_moves(MIDGAME)
        result = iterative_deepening(board, RED, time_limit=10**9, max_depth=5, clock=ticking_clock())
        self.assertEqual(result.depth, 5)
        self.assertEqual(result.score, alphabeta(board, 5, RED).score)
        self.assertEqual(board, board_from_moves(MIDGAME))

    def test_without_time_limit_searches_to_max_depth(self):
        board = board_from_moves(MIDGAME)
        result = iterative_deepening(board, RED, max_depth=4)
        self.assertEqual((result.depth, result.score), (4, alphabeta(board, 4, RED).score))
        self.assertLess(result.nodes, alphabeta(board, 4, RED).nodes)  # ordering from shallower passes

    def test_timeout_keeps_the_last_complete_depth(self):
        board = board_from_moves(MIDGAME)
        result = iterative_deepening(board, RED, time_limit=400, clock=ticking_clock())
        self.assertGreaterEqual(result.depth, 1)
        self.assertLess(result.depth, 8)
        self.assertEqual(result.score, alphabeta(board, result.depth, RED).score)
        self.assertIn(result.move, board.legal_moves())
        self.assertEqual(board, board_from_moves(MIDGAME))  # the aborted search restored the board

    def test_always_returns_a_move_even_when_time_is_up(self):
        board = board_from_moves(MIDGAME)
        result = iterative_deepening(board, RED, time_limit=1, clock=ticking_clock())
        self.assertEqual(result.depth, 1)
        self.assertIn(result.move, board.legal_moves())

    def test_stops_early_on_a_forced_result(self):
        board = board_from_moves([0, 1, 0, 1, 0, 1])  # Red to move wins in column 0
        result = iterative_deepening(board, RED, time_limit=10**9, clock=ticking_clock())
        self.assertEqual((result.move, result.depth), (0, 1))
        self.assertGreaterEqual(result.score, WIN_SCORE)

    def test_depth_never_exceeds_the_empty_cells(self):
        moves = []
        for a, b in ((0, 1), (2, 3), (4, 5)):
            moves += [a, b, a, b, a, b, b, a, b, a, b, a]
        board = board_from_moves(moves + [6] * 5)  # one empty cell left, no winner
        self.assertEqual(board.moves_played, 41)
        result = iterative_deepening(board, board.current_player, time_limit=10**9, clock=ticking_clock())
        self.assertEqual((result.move, result.depth), (6, 1))

    def test_counts_nodes_of_every_iteration(self):
        board = board_from_moves(MIDGAME)
        result = iterative_deepening(board, RED, time_limit=10**9, max_depth=3, clock=ticking_clock())
        self.assertGreater(result.nodes, alphabeta(board, 3, RED).nodes)

    def test_limits_must_be_positive(self):
        with self.assertRaises(ValueError):
            iterative_deepening(Board(), RED, time_limit=0)
        with self.assertRaises(ValueError):
            iterative_deepening(Board(), RED, max_depth=0)


if __name__ == "__main__":
    unittest.main()
