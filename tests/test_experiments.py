import json
import tempfile
import unittest
from pathlib import Path

from connect_four.board import Board
from connect_four.experiments import depth_vs_time, main, mid_game_positions, save, search_cost
from connect_four.search import WIN_SCORE, iterative_deepening


class ExperimentsTest(unittest.TestCase):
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
