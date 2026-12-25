"""Deterministic Snake rules. Cells are row-major integers, y * cols + x."""

from dataclasses import dataclass, field, replace
from random import Random
from typing import Literal


@dataclass(frozen=True, slots=True)
class Board:
    """Static geometry shared by rendering, simulation and search."""

    cols: int
    rows: int
    walls: frozenset[int] = frozenset()
    neighbors: tuple[tuple[int, ...], ...] = field(init=False, repr=False, compare=False)

    def __post_init__(self) -> None:
        cols, rows = self.cols, self.rows
        if cols < 1 or rows < 1:
            raise ValueError("Board dimensions must be positive")
        walls = frozenset(self.walls)
        if any(not 0 <= cell < cols * rows for cell in walls):
            raise ValueError("Wall outside board")
        object.__setattr__(self, "walls", walls)

        # Clockwise order makes search tie breaks reproducible.
        neighbors: list[tuple[int, ...]] = []
        for cell in range(cols * rows):
            if cell in walls:
                neighbors.append(())
                continue
            y, x = divmod(cell, cols)
            adjacent = []
            if x + 1 < cols:
                adjacent.append(cell + 1)
            if y + 1 < rows:
                adjacent.append(cell + cols)
            if x:
                adjacent.append(cell - 1)
            if y:
                adjacent.append(cell - cols)
            neighbors.append(tuple(n for n in adjacent if n not in walls))
        object.__setattr__(self, "neighbors", tuple(neighbors))

    @property
    def capacity(self) -> int:
        return self.cols * self.rows - len(self.walls)


@dataclass(frozen=True, slots=True)
class State:
    """A snapshot with the head first. Steps count successful moves."""

    body: tuple[int, ...]
    food: int | None
    steps: int = 0
    status: Literal["running", "lost", "won"] = "running"
    score: int = 0
    reason: str = ""


def _hits_body(state: State, cell: int) -> bool:
    # The tail vacates its square except on a meal. At length two the
    # tail is also the neck, so entering it would be an illegal U-turn.
    body = state.body
    if cell == body[-1] and cell != state.food and len(body) > 2:
        return False
    return cell in body


def legal_moves(board: Board, state: State) -> tuple[int, ...]:
    """Return valid next cells under the same rules as Game.step()."""
    if state.status != "running":
        return ()
    return tuple(cell for cell in board.neighbors[state.body[0]] if not _hits_body(state, cell))


def _scatter(
    cols: int, rows: int, body: tuple[int, ...], count: int, rng: Random
) -> frozenset[int]:
    """Place walls while keeping two independent exits from every open cell.

    Keep the perimeter clear and forbid pairs of walls on one diagonal.
    For example, without NE/SW pairs, each interior cell can step either
    north or west and either south or east. Following these two directions
    gives disjoint paths to the perimeter since x + y changes monotonically.
    The opposite diagonal is equivalent after reflection.
    """
    if not count:
        return frozenset()
    protected = {*body, body[0] + 1}
    candidates = [
        y * cols + x
        for y in range(1, rows - 1)
        for x in range(1, cols - 1)
        if y * cols + x not in protected
    ]
    rng.shuffle(candidates)
    diagonal = cols + rng.choice((-1, 1))
    walls: set[int] = set()
    for cell in candidates:
        if cell - diagonal not in walls and cell + diagonal not in walls:
            walls.add(cell)
            if len(walls) == count:
                return frozenset(walls)

    # Greedy packing can fall short on small, dense boards. Alternating
    # interior rows opposite the start row always have room at <= 20%.
    spaced = [c for c in candidates if (c // cols - rows // 2) % 2]
    return frozenset(spaced[:count])


class Game:
    """One seeded run. No global random state or display dependency."""

    def __init__(self, *, seed: int, cols: int = 25, rows: int = 25, density: float = 0.03) -> None:
        if cols < 6 or rows < 6:
            raise ValueError("Each dimension must be at least 6")
        if not 0 <= density <= 0.2:
            raise ValueError("Wall density must be between 0 and 0.2")
        self.seed = seed
        self._rng = Random(seed)
        head = (rows // 2) * cols + cols // 2
        body = (head, head - 1, head - 2, head - 3)
        walls = _scatter(cols, rows, body, round(cols * rows * density), self._rng)
        self.board = Board(cols, rows, walls)
        self.state = State(body, self._food(body))

    def _food(self, body: tuple[int, ...]) -> int | None:
        """Choose uniformly from actual vacancies, even at near-full capacity."""
        blocked = self.board.walls.union(body)
        free = [c for c in range(self.board.cols * self.board.rows) if c not in blocked]
        return self._rng.choice(free) if free else None

    def step(self, cell: int | None) -> State:
        """Attempt a neighboring cell, or pass None when trapped. End states freeze."""
        old = self.state
        if old.status != "running":
            return old
        if cell is None:
            reason = "No legal moves"
        elif cell not in self.board.neighbors[old.body[0]]:
            reason = "Hit an obstacle" if cell in self.board.walls else "Hit the boundary"
        elif _hits_body(old, cell):
            reason = "Hit the snake"
        else:
            ate = cell == old.food
            body = (cell,) + (old.body if ate else old.body[:-1])
            food = self._food(body) if ate else old.food
            self.state = State(
                body=body,
                food=food,
                steps=old.steps + 1,
                status="won" if food is None else "running",
                score=old.score + int(ate),
                reason="Board filled" if food is None else "",
            )
            return self.state

        self.state = replace(old, status="lost", reason=reason)
        return self.state
