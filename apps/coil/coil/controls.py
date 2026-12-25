"""Input-independent controls and fixed-step clock. Rendering never decides a move."""

from bisect import bisect_left, bisect_right
from dataclasses import replace
from secrets import randbelow
from time import perf_counter

from .session import MODES, SPEEDS, Direction, Run, Settings

DEFAULT_SPEED = {"astar": 12, "circuit": 60, "manual": 6}


class Controls:
    def __init__(self, settings: Settings, speed: int | None = None, paused: bool = False):
        self.speeds = DEFAULT_SPEED.copy()
        self.best = dict.fromkeys(MODES, 0)
        self.route = True
        self.help = False
        self.sound = False
        self.seed_input: str | None = None
        self._start(settings)
        if speed is not None:
            self.speed = speed
        if paused:
            self.ready = False
            self.paused = True

    def _start(self, settings: Settings) -> None:
        self.run = Run(settings)
        self.ready = settings.mode == "manual"
        self.paused = self.ready
        self.inspecting = False
        self.preview = 0
        self.fraction = 0.0
        self._smooth = False

    @property
    def mode(self) -> str:
        return self.run.settings.mode

    @property
    def speed(self) -> int:
        return self.speeds[self.mode]

    @speed.setter
    def speed(self, value: int) -> None:
        self.speeds[self.mode] = min(SPEEDS[-1], max(SPEEDS[0], value))

    @property
    def ended(self) -> bool:
        return self.run.state.status != "running"

    @property
    def active(self) -> bool:
        return self.seed_input is None and not (
            self.help or self.inspecting or self.paused or self.ended
        )

    @property
    def blend(self) -> float:
        """At high speeds show the latest whole cell instead of interpolating."""
        if not self.active or not self._smooth:
            return 1.0
        return min(1.0, self.fraction * max(1, 12 / self.speed))

    def pause(self) -> None:
        self.paused = True
        self.ready = self._smooth = False

    def seek(self, step: int) -> None:
        """Fast-forward a fresh run to a paused decision or the end of the game."""
        self.pause()
        self.fraction = 0.0
        self.preview = 0
        while self.run.state.steps < step and not self.ended:
            self._step()

    def edit_seed(self, key: str) -> None:
        """A seed edit is transactional. Cancelling resumes the same run."""
        if self.seed_input is None:
            return
        if key == "cancel":
            self.seed_input = None
        elif key == "apply" and self.seed_input:
            settings = replace(self.run.settings, seed=int(self.seed_input))
            self.seed_input = None
            self._start(settings)
        elif key == "delete":
            self.seed_input = self.seed_input[:-1]
        elif key.isascii() and key.isdigit() and len(self.seed_input) + len(key) <= 6:
            self.seed_input += key

    def steer(self, direction: Direction) -> None:
        if self.seed_input is None and not self.help and self.run.turn(direction) and self.ready:
            self.paused = self.ready = False

    def action(self, name: str) -> None:
        if self.seed_input is not None:
            return
        if name == "help":
            self.help = not self.help
            self._smooth = False
        elif self.help:
            return
        elif name == "inspect" and self.mode != "manual":
            # Inspection holds the clock without changing the user's pause state.
            self.inspecting = not self.inspecting
            self.preview = 0
            self._smooth = False
        elif self.inspecting and name in ("previous", "next"):
            index = self.preview + (1 if name == "next" else -1)
            self.preview = max(0, min(index, len(self.run.plan.path) - 1))
        elif name == "seed":
            self.inspecting = False
            self.preview = 0
            self.seed_input = ""
            self._smooth = False
        elif name in MODES and name != self.mode:
            self._start(replace(self.run.settings, mode=name))
        elif name == "restart" or (name == "play" and self.ended):
            self._start(self.run.settings)
        elif name == "shuffle":
            seed = (self.run.settings.seed + randbelow(999_999) + 1) % 1_000_000
            self._start(replace(self.run.settings, seed=seed))
        elif name == "play":
            if self.paused or self.inspecting:
                self.paused = self.ready = self.inspecting = False
                self.preview = 0
            else:
                self.pause()
        elif name == "step" and not self.ended:
            if not self.inspecting:
                self.pause()
            self.preview = 0
            self._step()
        elif name == "route" and self.mode != "manual":
            self.route = not self.route
        elif name == "faster":
            self.speed = SPEEDS[min(len(SPEEDS) - 1, bisect_right(SPEEDS, self.speed))]
        elif name == "slower":
            self.speed = SPEEDS[max(0, bisect_left(SPEEDS, self.speed) - 1)]

    def _step(self) -> None:
        self._smooth = self.active and self.speed < 60
        state = self.run.step()
        if state.score > self.best[self.mode]:
            self.best[self.mode] = state.score

    def advance(self, elapsed: float) -> None:
        """Cap catch-up work so a slow search or a window drag cannot freeze input."""
        if not self.active:
            return
        self.fraction += min(0.1, elapsed) * self.speed
        if self.fraction < 1:
            return
        stop = perf_counter() + 0.009
        while self.fraction >= 1 and not self.ended:
            self.fraction -= 1
            self._step()
            if perf_counter() >= stop:
                self.fraction %= 1
                break
