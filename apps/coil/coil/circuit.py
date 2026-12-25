"""A Hamiltonian Snake controller for obstacle-free rectangular boards."""

from itertools import pairwise

from .model import Board, State
from .planner import Plan

_PREVIEW = 12


def _circuit(board: Board) -> list[int]:
    """Sweep alternating rows, saving the last column for the return trip."""
    if board.walls or min(board.cols, board.rows) < 2 or (board.cols % 2 and board.rows % 2):
        raise ValueError("Circuit needs an open rectangle with at least one even side")

    # If there are odd rows, use columns as rows and transpose back.
    transpose = bool(board.rows % 2)
    width, height = (board.rows, board.cols) if transpose else (board.cols, board.rows)

    def cell(x: int, y: int) -> int:
        return x * board.cols + y if transpose else y * board.cols + x

    route = []
    for y in range(height):
        xs = range(width - 1)
        route.extend(cell(x, y) for x in (xs if y % 2 else reversed(xs)))
    route.extend(cell(width - 1, y) for y in reversed(range(height)))
    return route


class CircuitPlanner:
    """Keep every body segment in cyclic order, allowing gaps between them.

    A jump can approach the tail or enter its vacating cell, never pass it.
    The ordinary successor is therefore always legal. No step skips the
    food, so its forward distance strictly decreases until the next meal.
    Starting in order and following this controller fills the board.
    """

    def __init__(self, board: Board, state: State) -> None:
        route = _circuit(board)
        size = len(route)
        # Orient the circuit to match the starting snake. A valid body spans
        # less than one lap walking forward from tail to head.
        rank = [0] * size
        for i, cell in enumerate(route):
            rank[cell] = i
        span = sum((rank[a] - rank[b]) % size for a, b in pairwise(state.body))
        reverse_span = (len(state.body) - 1) * size - span
        if min(span, reverse_span) >= size:
            raise ValueError("The starting snake must follow the circuit's cyclic order")
        if reverse_span < span:
            route.reverse()
            rank = [size - 1 - r for r in rank]

        self._board = board
        self._rank = rank
        self._loop = tuple(route) * 2  # allow a preview across the wrap
        self._jumps: list[list[tuple[int, int]]] = []
        for cell, neighbors in enumerate(board.neighbors):
            successor = self._loop[rank[cell] + 1]
            jumps = [((rank[n] - rank[cell]) % size, n) for n in neighbors if n != successor]
            self._jumps.append(sorted(jumps, reverse=True))

    def plan(self, board: Board, state: State) -> Plan:
        """Preview the next moves up to the food, whose replacement is unknown."""
        if board != self._board:
            raise ValueError("Create a new CircuitPlanner when changing boards")
        body, food = state.body, state.food
        if food is None:
            return Plan((), "won", 0)
        if state.status != "running":
            return Plan((), "trapped", 0)

        size, length = board.capacity, len(body)
        rank, head = self._rank, body[0]
        # At high occupancy, leaving gaps behind the head makes future food
        # wait nearly a lap. Pack the body together instead. For length two,
        # following the oriented cycle also prevents reversing into the neck.
        if length <= 2 or 2 * length >= size:
            start = rank[head] + 1
            count = min(_PREVIEW, (rank[food] - rank[head]) % size)
            return Plan(self._loop[start : start + count], "cycle", 0)

        path: list[int] = []
        strategy = "cycle"
        for tick in range(_PREVIEW):
            # The tail follows the old body, then our preview. No body copies.
            tail = body[-1 - tick] if tick < length else path[tick - length]
            limit = min((rank[food] - rank[head]) % size, (rank[tail] - rank[head]) % size)
            cell = self._loop[rank[head] + 1]
            for distance, neighbor in self._jumps[head]:  # farthest safe jump first
                if distance <= limit:
                    cell = neighbor
                    if tick == 0:
                        strategy = "shortcut"
                    break
            path.append(cell)
            head = cell
            if head == food:
                break
        return Plan(tuple(path), strategy, 0)
