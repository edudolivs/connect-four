import itertools
import random
import unittest

from connect_four.agents import DEFAULT_DEPTH, AlphaBetaAgent, MinimaxAgent, make_agent
from connect_four.arena import format_result, run_match
from connect_four.board import RED, YELLOW, Board
from connect_four.search import WIN_SCORE, SearchTimeout, alphabeta, minimax


def board_from_moves(moves):
    """Play 0-based columns alternately, Red first. Cells are (row, col), row 0 = bottom."""
    board = Board()
    for col in moves:
        board.play(col)
    return board


def random_positions(count, seed=0, max_moves=20):
    """Reproducible non-terminal positions reached by random play."""
    rng = random.Random(seed)
    positions = []
    while len(positions) < count:
        board = Board()
        for _ in range(rng.randrange(max_moves)):
            board.play(rng.choice(board.legal_moves()))
            if board.is_terminal():
                break
        if not board.is_terminal():
            positions.append(board)
    return positions


class TestAlphaBetaMatchesMinimax(unittest.TestCase):
    def test_same_move_and_score_on_random_positions(self):
        for i, board in enumerate(random_positions(40, seed=1)):
            for depth in (1, 2, 3, 4):
                for player in (board.current_player,):
                    with self.subTest(position=i, depth=depth):
                        full = minimax(board, depth, player)
                        pruned = alphabeta(board, depth, player)
                        self.assertEqual((pruned.move, pruned.score), (full.move, full.score))
                        self.assertLessEqual(pruned.nodes, full.nodes)

    def test_same_score_from_the_other_side(self):
        # Searching for the player NOT to move (minimizing at the root) must agree too.
        for board in random_positions(10, seed=2):
            other = YELLOW if board.current_player == RED else RED
            self.assertEqual(alphabeta(board, 3, other).score, minimax(board, 3, other).score)

    def test_unordered_gives_same_score(self):
        for board in random_positions(10, seed=3):
            player = board.current_player
            self.assertEqual(
                alphabeta(board, 4, player, ordered=False).score, minimax(board, 4, player).score
            )

    def test_tactics(self):
        win = board_from_moves([0, 1, 0, 1, 0, 1])  # Red to move wins in column 0
        self.assertEqual(alphabeta(win, 3, RED).move, 0)
        self.assertEqual(alphabeta(win, 3, RED).score, WIN_SCORE + 2)
        block = board_from_moves([0, 1, 0, 2, 0])  # Yellow to move must block column 0
        self.assertEqual(alphabeta(block, 2, YELLOW).move, 0)
        double = board_from_moves([1, 6, 2, 6])  # column 3 makes a double threat
        self.assertEqual(alphabeta(double, 3, RED).move, 3)

    def test_leaves_board_unchanged(self):
        board = board_from_moves([3, 3, 2, 4, 2])
        alphabeta(board, 4, board.current_player)
        self.assertEqual(board, board_from_moves([3, 3, 2, 4, 2]))
        self.assertEqual(board.moves_played, 5)

    def test_edge_cases(self):
        finished = board_from_moves([0, 1, 0, 1, 0, 1, 0])
        result = alphabeta(finished, 3, YELLOW)
        self.assertIsNone(result.move)
        self.assertLessEqual(result.score, -WIN_SCORE)
        leaf = alphabeta(board_from_moves([3]), 0, RED, evaluate_fn=lambda b, p: 42)
        self.assertEqual((leaf.move, leaf.score, leaf.nodes), (None, 42, 1))
        with self.assertRaises(ValueError):
            alphabeta(Board(), -1, RED)


class TestPruningGain(unittest.TestCase):
    def test_far_fewer_nodes_than_minimax(self):
        board = Board()
        full = minimax(board, 5, RED).nodes
        pruned = alphabeta(board, 5, RED).nodes
        self.assertLess(pruned * 5, full)  # at least 5x fewer nodes at depth 5

    def test_center_first_ordering_helps(self):
        board = Board()
        ordered = alphabeta(board, 6, RED).nodes
        unordered = alphabeta(board, 6, RED, ordered=False).nodes
        self.assertLess(ordered, unordered)


class TestTranspositionTable(unittest.TestCase):
    def test_same_score_as_minimax(self):
        for i, board in enumerate(random_positions(30, seed=5)):
            for depth in (1, 2, 3, 4) if i >= 5 else (1, 2, 3, 4, 5):
                with self.subTest(position=i, depth=depth):
                    player = board.current_player
                    self.assertEqual(alphabeta(board, depth, player, table={}).score, minimax(board, depth, player).score)

    def test_same_score_from_the_other_side(self):
        for board in random_positions(10, seed=6):
            other = YELLOW if board.current_player == RED else RED
            self.assertEqual(alphabeta(board, 3, other, table={}).score, minimax(board, 3, other).score)

    def test_chosen_move_is_worth_the_best_score(self):
        # Ties may be broken differently from minimax, but the move must be one of the best.
        for i, board in enumerate(random_positions(20, seed=7)):
            with self.subTest(position=i):
                player = board.current_player
                result = alphabeta(board, 4, player, table={})
                board.play(result.move)
                try:
                    self.assertEqual(minimax(board, 3, player).score, result.score)
                finally:
                    board.undo()

    def test_table_saves_nodes(self):
        boards = random_positions(5, seed=8, max_moves=14)
        with_table = sum(alphabeta(b, 6, b.current_player, table={}).nodes for b in boards)
        without = sum(alphabeta(b, 6, b.current_player).nodes for b in boards)
        self.assertLess(with_table, without)

    def test_stop_raises_and_leaves_board_unchanged(self):
        board = board_from_moves([3, 3, 2, 4])
        before = (board.key(), board.moves_played, board.current_player)
        calls = iter(range(10_000))
        with self.assertRaises(SearchTimeout):
            alphabeta(board, 6, RED, table={}, stop=lambda: next(calls) >= 50)  # stops deep in the tree
        self.assertEqual((board.key(), board.moves_played, board.current_player), before)


class TestAlphaBetaAgent(unittest.TestCase):
    def test_plays_as_well_as_minimax_with_fewer_nodes(self):
        # The transposition table may break ties differently, but the move is always one of the best.
        for i, board in enumerate(random_positions(8, seed=4)):
            with self.subTest(position=i):
                mm, ab = MinimaxAgent(depth=3), AlphaBetaAgent(depth=3)
                mm.choose_move(board)
                player = board.current_player
                board.play(ab.choose_move(board))
                try:
                    self.assertEqual(minimax(board, 2, player).score, mm.last_result.score)
                finally:
                    board.undo()
                self.assertLessEqual(ab.last_result.nodes, mm.last_result.nodes)

    def test_make_agent(self):
        agent = make_agent("alphabeta", depth=5)
        self.assertIsInstance(agent, AlphaBetaAgent)
        self.assertEqual((agent.name, agent.depth), ("AlphaBeta", 5))
        with self.assertRaises(ValueError):
            AlphaBetaAgent(depth=0)


class TestTimedAgent(unittest.TestCase):
    def test_fixed_depth_agent_reports_its_depth(self):
        agent = AlphaBetaAgent(depth=3)
        agent.choose_move(board_from_moves([3, 2, 3, 3, 4, 2]))
        self.assertEqual(agent.last_result.depth, 3)

    def test_time_limit_switches_to_iterative_deepening(self):
        ticks = itertools.count()
        agent = AlphaBetaAgent(depth=None, time_limit=500, clock=lambda: next(ticks))
        board = board_from_moves([3, 2, 3, 3, 4, 2])
        self.assertIn(agent.choose_move(board), board.legal_moves())
        self.assertGreater(agent.last_result.depth, 1)

    def test_depth_caps_iterative_deepening(self):
        agent = AlphaBetaAgent(depth=2, time_limit=10**9, clock=itertools.count().__next__)
        agent.choose_move(board_from_moves([3, 2, 3, 3, 4, 2]))
        self.assertEqual(agent.last_result.depth, 2)

    def test_needs_a_depth_or_a_time_limit(self):
        with self.assertRaises(ValueError):
            AlphaBetaAgent(depth=None)
        with self.assertRaises(ValueError):
            AlphaBetaAgent(time_limit=0)

    def test_make_agent_with_time(self):
        agent = make_agent("alphabeta", depth=None, time_limit=0.5)
        self.assertEqual((agent.depth, agent.time_limit), (None, 0.5))
        self.assertEqual(make_agent("alphabeta", depth=6, time_limit=0.5).depth, 6)
        self.assertEqual(make_agent("alphabeta", depth=None).depth, DEFAULT_DEPTH)
        self.assertEqual(make_agent("minimax", depth=None, time_limit=0.5).depth, DEFAULT_DEPTH)


class TestMatchMetrics(unittest.TestCase):
    def test_moves_time_and_nodes_are_recorded(self):
        result = run_match("alphabeta", "greedy", 4, seed=1, depth=2)
        ab, greedy = result.metrics
        self.assertEqual(ab.moves + greedy.moves, result.total_moves)
        self.assertTrue(ab.searched)
        self.assertGreater(ab.avg_nodes, 1)
        self.assertFalse(greedy.searched)
        self.assertEqual(greedy.nodes, 0)
        self.assertGreater(ab.seconds, 0)
        self.assertGreaterEqual(ab.max_seconds, ab.avg_seconds)

    def test_fake_clock_gives_exact_times(self):
        ticks = iter(range(10_000))
        result = run_match("random", "random", 2, seed=1, clock=lambda: next(ticks))
        for m in result.metrics:
            self.assertEqual(m.avg_seconds, 1.0)  # each choose_move spans exactly one tick
            self.assertEqual(m.max_seconds, 1.0)

    def test_alphabeta_and_minimax_tie_with_same_moves(self):
        # Same depth, same evaluation, deterministic play: mirrored games, identical choices.
        result = run_match("alphabeta", "minimax", 2, seed=1, depth=3)
        self.assertEqual(result.totals(0)["wins"], result.totals(1)["wins"])
        ab, mm = result.metrics
        self.assertLess(ab.avg_nodes, mm.avg_nodes)

    def test_depth_is_recorded(self):
        result = run_match("alphabeta", "greedy", 2, seed=1, depth=None, time_limit=0.01)
        self.assertGreaterEqual(result.metrics[0].avg_depth, 1)
        self.assertIn("avg depth", format_result(result))
        self.assertEqual(run_match("minimax", "random", 1, seed=1, depth=2).metrics[0].avg_depth, 2)

    def test_format_shows_metrics(self):
        text = format_result(run_match("alphabeta", "random", 2, seed=1, depth=2))
        self.assertIn("per move", text)
        self.assertIn("avg nodes", text)
        lines = text.splitlines()
        random_row = [line for line in lines if line.startswith("random") and "ms" in line][0]
        self.assertTrue(random_row.rstrip().endswith("-"))  # random does not search


if __name__ == "__main__":
    unittest.main()
