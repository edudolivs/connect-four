import contextlib
import io
import unittest

from connect_four.__main__ import main
from connect_four.menu import Menu


def run_menu(answers, seed=0, depth=2, prompts=None):
    """Run the menu on scripted answers; returns what it printed. Prompts go to ``prompts``."""
    out = []
    it = iter(answers)

    def answer(prompt):
        if prompts is not None:
            prompts.append(prompt)
        return next(it)

    Menu(input_fn=answer, print_fn=out.append, color=False, delay=0, seed=seed, depth=depth).run()
    return "\n".join(out)


class TestMenu(unittest.TestCase):
    def test_quit(self):
        self.assertIn("Connect Four", run_menu(["q"]))

    def test_watch_greedy_vs_greedy(self):
        out = run_menu(["1", "3", "greedy", "q"])
        self.assertTrue("wins!" in out or "draw" in out)
        self.assertIn("[Greedy] played column", out)

    def test_human_vs_greedy(self):
        # Human Red stacks column 1; greedy Yellow must block the fourth piece.
        answers = ["1", "1", "3"] + ["1"] * 3 + ["7"] * 18 + ["q"]
        out = run_menu(answers)
        self.assertIn("Yellow (O) [Greedy] played column 1", out)

    def test_batch(self):
        out = run_menu(["2", "greedy", "2", "20", "q"])
        self.assertIn("greedy vs random: 20 games", out)

    def test_batch_passes_iterations_to_mcts(self):
        out = []
        answers = iter(["2", "mcts", "random", "2", "q"])
        Menu(input_fn=lambda _: next(answers), print_fn=out.append, color=False, delay=0, seed=0,
             depth=2, iterations=50).run()
        row = next(line for line in "\n".join(out).splitlines() if line.startswith("mcts ") and "ms" in line)
        self.assertEqual(row.split()[-2], "50")  # avg nodes = iterations per move

    def test_batch_uses_same_numbers_as_single_game(self):
        out = run_menu(["2", "3", "3", "5", "q"])
        self.assertIn("greedy vs greedy: 5 games", out)

    def test_batch_default_game_count(self):
        out = run_menu(["2", "2", "2", "", "q"])
        self.assertIn("random vs random: 100 games", out)

    def test_invalid_input_asks_again(self):
        # Bad menu choice; then a batch where "human", "9" and "1" (human) are refused as bots,
        # and "0" / "abc" are refused as game counts.
        out = run_menu(["x", "2", "human", "9", "1", "2", "3", "0", "abc", "1", "q"])
        self.assertIn("Please choose 1, 2 or q.", out)
        self.assertEqual(out.count("Please choose one of: 2 random, 3 greedy, 4 minimax, 5 alphabeta, 6 mcts."), 3)
        self.assertEqual(out.count("Please type a whole number of at least 1."), 2)
        self.assertIn("random vs greedy: 1 game,", out)

    def test_search_batch_asks_for_random_opening(self):
        prompts = []
        out = run_menu(["2", "5", "5", "4", "2", "q"], prompts=prompts)
        self.assertIn("alphabeta vs alphabeta: 4 games, sides alternate, 2 random opening moves", out)
        self.assertIn("Random opening moves [0]: ", prompts)

    def test_menu_refuses_too_long_opening(self):
        out = run_menu(["2", "5", "2", "2", "42", "1", "q"])
        self.assertIn("Please type a whole number from 0 to 41.", out)
        self.assertIn("1 random opening moves", out)

    def test_bot_batch_without_search_skips_opening(self):
        prompts = []
        run_menu(["2", "greedy", "2", "4", "q"], prompts=prompts)
        self.assertFalse(any("opening" in p for p in prompts))


class TestCommandLine(unittest.TestCase):
    def run_main(self, argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                code = main(argv)
            except SystemExit as exc:
                code = exc.code
        return code, out.getvalue(), err.getvalue()

    def test_batch_from_flags(self):
        code, out, _ = self.run_main(["--red", "greedy", "--yellow", "random", "--games", "10", "--seed", "3"])
        self.assertEqual(code, 0)
        self.assertIn("greedy vs random: 10 games, sides alternate, seed 3", out)

    def test_batch_rejects_human(self):
        code, _, err = self.run_main(["--red", "human", "--yellow", "random", "--games", "10"])
        self.assertEqual(code, 2)
        self.assertIn("--games needs --red and --yellow set to bots", err)

    def test_batch_needs_both_players(self):
        code, _, _ = self.run_main(["--games", "10"])
        self.assertEqual(code, 2)

    def test_minimax_batch_from_flags(self):
        code, out, _ = self.run_main(
            ["--red", "minimax", "--yellow", "random", "--games", "2", "--seed", "1", "--depth", "2"]
        )
        self.assertEqual(code, 0)
        self.assertIn("minimax vs random: 2 games", out)

    def test_search_batch_with_opening(self):
        code, out, _ = self.run_main(
            ["--red", "alphabeta", "--yellow", "alphabeta", "--games", "4", "--opening", "2", "--seed", "1", "--depth", "2"]
        )
        self.assertEqual(code, 0)
        self.assertIn("alphabeta vs alphabeta: 4 games, sides alternate, 2 random opening moves, seed 1", out)

    def test_opening_above_the_maximum_is_refused(self):
        code, _, err = self.run_main(["--red", "random", "--yellow", "random", "--games", "2", "--opening", "42"])
        self.assertEqual(code, 2)
        self.assertIn("--opening must be between 0 and 41", err)

    def test_timed_batch(self):
        code, out, _ = self.run_main(["--red", "alphabeta", "--yellow", "random", "--games", "2", "--time", "0.01", "--seed", "1"])
        self.assertEqual(code, 0)
        self.assertIn("avg depth", out)

    def test_time_must_be_positive(self):
        code, _, err = self.run_main(["--red", "alphabeta", "--yellow", "random", "--time", "0"])
        self.assertEqual(code, 2)
        self.assertIn("--time must be positive", err)

    def test_mcts_batch_with_iterations(self):
        code, out, _ = self.run_main(
            ["--red", "mcts", "--yellow", "random", "--games", "2", "--iterations", "50", "--seed", "1"]
        )
        self.assertEqual(code, 0)
        self.assertIn("mcts vs random: 2 games", out)

    def test_iterations_must_be_positive(self):
        code, _, err = self.run_main(["--red", "mcts", "--yellow", "random", "--iterations", "0"])
        self.assertEqual(code, 2)
        self.assertIn("--iterations must be at least 1", err)

    def test_opening_is_for_batches(self):
        code, _, err = self.run_main(["--red", "greedy", "--yellow", "random", "--opening", "2"])
        self.assertEqual(code, 2)
        self.assertIn("--opening only applies to batches", err)
        code, _, err = self.run_main(["--red", "greedy", "--yellow", "random", "--games", "2", "--opening", "-1"])
        self.assertEqual(code, 2)

    def test_rejects_depth_below_one(self):
        code, _, err = self.run_main(["--red", "minimax", "--yellow", "random", "--depth", "0"])
        self.assertEqual(code, 2)
        self.assertIn("--depth must be at least 1", err)

    def test_single_bot_game_from_flags(self):
        code, out, _ = self.run_main(["--red", "greedy", "--yellow", "random", "--delay", "0", "--seed", "1"])
        self.assertEqual(code, 0)
        self.assertTrue("wins!" in out or "draw" in out)


if __name__ == "__main__":
    unittest.main()
