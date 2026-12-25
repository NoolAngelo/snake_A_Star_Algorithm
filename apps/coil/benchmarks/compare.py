"""Run with python -m benchmarks.compare from the project root.

This compact baseline reproduces the supplied getpath decisions, not its
timings. The recorded results were collected with the actual supplied
function. The two implementations are checked against one another by CSV.
"""

import csv
import sys
from math import hypot

from coil.model import Game, legal_moves
from coil.session import Run, Settings

LIMIT = 10_000


def static_route(game: Game) -> list[int]:
    """Original rules: fixed body, Euclidean distance, first-in tie breaking."""
    start = game.state.body[0]
    target = game.state.food
    blocked = set(game.state.body) | set(game.board.walls)
    width = game.board.cols
    cost = {start: 0}
    parent = {}
    frontier = {start: 0.0}
    while frontier:
        current = min(frontier, key=frontier.get)
        if current == target:
            path = []
            while current != start:
                path.append(current)
                current = parent[current]
            return path
        del frontier[current]
        blocked.add(current)
        x, y = current % width, current // width
        for nx, ny in ((x - 1, y), (x, y - 1), (x + 1, y), (x, y + 1)):
            if not (0 <= nx < width and 0 <= ny < game.board.rows):
                continue
            cell = ny * width + nx
            g = cost[current] + 1
            if cell in blocked or (cell in frontier and g >= cost[cell]):
                continue
            parent[cell], cost[cell] = current, g
            frontier[cell] = g + hypot(nx - target % width, ny - target // width)
    return []


def compare(seed: int) -> tuple:
    old = Game(seed=seed)
    path = []
    while old.state.steps < LIMIT and old.state.status == "running":
        if not path:
            path = static_route(old)
            if not path:
                break
        old.step(path.pop())
    remaining = len(legal_moves(old.board, old.state))
    stop = "limit" if old.state.steps == LIMIT else "no path"
    new = Run(Settings(seed))
    assert old.board == new.board
    while new.state.status == "running" and new.state.steps < LIMIT:
        new.step()
    result = "limit" if new.state.status == "running" else new.state.status
    return (
        seed,
        old.state.steps,
        old.state.score,
        stop,
        remaining,
        new.state.steps,
        new.state.score,
        result,
    )


if __name__ == "__main__":
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(
        (
            "seed",
            "old_steps",
            "old_score",
            "old_stop",
            "legal_moves_at_old_stop",
            "new_steps",
            "new_score",
            "new_stop",
        )
    )
    for seed in range(20):
        writer.writerow(compare(seed))
