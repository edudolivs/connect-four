import random
import unittest

from connect_four.agents import GreedyAgent, RandomAgent, make_agent
from connect_four.arena import MAX_OPENING, format_result, random_opening, run_match
from connect_four.board import RED, YELLOW
from connect_four.evaluate import DEFAULT_WEIGHTS, Weights
from connect_four.game import run_game


class TestRunGame(unittest.TestCase):
    def test_bots_finish_a_game(self):
        rng = random.Random(3)
        moves = []
        board = run_game(RandomAgent(rng=rng), GreedyAgent(rng=rng), on_move=lambda b, p, c: moves.append(c))
        self.assertTrue(board.is_terminal())
        self.assertEqual(len(moves), board.moves_played)

    def test_opening_is_played_before_the_agents(self):
        rng = random.Random(3)
        moves = []
        board = run_game(
            RandomAgent(rng=rng), RandomAgent(rng=rng), on_move=lambda b, p, c: moves.append(c), opening=[3, 3, 0]
        )
        self.assertEqual((board.cell(0, 3), board.cell(1, 3), board.cell(0, 0)), (RED, YELLOW, RED))
        self.assertEqual(len(moves), board.moves_played - 3)  # on_move only sees the agents' moves


class TestOpenings(unittest.TestCase):
    def test_random_opening_is_legal_and_reproducible(self):
        opening = random_opening(random.Random(1), 8)
        self.assertEqual(len(opening), 8)
        self.assertEqual(opening, random_opening(random.Random(1), 8))
        self.assertEqual(random_opening(random.Random(1), 0), ())

    def test_each_opening_is_played_once_from_each_side(self):
        result = run_match("alphabeta", "alphabeta", 6, seed=3, depth=2, opening=4)
        self.assertEqual(len(result.openings), 3)  # one per pair of games
        self.assertTrue(all(len(o) == 4 for o in result.openings))
        self.assertGreater(len(set(result.openings)), 1)
        again = run_match("alphabeta", "alphabeta", 6, seed=3, depth=2, opening=4)
        self.assertEqual((again.openings, again.stats), (result.openings, result.stats))

    def test_odd_game_count_uses_a_last_unpaired_opening(self):
        self.assertEqual(len(run_match("random", "random", 5, seed=1, opening=2).openings), 3)

    def test_no_opening_by_default(self):
        self.assertEqual(run_match("random", "random", 2, seed=1).openings, [()])


class TestRunMatch(unittest.TestCase):
    def test_mcts_beats_random(self):
        result = run_match("mcts", "random", 20, seed=1, options_a={"iterations": 200})
        self.assertGreaterEqual(result.totals(0)["wins"], 18)
        self.assertTrue(result.metrics[0].searched)

    def test_totals_add_up_and_sides_alternate(self):
        result = run_match("random", "random", 21, seed=5)
        for i in (0, 1):
            self.assertEqual(sum(result.totals(i).values()), 21)
        self.assertEqual(sum(result.stats[0]["red"].values()), 11)  # A is Red in games 0, 2, ..., 20
        self.assertEqual(sum(result.stats[0]["yellow"].values()), 10)
        self.assertEqual(result.totals(0)["wins"], result.totals(1)["losses"])
        self.assertEqual(result.totals(0)["draws"], result.totals(1)["draws"])

    def test_same_seed_same_result(self):
        a = run_match("greedy", "random", 30, seed=11)
        b = run_match("greedy", "random", 30, seed=11)
        self.assertEqual(a.stats, b.stats)
        self.assertEqual(a.total_moves, b.total_moves)

    def test_seed_is_recorded_when_not_given(self):
        self.assertIsInstance(run_match("random", "random", 1).seed, int)

    def test_greedy_beats_random(self):
        result = run_match("greedy", "random", 200, seed=42)
        self.assertGreater(result.totals(0)["wins"], 180)

    def test_minimax_beats_random(self):
        result = run_match("minimax", "random", 10, seed=1, depth=3)
        self.assertGreaterEqual(result.totals(0)["wins"], 9)

    def test_rejects_humans_and_bad_counts(self):
        with self.assertRaises(ValueError):
            run_match("human", "random", 10)
        with self.assertRaises(ValueError):
            run_match("random", "random", 0)

    def test_weights_follow_their_side(self):
        # Deterministic agents: swapping the weights between A and B swaps the results exactly.
        other = Weights(center=0, two=6)
        one = run_match("alphabeta", "alphabeta", 2, seed=1, depth=2, options_a={"weights": other})
        two = run_match("alphabeta", "alphabeta", 2, seed=1, depth=2, options_b={"weights": other})
        self.assertEqual(one.stats[0], two.stats[1])
        self.assertEqual(one.stats[1], two.stats[0])

    def test_depth_follows_its_side(self):
        result = run_match("alphabeta", "alphabeta", 2, seed=1, depth=1, opening=4, options_b={"depth": 3})
        self.assertEqual(result.metrics[0].avg_depth, 1.0)
        self.assertGreater(result.metrics[1].avg_depth, 1.0)

    def test_unknown_option_is_an_error(self):
        with self.assertRaises(TypeError):
            run_match("alphabeta", "random", 2, seed=1, options_a={"dept": 3})

    def test_make_agent_takes_weights(self):
        self.assertEqual(make_agent("minimax", weights=Weights(center=9)).weights, Weights(center=9))
        self.assertEqual(make_agent("alphabeta").weights, DEFAULT_WEIGHTS)

    def test_format_shows_opening(self):
        text = format_result(run_match("random", "random", 2, seed=1, opening=2))
        self.assertIn("random vs random: 2 games, sides alternate, 2 random opening moves, seed 1", text)
        self.assertIn("moves after the 2-move opening", text)

    def test_opening_length_is_bounded(self):
        # 42 moves fill the board, so no opening that long exists; it must be refused, not searched forever.
        self.assertEqual(len(run_match("random", "random", 1, seed=1, opening=MAX_OPENING).openings[0]), 41)
        for bad in (-1, MAX_OPENING + 1):
            with self.assertRaises(ValueError):
                run_match("random", "random", 2, opening=bad)

    def test_game_length_counts_only_agent_moves(self):
        result = run_match("random", "random", 4, seed=2, opening=6)
        self.assertEqual(result.total_moves, sum(m.moves for m in result.metrics))

    def test_format_result(self):
        text = format_result(run_match("greedy", "greedy", 4, seed=1))
        self.assertIn("greedy vs greedy: 4 games, sides alternate, seed 1", text)
        self.assertIn("greedy (A)", text)
        self.assertIn("greedy (B)", text)
        self.assertIn("avg length:", text)


if __name__ == "__main__":
    unittest.main()
