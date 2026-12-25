"""Pygame adapter. Input is translated to commands before advancing the clock."""

from __future__ import annotations

import os
from array import array
from math import exp, sin, tau

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
import pygame as pg

from .art import INK, Point, clear_type_cache, mark
from .controls import Controls
from .session import Settings
from .ui import SIZE, View, set_slider, target_at

KEYS = {
    pg.K_SPACE: "play",
    pg.K_PERIOD: "step",
    pg.K_r: "restart",
    pg.K_n: "shuffle",
    pg.K_g: "seed",
    pg.K_m: "sound",
    pg.K_f: "fullscreen",
    pg.K_F11: "fullscreen",
    pg.K_h: "help",
    pg.K_SLASH: "help",
    pg.K_i: "inspect",
    pg.K_p: "route",
    pg.K_1: "astar",
    pg.K_2: "circuit",
    pg.K_3: "manual",
    pg.K_PLUS: "faster",
    pg.K_EQUALS: "faster",
    pg.K_KP_PLUS: "faster",
    pg.K_MINUS: "slower",
    pg.K_KP_MINUS: "slower",
}
ARROWS = {
    pg.K_UP: (0, -1),
    pg.K_w: (0, -1),
    pg.K_DOWN: (0, 1),
    pg.K_s: (0, 1),
    pg.K_LEFT: (-1, 0),
    pg.K_a: (-1, 0),
    pg.K_RIGHT: (1, 0),
    pg.K_d: (1, 0),
}


class Effects:
    """Short synthesized pickup and impact sounds, optional even on silent systems."""

    def __init__(self) -> None:
        self.clips: dict[str, pg.mixer.Sound] = {}

    def enable(self) -> bool:
        if self.clips:
            return True
        try:
            rate = 44100
            pg.mixer.init(rate, -16, 1, 512, allowedchanges=0)
            for name, pitch, sweep, decay in (
                ("pickup", 530, 2520, 29),
                ("lost", 210, -315, 12),
                ("won", 380, 1800, 9),
            ):
                samples = array("h")
                for i in range(int(5 * rate / decay)):
                    t = i / rate
                    env = min(1, t * 300) * exp(-t * decay)
                    samples.append(int(6400 * env * sin(tau * (pitch * t + sweep * t * t / 2))))
                self.clips[name] = pg.mixer.Sound(buffer=samples)
            return True
        except pg.error:
            self.clips.clear()
            return False

    def play(self, name: str) -> None:
        self.clips[name].play()


class Window:
    """A resize or fullscreen change preserves the board and all input mappings."""

    def __init__(self):
        display_w, display_h = pg.display.get_desktop_sizes()[0]
        factor = min(1, display_w * 0.96 / SIZE[0], display_h * 0.89 / SIZE[1])
        self.normal = tuple(round(n * factor) for n in SIZE)
        self.screen = pg.display.set_mode(self.normal, pg.RESIZABLE)
        self.full = False

    def toggle(self) -> None:
        if self.full:
            self.screen = pg.display.set_mode(self.normal, pg.RESIZABLE)
        else:
            self.normal = self.screen.get_size()
            self.screen = pg.display.set_mode((0, 0), pg.FULLSCREEN)
        self.full = not self.full

    @property
    def viewport(self) -> pg.Rect:
        return pg.Rect((0, 0), SIZE).fit(self.screen.get_rect())

    def logical(self, pos: Point) -> Point:
        rect = self.viewport
        return (
            (pos[0] - rect.x) * SIZE[0] // max(1, rect.w),
            (pos[1] - rect.y) * SIZE[1] // max(1, rect.h),
        )

    def show(self, canvas: pg.Surface) -> None:
        rect = self.viewport
        if rect.size != SIZE:
            canvas = pg.transform.smoothscale(canvas, rect.size)
        if rect.size != self.screen.get_size():
            self.screen.fill(INK)
        self.screen.blit(canvas, rect)
        pg.display.flip()


class App:
    def __init__(self, controls: Controls):
        self.controls = controls
        pg.display.set_caption("Coil  |  Autonomous Snake")
        pg.display.set_icon(mark(128, tile=True))
        self.window = Window()
        self.view = View()
        self.effects = Effects()
        self.running = True
        self.dragging = False
        self.time = 0.0

    def _action(self, name: str) -> None:
        c = self.controls
        self.dragging = False
        if name == "fullscreen" and not c.help:
            self.window.toggle()
        elif name == "sound" and not c.help:
            if c.sound:
                pg.mixer.stop()
                c.sound = False
            elif self.effects.enable():
                c.sound = True
                self.effects.play("pickup")
        else:
            c.action(name)

    def handle(self, event: pg.event.Event) -> None:
        c = self.controls
        if event.type == pg.QUIT:
            self.running = False
        elif event.type == pg.KEYDOWN:
            if c.seed_input is not None:
                command = {
                    pg.K_ESCAPE: "cancel",
                    pg.K_BACKSPACE: "delete",
                    pg.K_RETURN: "apply",
                    pg.K_KP_ENTER: "apply",
                }.get(event.key)
                c.edit_seed(command or getattr(event, "unicode", ""))
            elif event.key == pg.K_ESCAPE:
                if c.help:
                    c.action("help")
                elif c.inspecting:
                    self._action("inspect")
                elif self.window.full:
                    self.window.toggle()
                else:
                    self.running = False
            elif c.inspecting and event.key in (pg.K_LEFT, pg.K_RIGHT):
                c.action("previous" if event.key == pg.K_LEFT else "next")
            elif event.key in ARROWS:
                c.steer(ARROWS[event.key])
            elif event.key in KEYS:
                self._action(KEYS[event.key])
        elif event.type == pg.MOUSEBUTTONDOWN and event.button == 1:
            pos = self.window.logical(event.pos)
            name = target_at(pos, c)
            if c.seed_input is not None:
                c.edit_seed("apply" if name == "seed" and c.seed_input else "cancel")
            elif name in ("slider", "timeline"):
                self.dragging = True
                set_slider(pos[0], c)
            elif name:
                self._action(name)
        elif event.type == pg.MOUSEBUTTONUP and event.button == 1:
            self.dragging = False
        elif event.type == pg.MOUSEMOTION and self.dragging and not c.help and c.seed_input is None:
            set_slider(self.window.logical(event.pos)[0], c)
        elif event.type == pg.WINDOWFOCUSLOST:
            self.dragging = False
            if c.mode == "manual" and not c.ready:
                c.pause()

    def frame(self, elapsed: float) -> None:
        c = self.controls
        before = c.run
        old = before.state
        for event in pg.event.get():
            self.handle(event)
            if not self.running:
                return
        if c.active:
            self.time += elapsed
            if c.run is before:
                c.advance(elapsed)
        if c.sound and c.run is before and old.status == "running":
            if c.ended:
                self.effects.play(c.run.state.status)
            elif c.run.state.score > old.score:
                self.effects.play("pickup")
        pos = self.window.logical(pg.mouse.get_pos())
        self.window.show(self.view.draw(c, target_at(pos, c), self.time))


def play(
    settings: Settings, speed: int | None = None, paused: bool = False, at_step: int | None = None
) -> None:
    pg.display.init()
    pg.font.init()
    try:
        controls = Controls(settings, speed, paused)
        if at_step is not None:
            controls.seek(at_step)
        app = App(controls)
        clock = pg.time.Clock()
        while app.running:
            app.frame(clock.tick(60) / 1000)
    finally:
        clear_type_cache()
        pg.quit()
