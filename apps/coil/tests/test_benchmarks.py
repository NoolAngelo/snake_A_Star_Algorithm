import unittest
from contextlib import redirect_stderr, redirect_stdout
from dataclasses import replace
from io import StringIO
from unittest.mock import patch

from benchmarks import compare as benchmark
from coil.model import Board, Game, State

HEADER = "seed,old_steps,old_score,old_stop,legal_moves_at_old_stop,new_steps,new_score,new_stop\n"
ROW = "0,1,0,limit,3,1,0,limit\n"


class BenchmarkTests(unittest.TestCase):
    def test_one_seed_distinguishes_no_path_from_loss(self):
        with patch.object(benchmark, "LIMIT", 1326):
            result = benchmark.compare(0)
        self.assertEqual(result, (0, 1325, 72, "no path", 3, 1326, 72, "limit"))

    def test_unmatched_starts_are_rejected_before_moving(self):
        old = Game(seed=0)
        other_food = Game(seed=0)
        other_food.state = replace(old.state, food=313)
        for second, reason in [(Game(seed=1), "starting boards"), (other_food, "initial states")]:
            with (
                patch.object(benchmark.Settings, "game", side_effect=[old, second]),
                self.assertRaisesRegex(ValueError, reason),
            ):
                benchmark.compare(0)
            self.assertEqual(old.state.steps, 0)

    def test_win_on_final_allowed_move_takes_priority_over_limit(self):
        games = [Game(seed=0), Game(seed=0)]
        for game in games:
            game.board = Board(2, 2)
            game.state = State((2, 3, 1), 0)
        with (
            patch.object(benchmark.Settings, "game", side_effect=games),
            patch.object(benchmark, "LIMIT", 1),
        ):
            self.assertEqual(benchmark.compare(0), (0, 1, 1, "won", 0, 1, 1, "won"))

    def test_collision_is_a_loss(self):
        with (
            patch.object(benchmark, "static_route", return_value=[-1]),
            patch.object(benchmark, "LIMIT", 1),
        ):
            self.assertEqual(benchmark.compare(0).old_stop, "lost")

    def run_cli(self, *args, reference=""):
        out, err = StringIO(), StringIO()
        with (
            patch.object(benchmark, "SEEDS", range(1)),
            patch.object(benchmark, "LIMIT", 1),
            patch.object(benchmark, "REFERENCE") as path,
            redirect_stdout(out),
            redirect_stderr(err),
        ):
            path.name = "comparison.csv"
            path.open.return_value = StringIO(reference)
            code = benchmark.main(list(args))
        return code, out.getvalue(), err.getvalue()

    def test_default_output_is_plain_csv(self):
        self.assertEqual(self.run_cli(), (0, HEADER + ROW, ""))

    def test_check_parses_quoted_cells_and_crlf_and_reports_new_results(self):
        reference = (HEADER + ROW).replace("limit", '"limit"').replace("\n", "\r\n")
        code, out, err = self.run_cli("--check", reference=reference)
        self.assertEqual((code, err), (0, ""))
        self.assertIn("averaged 0.0 points", out)
        self.assertIn("cap on 1/1", out)
        self.assertIn("legal moves on 0/1", out)

    def test_mismatch_is_actionable_and_nonzero(self):
        for reference, detail in [
            ("wrong header\n", "header"),
            (HEADER, "seed rows"),
            (HEADER + ROW + ROW, "seed rows"),
            (HEADER + "0,1\n", "columns"),
            (HEADER + ROW.replace("3,1,0", "3,1,9"), "seed 0, new_score"),
        ]:
            with self.subTest(detail=detail):
                code, out, err = self.run_cli("--check", reference=reference)
                self.assertNotEqual(code, 0)
                self.assertEqual(out, "")
                self.assertIn(detail, err)
