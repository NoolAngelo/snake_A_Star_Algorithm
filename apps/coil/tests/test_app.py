"""Use SDL's in-memory drivers. No real window or audio device is opened."""

import importlib.util
import os
import unittest
from unittest.mock import patch

from coil.controls import Controls
from coil.session import SPEEDS, Settings


@unittest.skipUnless(importlib.util.find_spec("pygame"), "pygame-ce is optional for engine tests")
class DisplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        env = patch.dict(os.environ, SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy")
        env.start()
        cls.addClassCleanup(env.stop)
        from coil import app, ui

        cls.ui, cls.app, cls.pg = ui, app, app.pg
        cls.pg.display.init()
        cls.pg.font.init()
        cls.addClassCleanup(cls.pg.quit)
        cls.addClassCleanup(app.clear_type_cache)

    def setUp(self):
        self.c = Controls(Settings(17))
        self.game = self.app.App(self.c)
        self.pg.event.clear()

    def key(self, key, char=""):
        self.game.handle(self.pg.event.Event(self.pg.KEYDOWN, key=key, unicode=char))

    def click(self, name):
        vp = self.game.window.viewport
        x, y = self.ui.BUTTONS[name].center
        pos = round(vp.x + x * vp.w / self.ui.SIZE[0]), round(vp.y + y * vp.h / self.ui.SIZE[1])
        self.game.handle(self.pg.event.Event(self.pg.MOUSEBUTTONDOWN, button=1, pos=pos))

    def test_window_transform_and_button_controls(self):
        for bounds in ((851, 490), (496, 724), self.ui.SIZE):
            self.game.window.screen = self.pg.display.set_mode(bounds, self.pg.RESIZABLE)
            self.click("play")
            self.assertTrue(self.c.paused)
            self.click("step")
            self.assertEqual(self.c.run.state.steps, 1)
            self.click("restart")
            self.assertEqual(self.c.run.state.steps, 0)
            self.game.frame(0)
        self.click("slider")
        self.game.handle(self.pg.event.Event(self.pg.MOUSEMOTION, pos=(2000, 600)))
        self.assertEqual(self.c.speed, SPEEDS[-1])
        self.game.handle(self.pg.event.Event(self.pg.MOUSEBUTTONUP, button=1))
        self.assertFalse(self.game.dragging)

    def test_keyboard_focus_seed_sound_and_help(self):
        pg = self.pg
        self.key(pg.K_g)
        self.key(pg.K_1, "1")
        self.key(pg.K_2, "2")
        self.game.frame(0.1)
        self.key(pg.K_RETURN)
        self.assertEqual(self.c.run.settings.seed, 12)
        self.key(pg.K_h)
        self.game.frame(0.1)
        self.assertTrue(self.c.help)
        self.assertEqual(self.c.run.state.steps, 0)
        self.key(pg.K_ESCAPE)
        self.assertTrue(self.game.running)
        self.key(pg.K_3)
        self.key(pg.K_RIGHT)
        self.assertTrue(self.c.active)
        self.game.handle(pg.event.Event(pg.WINDOWFOCUSLOST))
        self.assertTrue(self.c.paused)
        self.click("sound")
        self.assertTrue(self.c.sound)
        self.click("sound")
        self.assertFalse(self.c.sound)
        self.key(pg.K_ESCAPE)
        self.assertFalse(self.game.running)

    def test_draw_every_pilot_and_terminal_screen(self):
        for mode in ("manual", "astar", "circuit"):
            self.c.action(mode)
            self.game.frame(0)
            self.assertEqual(self.game.view.canvas.get_size(), self.ui.SIZE)
            if mode == "astar":
                self.c.advance(0.1)
                self.assertTrue(0 < self.c.blend < 1)
            else:
                for _ in range(100000):
                    if self.c.ended:
                        break
                    self.c.action("step")
                self.assertEqual(self.c.run.state.status, "lost" if mode == "manual" else "won")
            self.game.frame(0)
