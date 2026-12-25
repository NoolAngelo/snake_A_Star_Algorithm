import os
import unittest

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"

import pygame

from games.snake_game_manual import Game


class ManualGameInputTests(unittest.TestCase):
    def test_quit_keys_exit_from_menu(self):
        for key in (pygame.K_q, pygame.K_ESCAPE):
            with self.subTest(key=key):
                game = Game()
                event = pygame.event.Event(pygame.KEYDOWN, key=key)
                self.assertFalse(game.handle_input(event))


if __name__ == "__main__":
    unittest.main()
