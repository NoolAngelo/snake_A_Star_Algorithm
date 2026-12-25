import unittest
from dataclasses import FrozenInstanceError

from coil.model import Board, Game, State, legal_moves


class BoardTests(unittest.TestCase):
    def test_rectangular_neighbors_are_immutable_and_never_wrap(self):
        walls = {5}
        board = Board(4, 3, walls)
        walls.clear()
        self.assertEqual(board.capacity, 11)
        self.assertEqual(board.neighbors[5], ())
        self.assertEqual(board.neighbors[3], (7, 2))
        self.assertEqual(board.neighbors[4], (8, 0))
        self.assertEqual(board.neighbors[6], (7, 10, 2))
        with self.assertRaises(FrozenInstanceError):
            board.cols = 7

    def test_invalid_inputs(self):
        for args in ((0, 5), (4, 3, {-1}), (4, 3, {12})):
            with self.assertRaises(ValueError):
                Board(*args)
        for args in ({"rows": 5}, {"cols": 5}, {"density": -0.01}, {"density": 0.21}):
            with self.assertRaises(ValueError):
                Game(seed=0, **args)

    def test_spawn_and_wall_counts_across_shapes_and_densities(self):
        for cols, rows in ((6, 6), (6, 7), (7, 12), (16, 7), (25, 25)):
            for density in (0, 0.03, 0.2):
                for seed in range(12):
                    game = Game(seed=seed, cols=cols, rows=rows, density=density)
                    board, state = game.board, game.state
                    self.assertEqual(len(board.walls), round(cols * rows * density))
                    self.assertTrue(board.walls.isdisjoint(state.body))
                    self.assertNotIn(state.food, board.walls)
                    self.assertNotIn(state.food, state.body)
                    head = rows // 2 * cols + cols // 2
                    self.assertEqual(state.body, (head, head - 1, head - 2, head - 3))
                    self.assertIn(head + 1, legal_moves(board, state))

    def test_no_single_obstruction_can_disconnect_the_generated_map(self):
        for cols, rows in ((6, 7), (17, 9), (25, 25)):
            board = Game(seed=87, cols=cols, rows=rows, density=0.2).board
            open_cells = set(range(cols * rows)) - board.walls
            for blocked in open_cells:
                unseen = open_cells - {blocked}
                stack = [unseen.pop()]
                while stack:
                    for neighbor in board.neighbors[stack.pop()]:
                        if neighbor in unseen:
                            unseen.remove(neighbor)
                            stack.append(neighbor)
                self.assertFalse(unseen)


class GameTests(unittest.TestCase):
    def setUp(self):
        self.game = Game(seed=17, cols=6, rows=6, density=0)

    def test_seed_reproduces_walls_and_food_sequence(self):
        first = Game(seed=345)
        second = Game(seed=345)
        self.assertEqual(first.board, second.board)
        self.assertEqual(first.state, second.state)
        for game in (first, second):
            old = game.state
            game.state = State(old.body, old.body[0] + 1)
            game.step(game.state.food)
        self.assertEqual(first.state, second.state)
        self.assertNotIn(first.state.food, first.state.body)
        self.assertNotIn(first.state.food, first.board.walls)

    def test_moving_into_the_tail_is_legal_except_for_a_u_turn(self):
        game = self.game
        game.state = State((7, 8, 14, 13), 0)
        self.assertIn(13, legal_moves(game.board, game.state))
        self.assertEqual(game.step(13), State((13, 7, 8, 14), 0, steps=1))
        self.assertNotIn(8, legal_moves(game.board, State((7, 8), 0)))

    def test_collisions_freeze_the_last_valid_position(self):
        game = self.game
        game.board = Board(6, 6, {0})
        for move in (None, 12, 5, 7, 0):
            old = game.state = State((6, 7, 13, 12, 18), 35)
            end = game.step(move)
            self.assertEqual(end.status, "lost")
            self.assertTrue(end.reason)
            self.assertEqual(end.body, old.body)
            self.assertEqual(end.steps, old.steps)
            self.assertEqual(legal_moves(game.board, end), ())
            self.assertIs(game.step(8), end)

    def test_last_two_meals_spawn_once_and_then_win(self):
        game = self.game
        path = tuple(y * 6 + (5 - x if y % 2 else x) for y in range(6) for x in range(6))
        game.state = State(path[2:], path[1], score=30)
        almost = game.step(1)
        self.assertEqual(almost, State(path[1:], 0, steps=1, score=31))
        won = game.step(0)
        self.assertEqual(won.status, "won")
        self.assertEqual(won.body, path)
        self.assertIsNone(won.food)
        self.assertEqual(won.score, 32)
        self.assertIs(game.step(None), won)
