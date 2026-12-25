"""Run the interactive game, or evaluate pilots without importing pygame."""

import argparse
import json
from dataclasses import replace
from secrets import randbelow
from time import perf_counter

from .session import MODES, SPEEDS, Run, Settings


def benchmark(settings: Settings, steps: int, runs: int) -> None:
    """One JSON record per seed. A step limit is neither a loss nor a win."""
    for index in range(runs):
        config = replace(settings, seed=(settings.seed + index) % 1_000_000)
        start = perf_counter()
        run = Run(config)
        while run.state.status == "running" and run.state.steps < steps:
            run.step()
        seconds = perf_counter() - start
        state = run.state
        print(
            json.dumps(
                {
                    "seed": config.seed,
                    "mode": config.mode,
                    "cols": run.board.cols,
                    "rows": run.board.rows,
                    "walls": len(run.board.walls),
                    "result": state.status if state.status != "running" else "limit",
                    "score": state.score,
                    "steps": state.steps,
                    "length": len(state.body),
                    "capacity": run.board.capacity,
                    "seconds": round(seconds, 5),
                }
            ),
            flush=True,
        )


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Coil | Autonomous Snake")
    parser.add_argument("--mode", choices=MODES, default="astar")
    parser.add_argument("--seed", type=int, help="board and food sequence (0 to 999999)")
    parser.add_argument("--speed", type=int, help="initial moves per second (1 to 960)")
    parser.add_argument("--paused", action="store_true", help="open in single-step mode")
    parser.add_argument(
        "--at-step",
        type=int,
        metavar="N",
        help="replay an automated game and pause after N moves (0 to 10000, default seed 0)",
    )
    parser.add_argument("--headless", action="store_true", help="write one JSON line per run")
    group = parser.add_argument_group("headless options")
    group.add_argument("--runs", type=int, help="number of consecutive seeds")
    group.add_argument("--steps", type=int, help="move limit per run (default 100000)")
    group.add_argument("--cols", type=int, help="width in cells, 6 to 40")
    group.add_argument("--rows", type=int, help="height in cells, 6 to 40")
    group.add_argument("--density", type=float, help="wall fraction, 0 to 0.2")
    args = parser.parse_args(argv)
    if args.seed is not None and not 0 <= args.seed <= 999999:
        parser.error("--seed must be in 0..999999")
    if args.speed is not None and not SPEEDS[0] <= args.speed <= SPEEDS[-1]:
        parser.error("--speed must be in 1..960")
    if args.at_step is not None:
        if args.headless or args.mode == "manual":
            parser.error("--at-step requires the desktop A* or Circuit pilot")
        if not 0 <= args.at_step <= 10_000:
            parser.error("--at-step must be in 0..10000")
        if args.seed is None:
            args.seed = 0
    if args.headless:
        if args.mode == "manual" or args.speed is not None or args.paused:
            parser.error("--headless is for automated runs without a clock or pause")
        if any(v is not None and v < 1 for v in (args.steps, args.runs)):
            parser.error("--steps and --runs must be positive")
        if any(v is not None and not 6 <= v <= 40 for v in (args.cols, args.rows)):
            parser.error("dimensions must be in 6..40")
        config = Settings(args.seed or 0, args.mode, args.cols, args.rows, args.density)
        try:
            benchmark(config, args.steps or 100_000, args.runs or 1)
        except ValueError as exc:
            parser.error(str(exc))
    else:
        if any(v is not None for v in (args.runs, args.steps, args.cols, args.rows, args.density)):
            parser.error("custom board dimensions, density and run limits require --headless")
        try:
            from .app import play
        except ModuleNotFoundError as exc:
            if exc.name != "pygame":
                raise
            parser.exit(1, "Install the desktop game from apps/coil with python -m pip install .\n")
        seed = args.seed if args.seed is not None else randbelow(1_000_000)
        play(Settings(seed, args.mode), args.speed, args.paused, at_step=args.at_step)


if __name__ == "__main__":
    main()
