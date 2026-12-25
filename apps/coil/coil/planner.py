"""Autonomous Snake. No display, random numbers or search marks on the board."""

from collections import Counter, deque
from dataclasses import dataclass
from heapq import heappop, heappush

from .model import Board, State, legal_moves


@dataclass(frozen=True, slots=True)
class Plan:
    """Future cells (next move first), strategy and search work for this route."""

    path: tuple[int, ...]
    strategy: str
    expanded: int
    reason: str = ""


def _astar(
    board: Board, body: tuple[int, ...], goal: int, avoid_from: int | None = None
) -> tuple[tuple[int, ...], int]:
    """Find a simple route, allowing steps into cells as the tail vacates them.

    Keep only the earliest arrival per cell. This is fast but may miss a
    detour that needs to arrive later at a bottleneck. The controller can
    take a waiting move and retry. No simple path hits its own new segments.
    """
    start = body[0]
    neck = body[1] if len(body) > 1 else start
    width = board.cols
    gx, gy = goal % width, goal // width
    # On move 1 the tail vacates its cell, on move 2 its neighbor, etc.
    # The only growth is on arrival at the goal, which is never on the body.
    release = {cell: tick for tick, cell in enumerate(reversed(body), 1)}
    costs = {start: 0}
    parent = {}
    frontier = [(0, 0, 0, start)]
    expanded = 0
    while frontier:
        _, negative_cost, _, cell = heappop(frontier)
        if -negative_cost != costs[cell]:
            continue
        expanded += 1
        if cell == goal:
            path = []
            while cell != start:
                path.append(cell)
                cell = parent[cell]
            return tuple(reversed(path)), expanded

        tick = 1 - negative_cost
        previous = parent.get(cell, neck)
        for nxt in board.neighbors[cell]:
            if nxt == previous or (nxt == goal and cell == avoid_from):
                continue
            if tick < release.get(nxt, 0) or tick >= costs.get(nxt, tick + 1):
                continue
            parent[nxt] = cell
            costs[nxt] = tick
            distance = abs(nxt % width - gx) + abs(nxt // width - gy)
            # Prefer progress and straight lines among equal-length routes.
            turn = (nxt - cell) != (cell - previous)
            heappush(frontier, (tick + distance, -tick, turn, nxt))
    return (), expanded


def _room(board: Board, body: tuple[int, ...], food: int | None = None) -> tuple[int, int]:
    """Return distance to the tail (zero if unreachable) and cells expanded.

    Treat the body as still and exclude any food that would cause growth.
    If the tail is cut off, the flood fill measures the entire reachable area.
    """
    head, tail = body[0], body[-1]
    seen = set(body[:-1])
    seen.add(head)
    queue = deque([(head, 0)])
    expanded = 0
    while queue:
        cell, depth = queue.popleft()
        expanded += 1
        for nxt in board.neighbors[cell]:
            if nxt == food or nxt in seen:
                continue
            if nxt == tail:
                if depth or len(body) != 2:  # Cannot reverse into the neck.
                    return depth + 1, expanded
                continue
            seen.add(nxt)
            queue.append((nxt, depth + 1))
    return 0, expanded


class Planner:
    """One planner per run. Reuse a checked route only while its moves match."""

    def __init__(self) -> None:
        self._board: Board | None = None
        self._state: State | None = None
        self._plan = Plan((), "trapped", 0)
        self._visits: Counter[int] = Counter()

    def plan(self, board: Board, state: State) -> Plan:
        previous = self._state
        if board is self._board and previous == state:
            return self._plan

        path = self._plan.path
        followed = (
            board is self._board
            and previous is not None
            and state.status == "running"
            and previous.food == state.food
            and previous.steps + 1 == state.steps
            and bool(path)
            and state.body == (path[0],) + previous.body[:-1]
        )
        if not followed:
            self._visits.clear()
        if followed and len(path) > 1:
            self._plan = Plan(path[1:], "food", self._plan.expanded, self._plan.reason)
        else:
            self._plan = self._choose(board, state)
        self._board = board
        self._state = state
        return self._plan

    def _choose(self, board: Board, state: State) -> Plan:
        body, food = state.body, state.food
        if food is None:
            return Plan((), "won", 0)
        moves = legal_moves(board, state)
        if not moves:
            return Plan((), "trapped", 0)

        expanded = 0
        avoid_from = None
        best_room = 0
        risky_route = ()
        # If the shortest path blocks the exit, try entering from another side.
        for _ in range(2):
            route, work = _astar(board, body, food, avoid_from)
            expanded += work
            if not route:
                break
            # Only the final step grows. Include each new segment exactly once.
            after = (tuple(reversed(route)) + body)[: len(body) + 1]
            if len(after) == board.capacity:
                return Plan(route, "food", expanded, "This apple fills the last free cell.")
            escape, area = _room(board, after)
            expanded += area
            if escape:
                reason = (
                    "A different approach to the apple leaves a route back to the tail."
                    if avoid_from is not None
                    else "After this meal the head can still reach the tail."
                )
                return Plan(route, "food", expanded, reason)
            if area > best_room:
                best_room, risky_route = area, route
            avoid_from = route[-2] if len(route) > 1 else body[0]

        # A crowded board may allow endless laps but no certified escape.
        # After three board lengths of waiting, take the roomiest legal meal.
        if risky_route and self._visits.total() >= 3 * board.capacity:
            return Plan(
                risky_route,
                "food",
                expanded,
                "After a long wait the pilot risks a meal without a confirmed exit.",
            )

        # Buy time for the moving tail to clear a passage. Prefer unvisited
        # cells with long escapes. If cut off, choose the largest open area.
        self._visits[body[0]] += 1
        options = []
        for move in moves:
            eating = move == food
            after = (move,) + (body if eating else body[:-1])
            escape, area = _room(board, after, None if eating else food)
            expanded += area
            score = (bool(escape), -self._visits[move] if escape else area, escape)
            options.append((score, move))
        (safe, _, _), move = max(options)
        if move == food:
            return Plan(
                (move,),
                "food",
                expanded,
                "No exit looks safe. Taking the apple leaves the most open space.",
            )
        return Plan((move,), "tail" if safe else "space", expanded)
