import unittest

from coil.circuit import CircuitPlanner
from coil.model import Board, Game, State


class CircuitTests(unittest.TestCase):
    def test_wins_across_seeds_sizes_and_orientations(self):
        # Cover both sweep directions, transposition, a tail on the edge
        # and one full run on the playable preset.
        cases = [(6, 6), (7, 6), (6, 7), (9, 8), (8, 13)]
        runs = [(cols, rows, seed) for cols, rows in cases for seed in range(5)]
        for cols, rows, seed in runs + [(24, 24, 0)]:
            with self.subTest(cols=cols, rows=rows, seed=seed):
                game = Game(cols=cols, rows=rows, density=0, seed=seed)
                board = game.board
                planner = CircuitPlanner(board, game.state)
                last_meal = 0
                while game.state.status == "running":
                    plan = planner.plan(board, game.state)
                    score = game.state.score
                    state = game.step(plan.path[0])
                    self.assertLess(state.steps - last_meal, board.capacity)
                    if state.score > score:
                        last_meal = state.steps
                self.assertEqual(game.state.status, "won")
                self.assertEqual(game.state.score, board.capacity - 4)
                self.assertEqual(len(set(game.state.body)), board.capacity)
                end = planner.plan(board, game.state)
                self.assertEqual((end.path, end.strategy), ((), "won"))

    def test_preview_matches_future_steps_and_stops_at_food(self):
        game = Game(cols=8, rows=9, density=0, seed=27)
        planner = CircuitPlanner(game.board, game.state)
        remaining = ()
        while game.state.status == "running":
            plan = planner.plan(game.board, game.state)
            self.assertEqual(plan.path[: len(remaining)], remaining)
            self.assertNotIn(game.state.food, plan.path[:-1])
            game.step(plan.path[0])
            remaining = plan.path[1:]
        self.assertEqual(game.state.status, "won")

    def test_direct_shortcut(self):
        board = Board(6, 6)
        state = State(body=(21, 20, 19, 18), food=27)
        plan = CircuitPlanner(board, state).plan(board, state)
        self.assertEqual((plan.path, plan.strategy), ((27,), "shortcut"))

    def test_neck_is_not_a_vacating_tail_for_two_segments(self):
        board = Board(6, 6)
        state = State(body=(0, 6), food=1)
        plan = CircuitPlanner(board, state).plan(board, state)
        self.assertEqual(plan.path, (1,))

    def test_rejects_incompatible_boards_and_starting_body(self):
        for board in (Board(7, 7), Board(6, 6, frozenset({9})), Board(1, 6)):
            with self.assertRaises(ValueError):
                CircuitPlanner(board, State(body=(3, 2, 1, 0), food=4))
        with self.assertRaises(ValueError):
            CircuitPlanner(Board(6, 6), State(body=(0, 6, 12, 13, 7), food=4))
