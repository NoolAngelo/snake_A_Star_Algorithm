"""The README example doubles as a contract between the CLI and the planner."""

import io
import sys
import unittest
from contextlib import redirect_stderr
from types import SimpleNamespace
from unittest.mock import Mock, patch

from coil.__main__ import main
from coil.model import legal_moves
from coil.session import Run, Settings


class ReplayTests(unittest.TestCase):
    def test_desktop_cli_routes_replay_without_opening_a_window(self):
        play = Mock()
        with patch.dict(sys.modules, {"coil.app": SimpleNamespace(play=play)}):
            main(["--seed", "418213", "--at-step", "934"])
            play.assert_called_once_with(Settings(418213), None, False, at_step=934)
            main(["--mode", "circuit", "--at-step", "0"])
            play.assert_called_with(Settings(0, "circuit"), None, False, at_step=0)

    def test_invalid_replay_fails_before_importing_pygame(self):
        for args in (
            ["--headless"],
            ["--mode", "manual"],
            ["--at-step", "-1"],
            ["--at-step", "10001"],
        ):
            stderr = io.StringIO()
            with (
                self.subTest(args=args),
                redirect_stderr(stderr),
                self.assertRaises(SystemExit) as stop,
            ):
                main(["--at-step", "1", *args])
            self.assertEqual(stop.exception.code, 2)
            self.assertIn("--at-step", stderr.getvalue())

    def test_documented_route_meets_the_moving_tail(self):
        run = Run(Settings(418213))
        for _ in range(934):
            run.step()
        path = run.plan.path
        self.assertEqual((run.state.score, len(path)), (50, 28))
        # The first sixteen cells are already clear. The seventeenth still
        # belongs to the snake and will be the tail just before entry.
        self.assertTrue(set(path[:16]).isdisjoint(run.state.body))
        self.assertEqual(path[16], 137)
        self.assertEqual(run.state.body[-17], path[16])
        for i, cell in enumerate(path):
            if i == 16:
                self.assertEqual(run.state.body[-1], cell)
            self.assertIn(cell, legal_moves(run.board, run.state))
            self.assertEqual(run.step().body[0], cell)
        self.assertEqual(run.state.score, 51)
