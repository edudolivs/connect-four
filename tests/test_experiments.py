import json
import math
import tempfile
import unittest
from collections import Counter
from pathlib import Path

from connect_four.board import Board
from connect_four.experiments import (
    depth_ladder, depth_vs_time, main, mid_game_positions, save, score_and_error, search_cost, time_ladder,
)
from connect_four.search import WIN_SCORE, iterative_deepening


class ExperimentsTest(unittest.TestCase):
    def test_score_and_error(self):
        score, error = score_and_error(Counter(wins=1, losses=1))
        self.assertEqual(score, 0.5)
        self.assertAlmostEqual(error, 0.5 / math.sqrt(2))
        self.assertEqual(score_and_error(Counter(wins=3)), (1.0, 0.0))

    def test_depth_ladder_shape(self):
        results = depth_ladder(games_per_pair=2, max_depth=2, opening=2, seed=1)["results"]
        self.assertEqual(results["players"], ["random", "greedy", "ab1", "ab2"])
        score = results["score"]
        for i in range(4):
            self.assertIsNone(score[i][i])
            for j in range(4):
                if i != j:
                    self.assertAlmostEqual(score[i][j] + score[j][i], 1)
        self.assertIsNone(results["avg_nodes"][0])
        self.assertGreater(results["avg_nodes"][2], 0)

    def test_time_ladder_rows(self):
        rows = time_ladder(games=2, budgets=(0.01,), opening=2, seed=1)["results"]
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["wins"] + rows[0]["draws"] + rows[0]["losses"], 2)
        self.assertTrue(0 <= rows[0]["alphabeta_score"] <= 1)

    def test_positions_are_quiet_and_reproducible(self):
        first = mid_game_positions(3, seed=1, check_depth=4)
        self.assertEqual(first, mid_game_positions(3, seed=1, check_depth=4))
        for moves in first:
            self.assertTrue(8 <= len(moves) <= 14)
            board = Board()
            for col in moves:
                board.play(col)
            result = iterative_deepening(board, board.current_player, max_depth=4)
            self.assertLess(abs(result.score), WIN_SCORE)

    def test_search_cost_rows(self):
        data = search_cost(positions=2, max_depth=3, minimax_max_depth=2, unordered_max_depth=3, seed=1)
        self.assertEqual(data["params"]["seed"], 1)
        rows = {(r["variant"], r["depth"]): r for r in data["results"]}
        expected = {("minimax", d) for d in (1, 2)}
        expected |= {(v, d) for v in ("alphabeta_unordered", "alphabeta", "deepening") for d in (1, 2, 3)}
        self.assertEqual(set(rows), expected)
        for depth in (1, 2):
            self.assertLessEqual(rows[("alphabeta", depth)]["avg_nodes"], rows[("minimax", depth)]["avg_nodes"])

    def test_depth_vs_time_rows(self):
        data = depth_vs_time(positions=1, budgets=(0.01,), seed=1)
        self.assertEqual({r["agent"] for r in data["results"]}, {"alphabeta", "mcts"})
        self.assertEqual(len(data["results"]), 2)
        for row in data["results"]:
            self.assertGreaterEqual(row["avg_depth"], 1)
            self.assertGreaterEqual(row["avg_nodes"], 1)

    def test_save_adds_meta(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = save("x", {"params": {}, "results": []}, Path(tmp))
            data = json.loads(path.read_text())
        self.assertEqual(data["meta"]["name"], "x")
        self.assertEqual(data["results"], [])
        self.assertIn("date", data["meta"])

    def test_only_rejects_unknown_names(self):
        with self.assertRaises(SystemExit):
            main(["--only", "nope"])


if __name__ == "__main__":
    unittest.main()
