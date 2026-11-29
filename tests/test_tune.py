import contextlib
import io
import unittest

from connect_four.arena import MatchResult
from connect_four.evaluate import Weights
from connect_four.tune import candidates, main, score_of, tune


def fake_result(games, wins, draws=0):
    result = MatchResult("alphabeta", "alphabeta", games, seed=0)
    result.stats[0]["red"].update(wins=wins, draws=draws, losses=games - wins - draws)
    return result


def fake_match(score_for):
    """A match function whose candidate (side A) scores ``score_for(candidate, champion)``."""
    calls = []

    def match(kind_a, kind_b, games, seed, depth, **options):
        calls.append(options)
        wins = round(score_for(options["options_a"]["weights"], options["options_b"]["weights"]) * games)
        return fake_result(games, wins)

    return match, calls


class TestTune(unittest.TestCase):
    def test_candidates(self):
        self.assertEqual(candidates(0), [1])
        self.assertEqual(candidates(1), [0, 2])
        self.assertEqual(candidates(3), [2, 4])
        self.assertEqual(candidates(12), [6, 18])

    def test_score_counts_draws_as_half(self):
        self.assertEqual(score_of(fake_result(10, wins=5, draws=2)), 0.6)

    def test_adopts_candidates_that_clear_the_threshold(self):
        match, _ = fake_match(lambda cand, champ: 0.7 if cand.center > champ.center else 0.5)
        lines = []
        best = tune(Weights(center=3), fields=("center",), rounds=3, games=10, match_fn=match, report=lines.append)
        self.assertEqual(best.center, 9)  # 3 -> 4 -> 6 -> 9, one step per round
        self.assertEqual(sum("adopted" in line for line in lines), 3)
        self.assertIn("champion: Weights(", lines[-1])

    def test_stops_when_a_round_changes_nothing(self):
        match, calls = fake_match(lambda cand, champ: 0.5)
        start = Weights(center=3)
        self.assertEqual(tune(start, fields=("center",), rounds=5, games=10, match_fn=match, report=lambda _: None), start)
        self.assertEqual(len(calls), 2)  # one round: candidates 2 and 4

    def test_each_trial_gets_fresh_openings(self):
        seeds = []

        def match(kind_a, kind_b, games, seed, depth, **options):
            seeds.append(seed)
            self.assertEqual(options["opening"], 4)
            return fake_result(games, games // 2)

        tune(Weights(), fields=("center", "two"), rounds=1, games=10, opening=4, seed=100, match_fn=match, report=lambda _: None)
        self.assertEqual(len(set(seeds)), len(seeds))

    def test_command_line_validation(self):
        for argv, message in ((["--fields", ","], "--fields needs at least one weight"),
                              (["--opening", "-1"], "--opening must be between 0 and 41")):
            err = io.StringIO()
            with contextlib.redirect_stderr(err), self.assertRaises(SystemExit) as exit_:
                main(argv)
            self.assertEqual(exit_.exception.code, 2)
            self.assertIn(message, err.getvalue())

    def test_command_line_smoke(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            code = main(["--depth", "1", "--games", "2", "--fields", "center", "--rounds", "1", "--seed", "1"])
        self.assertEqual(code, 0)
        self.assertIn("champion: Weights(", out.getvalue())


if __name__ == "__main__":
    unittest.main()
