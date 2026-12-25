import json
import subprocess
import sys
import unittest
from pathlib import Path

from coil.controls import Controls
from coil.session import SPEEDS, Run, Settings


class InputTests(unittest.TestCase):
    def test_two_fast_turns_cannot_reverse_or_skip_a_corner(self):
        run = Run(Settings(0, "manual", density=0))
        start = run.state.body[0]
        self.assertFalse(run.turn((-1, 0)))
        self.assertTrue(run.turn((0, -1)))
        self.assertFalse(run.turn((0, 1)))
        self.assertTrue(run.turn((-1, 0)))
        self.assertFalse(run.turn((0, 1)))
        self.assertEqual(run.step().body[0], start - 25)
        self.assertEqual(run.step().body[0], start - 26)

    def test_manual_requires_a_valid_start_and_freezes_on_loss(self):
        c = Controls(Settings(10, "manual", density=0), speed=10)
        c.steer((-1, 0))
        c.advance(0.1)
        self.assertTrue(c.ready)
        self.assertEqual(c.run.state.steps, 0)
        c.steer((1, 0))
        for _ in range(14):
            c.advance(0.1)
        self.assertTrue(c.ended)
        self.assertEqual(c.run.state.reason, "Hit the boundary")
        old = c.run.state
        c.action("step")
        c.advance(20)
        self.assertIs(c.run.state, old)
        c.action("play")
        self.assertTrue(c.ready)
        self.assertEqual(c.run.state.steps, 0)

    def test_replay_regenerates_same_route_state_and_preserves_per_mode_best(self):
        c = Controls(Settings(29))
        for _ in range(250):
            c.action("step")
        old = c.run.state, c.run.plan
        self.assertGreater(c.best[c.mode], 0)
        c.action("restart")
        self.assertEqual(c.run.state.score, 0)
        self.assertEqual(c.best[c.mode], old[0].score)
        for _ in range(250):
            c.action("step")
        self.assertEqual((c.run.state, c.run.plan), old)
        c.action("circuit")
        self.assertEqual(c.run.board.capacity, 576)
        self.assertEqual(c.best[c.mode], 0)
        c.action("shuffle")
        self.assertNotEqual(c.run.settings.seed, 29)

    def test_pause_step_help_and_speed_are_independent(self):
        c = Controls(Settings(123), speed=10)
        c.advance(0.05)
        self.assertEqual(c.run.state.steps, 0)
        c.advance(0.05)
        self.assertEqual(c.run.state.steps, 1)
        c.action("step")
        c.advance(4)
        self.assertEqual(c.run.state.steps, 2)
        c.action("help")
        c.action("restart")
        c.action("play")
        c.action("help")
        self.assertTrue(c.paused)
        c.action("play")
        self.assertEqual(c.blend, 1)
        c.advance(0.1)
        self.assertEqual(c.run.state.steps, 3)
        for command, expected in (("faster", SPEEDS[-1]), ("slower", SPEEDS[0])):
            for _ in range(35):
                c.action(command)
            self.assertEqual(c.speed, expected)
        c.action("route")
        self.assertFalse(c.route)

    def test_seed_edit_accepts_six_digits_and_cancels_without_changing_the_run(self):
        c = Controls(Settings(16))
        initial = c.run
        c.action("seed")
        for char in "01234xyz567":
            c.edit_seed(char)
        c.advance(0.1)
        self.assertEqual(initial.state.steps, 0)
        self.assertEqual(c.seed_input, "012345")
        c.edit_seed("cancel")
        self.assertIs(c.run, initial)
        self.assertTrue(c.active)
        c.action("seed")
        for char in "0091":
            c.edit_seed(char)
        c.edit_seed("delete")
        c.edit_seed("apply")
        self.assertEqual(c.run.settings.seed, 9)
        self.assertEqual(c.run.state, Run(Settings(9)).state)


class CommandLineTests(unittest.TestCase):
    def cli(self, *args):
        # -S keeps third-party packages, including pygame, out of the interpreter.
        return subprocess.run(
            [sys.executable, "-B", "-S", "-m", "coil", "--headless", *args],
            cwd=Path(__file__).resolve().parents[1],
            capture_output=True,
            text=True,
            check=False,
            timeout=15,
        )

    def test_headless_outputs_machine_readable_runs_with_replayable_seeds(self):
        result = self.cli("--seed", "999999", "--runs", "2", "--steps", "150")
        self.assertEqual(result.returncode, 0, result.stderr)
        records = [json.loads(line) for line in result.stdout.splitlines()]
        self.assertEqual([row["seed"] for row in records], [999999, 0])
        self.assertTrue(all(r["result"] == "limit" and r["steps"] == 150 for r in records))

    def test_invalid_options_exit_cleanly(self):
        for args in [
            ("--mode", "manual"),
            ("--steps", "0"),
            ("--density", "nan"),
            ("--mode", "circuit", "--rows", "7", "--cols", "7"),
        ]:
            with self.subTest(args=args):
                result = self.cli(*args)
                self.assertEqual(result.returncode, 2)
                self.assertNotIn("Traceback", result.stderr)
