"""A single interactive or headless run. All timing and rendering live elsewhere."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass

from .circuit import CircuitPlanner
from .model import Game, State
from .planner import Plan, Planner

MODES = ("astar", "circuit", "manual")
SPEEDS = (1, 2, 3, 4, 5, 6, 8, 10, 12, 15, 20, 24, 30, 45, 60, 90, 120, 240, 480, 960)
Direction = tuple[int, int]


@dataclass(frozen=True, slots=True)
class Settings:
    seed: int
    mode: str = "astar"
    cols: int | None = None
    rows: int | None = None
    density: float | None = None

    def game(self) -> Game:
        if self.mode not in MODES:
            raise ValueError(f"Unknown mode {self.mode!r}")
        circuit = self.mode == "circuit"
        default = 24 if circuit else 25
        cols = self.cols if self.cols is not None else default
        rows = self.rows if self.rows is not None else default
        density = self.density if self.density is not None else (0 if circuit else 0.03)
        if circuit and (density or (cols % 2 and rows % 2)):
            raise ValueError("Circuit needs no walls and at least one even dimension")
        return Game(seed=self.seed, cols=cols, rows=rows, density=density)


class Run:
    """Always expose the decision for the *next* move, even while paused."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.game = settings.game()
        self.board = self.game.board
        self.previous = self.game.state
        self._turns: deque[Direction] = deque()
        self._heading = (1, 0)
        self.pilot: Planner | CircuitPlanner | None = None
        if settings.mode == "astar":
            self.pilot = Planner()
        elif settings.mode == "circuit":
            self.pilot = CircuitPlanner(self.board, self.state)
        self.plan = self._plan()

    @property
    def state(self) -> State:
        return self.game.state

    def turn(self, direction: Direction) -> bool:
        """Buffer up to two corners. Check against the queued heading, not just the neck."""
        if self.pilot or self.state.status != "running" or len(self._turns) >= 2:
            return False
        dx, dy = direction
        last = self._turns[-1] if self._turns else self._heading
        if abs(dx) + abs(dy) != 1 or last == (-dx, -dy):
            return False
        if last != direction:
            self._turns.append(direction)
            self.plan = self._plan()
        return True

    def _plan(self) -> Plan:
        if self.state.status != "running":
            return Plan((), self.state.status, 0)
        if self.pilot:
            return self.pilot.plan(self.board, self.state)
        dx, dy = self._turns[0] if self._turns else self._heading
        return Plan((self.state.body[0] + dy * self.board.cols + dx,), "manual", 0)

    def project(self, moves: int) -> tuple[int, ...]:
        """Preview a pilot's body without running the planner or consuming a new apple."""
        if not self.pilot or not 1 <= moves <= len(self.plan.path):
            raise ValueError("Choose a move in the current pilot route")
        # A preview never extends past a meal. Only the final step can grow.
        path = self.plan.path[:moves]
        length = len(self.state.body) + int(path[-1] == self.state.food)
        return (path[::-1] + self.state.body)[:length]

    def step(self) -> State:
        if self.state.status == "running":
            self.previous = self.state
            if self._turns:
                self._heading = self._turns.popleft()
            self.game.step(self.plan.path[0] if self.plan.path else None)
            self.plan = self._plan()
        return self.state
