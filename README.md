# Coil · Autonomous Snake

**Can a snake safely plan a route through its own body?** In Coil, A* predicts when each cell will become free. You can pause the game, inspect its next decision, then step forward to see whether the prediction holds.

[Play](#play) · [Watch 20 seconds of gameplay](apps/coil/assets/Coil-gameplay.mp4) · [Explore the algorithms](apps/coil/README.md) · [Reproduce the benchmark](apps/coil/benchmarks/README.md)

![Coil inspecting a route through the moving tail on seed 418213 at move 934](apps/coil/assets/decision.png)

## Play

Use Python 3.10 or newer. From the repository root on macOS or Linux, run

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install ./apps/coil
coil
```

[Windows, source and headless setup](docs/INSTALLATION.md)

| Key | Pilot | What to watch |
| --- | --- | --- |
| **1** | A* Auto | The snake tests its escape after eating on a 25 × 25 board with walls. |
| **2** | Circuit | Safe shortcuts preserve a loop that fills the open 24 × 24 board. |
| **3** | Manual | Steer with the arrow keys or WASD on the same obstacle layout as A*. |

Press **Space** to pause, **.** to advance one move or **H** for controls.

## Try the decision in the screenshot

```sh
coil --seed 418213 --at-step 934
```

Press **I** and drag the timeline to move **17 of 28**. Use **←** and **→** for fine control. The target at **(12, 5)** is occupied right now. On that move the tail leaves just as the head arrives. Use **.** to take real steps, or press **I** again and **Space** to watch the rest of the route.

The [replay test](apps/coil/tests/test_replay.py) checks every move through the next apple.

## Does planning around the tail help?

We compared both planners on 20 matched starting positions with a 10,000-move cap per run.

| Planner | Mean apples | Runs still alive at the cap |
| --- | ---: | ---: |
| Original static A* | 57.3 | 0 / 20 |
| Coil A* | 254.3 | 20 / 20 |

The original planner stopped with legal moves remaining on 18 boards. Coil can still get trapped on longer runs. See the [method](apps/coil/benchmarks/README.md) and [seed-by-seed results](apps/coil/benchmarks/comparison.csv) to verify the scores and survival counts.

## Explore the repository

- [Coil](apps/coil/) contains the game, pilots, tests and benchmarks.
- [Contributing](CONTRIBUTING.md) maps the code and describes the checks for a change.
- [Legacy](legacy/README.md) preserves the original standalone games, trial data, plots and research.
