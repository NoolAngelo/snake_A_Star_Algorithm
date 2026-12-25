"""Compare the supplied static A* policy and Coil on the same seeded starts."""

import argparse
import csv
import sys
from math import hypot
from pathlib import Path
from statistics import mean
from typing import NamedTuple, TextIO

from coil.model import Game, legal_moves
from coil.session import Run, Settings

LIMIT = 10_000
SEEDS = range(20)
REFERENCE = Path(__file__).with_name("comparison.csv")


class Result(NamedTuple):
    seed: int
    old_steps: int
    old_score: int
    old_stop: str
    legal_moves_at_old_stop: int
    new_steps: int
    new_score: int
    new_stop: str


def static_route(game: Game) -> list[int]:
    """Return a reversed path using a fixed body, Euclidean distance and first-in ties."""
    start = game.state.body[0]
    target = game.state.food
    if target is None:
        return []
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
        # The order matters for equal-cost routes in the supplied getpath.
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


def compare(seed: int) -> Result:
    settings = Settings(seed, mode="astar", cols=25, rows=25, density=0.03)
    old = settings.game()
    new = Run(settings)
    if old.board != new.board:
        raise ValueError(f"seed {seed} has different starting boards")
    if old.state != new.state:
        raise ValueError(f"seed {seed} has different initial states (body, food or counters)")

    path = []
    while old.state.steps < LIMIT and old.state.status == "running":
        if not path:
            path = static_route(old)
            if not path:
                break
        old.step(path.pop())
    stop = old.state.status
    if stop == "running":
        stop = "limit" if old.state.steps == LIMIT else "no path"
    remaining = len(legal_moves(old.board, old.state))

    while new.state.status == "running" and new.state.steps < LIMIT:
        new.step()
    result = "limit" if new.state.status == "running" else new.state.status
    return Result(
        seed,
        old.state.steps,
        old.state.score,
        stop,
        remaining,
        new.state.steps,
        new.state.score,
        result,
    )


def check(reference: TextIO) -> list[Result]:
    """Validate the recorded table and compare every field of a fresh study."""
    reader = csv.reader(reference, strict=True)
    if next(reader, None) != list(Result._fields):
        raise ValueError(f"expected CSV header {','.join(Result._fields)}")
    recorded = list(reader)
    if len(recorded) != len(SEEDS):
        raise ValueError(f"expected {len(SEEDS)} seed rows, found {len(recorded)}")

    results = [compare(seed) for seed in SEEDS]
    for row, result in zip(recorded, results, strict=True):
        if len(row) != len(result):
            raise ValueError(
                f"expected {len(result)} columns for seed {result.seed}, found {len(row)}"
            )
        for field, expected, actual in zip(Result._fields, row, result, strict=True):
            if expected != str(actual):
                raise ValueError(
                    f"seed {result.seed}, {field} recorded {expected!r}, reproduced {actual!r}"
                )
    return results


def summary(results: list[Result]) -> str:
    count = len(results)
    old_caps = sum(r.old_stop == "limit" for r in results)
    new_caps = sum(r.new_stop == "limit" for r in results)
    early = sum(r.old_stop == "no path" and r.legal_moves_at_old_stop > 0 for r in results)
    return (
        f"Matched all {count} seeds in {REFERENCE.name} with a {LIMIT:,}-move cap.\n"
        f"Static A* averaged {mean(r.old_score for r in results):.1f} points "
        f"and reached the cap on {old_caps}/{count} runs.\n"
        f"Coil A* averaged {mean(r.new_score for r in results):.1f} points "
        f"and reached the cap on {new_caps}/{count} runs.\n"
        f"Static A* stopped without a path despite legal moves on {early}/{count} runs."
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check", action="store_true", help="verify the recorded CSV and summarize the rerun"
    )
    args = parser.parse_args(argv)
    try:
        if args.check:
            with REFERENCE.open(encoding="utf-8", newline="") as reference:
                print(summary(check(reference)))
        else:
            writer = csv.writer(sys.stdout, lineterminator="\n")
            writer.writerow(Result._fields)
            writer.writerows(compare(seed) for seed in SEEDS)
    except (ValueError, OSError, csv.Error) as error:
        print(f"Benchmark failed for {REFERENCE.name} — {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
