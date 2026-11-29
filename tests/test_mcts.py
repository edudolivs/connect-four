import itertools
import random
import unittest

from connect_four.board import RED, YELLOW, Board
from connect_four.mcts import mcts
from connect_four.search import WIN_SCORE

# Fills columns 0-5 without a winner; only column 6 stays open.
SIX_COLUMNS_FULL = [3, 4, 2, 2, 1, 1, 5, 0, 2, 4, 3, 4, 0, 2, 4, 4, 5, 0, 5, 3, 1, 5, 3, 5, 3, 1, 1, 1, 0, 0, 2, 5, 0, 4, 3, 2]


def board_from(moves):
    board = Board()
    for col in moves:
        board.play(col)
    return board


class TestMcts(unittest.TestCase):
    def test_returns_a_legal_move(self):
        board = board_from([3, 3, 3, 3, 3, 3])  # column 3 full
        move = mcts(board, board.current_player, iterations=200, rng=random.Random(1)).move
        self.assertIn(move, board.legal_moves())

    def test_takes_a_win_in_one(self):
        board = board_from([0, 6, 1, 6, 2, 5])  # Red to move wins at column 3
        self.assertTrue(board.is_winning_move(3))
        self.assertEqual(mcts(board, RED, iterations=500, rng=random.Random(1)).move, 3)

    def test_blocks_a_loss_in_one(self):
        board = board_from([0, 6, 1, 6, 5, 6])  # Yellow threatens column 6
        self.assertTrue(board.is_winning_move(6, YELLOW))
        self.assertEqual(mcts(board, RED, iterations=2000, rng=random.Random(1)).move, 6)

    def test_single_legal_move(self):
        board = board_from(SIX_COLUMNS_FULL)
        self.assertIsNone(board.winner())
        self.assertEqual(board.legal_moves(), [6])
        self.assertEqual(mcts(board, board.current_player, iterations=10, rng=random.Random(1)).move, 6)

    def test_same_seed_same_result(self):
        a = mcts(Board(), RED, iterations=300, rng=random.Random(7))
        b = mcts(Board(), RED, iterations=300, rng=random.Random(7))
        self.assertEqual(a, b)

    def test_counts_iterations_and_restores_board(self):
        board = board_from([3, 2])
        before = board.key()
        result = mcts(board, RED, iterations=250, rng=random.Random(1))
        self.assertEqual(result.nodes, 250)
        self.assertGreaterEqual(result.depth, 1)
        self.assertEqual(board.key(), before)

    def test_time_limit_with_fake_clock(self):
        ticks = itertools.count(step=0.01)  # each clock read advances 10 ms
        result = mcts(Board(), RED, time_limit=0.1, rng=random.Random(1), clock=lambda: next(ticks))
        self.assertGreaterEqual(result.nodes, 1)
        self.assertLess(result.nodes, 20)

    def test_tiny_time_limit_still_moves(self):
        result = mcts(Board(), RED, time_limit=1e-9, rng=random.Random(1))
        self.assertEqual(result.nodes, 1)
        self.assertIn(result.move, range(7))

    def test_score_follows_the_win_rate(self):
        board = board_from([0, 6, 1, 6, 2, 5])
        self.assertGreater(mcts(board, RED, iterations=500, rng=random.Random(1)).score, WIN_SCORE // 2)

    def test_rejects_bad_budgets_and_terminal_boards(self):
        for kwargs in ({}, {"iterations": 0}, {"time_limit": 0}):
            with self.assertRaises(ValueError):
                mcts(Board(), RED, **kwargs)
        with self.assertRaises(ValueError):
            mcts(board_from([0, 6, 1, 6, 2, 5, 3]), YELLOW, iterations=10)
        with self.assertRaises(ValueError):  # Red is to move
            mcts(board_from([0, 6, 1, 6, 2, 5]), YELLOW, iterations=10)


if __name__ == "__main__":
    unittest.main()
