import unittest

from coil.model import Board, Game, State, legal_moves
from coil.planner import Planner


class PlannerTests(unittest.TestCase):
    def check_food_route(self, board, state):
        """Replay a whole preview against the rules, including the growth step."""
        planner = Planner()
        plan = planner.plan(board, state)
        self.assertEqual(plan.strategy, "food")
        self.assertTrue(plan.reason)
        self.assertEqual(plan.path[-1], state.food)
        for i, move in enumerate(plan.path):
            self.assertIn(move, legal_moves(board, state))
            remaining = planner.plan(board, state)
            self.assertEqual(remaining.path, plan.path[i:])
            self.assertEqual(remaining.reason, plan.reason)
            self.assertEqual(remaining.expanded, plan.expanded)
            if move == state.food:
                self.assertEqual(i, len(plan.path) - 1)
                return State((move,) + state.body, None)
            state = State((move,) + state.body[:-1], state.food, state.steps + 1)

    def test_shortest_path_around_wall_on_rectangle(self):
        board = Board(6, 5, {2, 8, 14, 20})
        state = State((6, 0), 4)
        plan = Planner().plan(board, state)
        self.assertEqual(len(plan.path), 11)
        self.assertIn(26, plan.path)  # Only gap in the vertical wall.
        self.check_food_route(board, state)

    def test_tail_can_vacate_now_or_later(self):
        board = Board(4, 4)
        self.check_food_route(board, State((0, 1, 5, 4), 8))
        # Cell 8 is occupied on move one but is free on move two.
        self.check_food_route(board, State((0, 1, 5, 9, 8, 12), 13))

    def test_avoid_immediate_reverse_at_length_two(self):
        board = Board(4, 3)
        state = State((0, 1), 2)
        self.assertEqual(Planner().plan(board, state).path[0], 4)
        self.check_food_route(board, state)

    def test_enter_corner_from_another_direction_to_avoid_trap(self):
        board = Board(3, 3)
        state = State((1, 4, 5, 8), 2)
        # A direct meal pins the head between cells 1 and 5.
        self.assertFalse(legal_moves(board, State((2,) + state.body, 0)))
        self.assertIn("different approach", Planner().plan(board, state).reason)
        after = self.check_food_route(board, state)
        self.assertTrue(legal_moves(board, after))

    def test_reconsider_food_after_waiting_for_tail(self):
        board = Board(4, 3)
        state = State((1, 2, 6, 7, 3), 0)
        plan = Planner().plan(board, state)
        self.assertEqual((plan.strategy, plan.path), ("tail", (5,)))
        self.check_food_route(board, State((5, 1, 2, 6, 7), 0, steps=1))

    def test_no_escape_still_uses_legal_space(self):
        board = Board(4, 3)
        state = State((1, 2, 6, 10, 11, 7), 4)
        plan = Planner().plan(board, state)
        self.assertEqual(plan.strategy, "space")
        self.assertIn(plan.path[0], legal_moves(board, state))

    def test_cached_route_rejected_after_manual_detour(self):
        planner = Planner()
        board = Board(5, 4)
        start = State((6, 5, 0), 9)
        self.assertEqual(planner.plan(board, start).path, (7, 8, 9))
        detour = State((11, 6, 5), 9, steps=1)
        self.assertIn(planner.plan(board, detour).path[0], legal_moves(board, detour))

    def test_break_out_of_endless_tail_chase(self):
        # A four-cell loop with a dead-end meal: waiting is safe forever
        # but can never unlock a better route. Eventually take the point.
        board = Board(3, 3, {5, 7, 8})
        state = State((1, 0, 3, 4), 2)
        planner = Planner()
        self.assertEqual(planner.plan(board, state).strategy, "tail")
        for step in range(4 * board.capacity):
            move = planner.plan(board, state).path[0]
            self.assertIn(move, legal_moves(board, state))
            if move == state.food:
                self.assertIn("risks", planner.plan(board, state).reason)
                return
            state = State((move,) + state.body[:-1], state.food, step + 1)
        self.fail("The planner kept circling indefinitely")

    def test_end_states_and_last_meal(self):
        planner = Planner()
        board = Board(2, 2)
        last = State((0, 1, 3), 2)
        self.assertEqual(planner.plan(board, last).path, (2,))
        won = State((2, 0, 1, 3), None, status="won")
        self.assertEqual(planner.plan(board, won).strategy, "won")
        trapped = State((0, 1, 4, 3, 6), 2)
        self.assertEqual(planner.plan(Board(3, 3), trapped).strategy, "trapped")

    def test_seeded_runs_survive_and_make_progress(self):
        for seed in (0, 7, 42):
            game = Game(seed=seed)
            planner = Planner()
            for _ in range(1500):
                plan = planner.plan(game.board, game.state)
                self.assertIn(plan.path[0], legal_moves(game.board, game.state))
                game.step(plan.path[0])
            self.assertGreater(game.state.score, 40)
