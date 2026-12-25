# Playing and inspecting Coil

[Install Coil](../../docs/INSTALLATION.md) · [Gameplay clip](assets/Coil-gameplay.mp4) · [Verification](benchmarks/README.md) · [Code map](../../CONTRIBUTING.md)

The snake starts four cells long and faces right. Each apple adds one point and one cell. Fill all walkable cells to win. A collision freezes the last valid position.

## Inspect a decision

Run `coil --seed 418213 --at-step 934` after installation. From this directory you can also use `python -m coil` in place of `coil`. The game opens paused after 934 successful moves, with 50 apples collected.

1. Press **I**. The cyan route leads to the next apple. Drag the timeline or use the left and right arrows to browse the plan without advancing the game.
2. Select **17 of 28**. The projected head reaches **(12, 5)**. Coordinates start at zero in the top left. Counting the current tail as 1, the target is the 17th segment. It leaves that cell just in time.
3. Press **.** to take one actual step. The preview resets to the next decision. Step through the remaining moves or close the inspector and resume. The next apple brings the score to 51.

Two more decisions are worth comparing on the same seed.

| Launch command | Decision |
| --- | --- |
| `coil --seed 418213 --at-step 1055` | A* chooses one move that keeps an escape open. It will search again after the tail advances. |
| `coil --seed 418213 --at-step 1624` | The first approach would block the escape. A* enters the apple from a different side. |

`--at-step` accepts 0–10,000 moves for the desktop A* and Circuit pilots. It replays from the start so the planner's history and food sequence match a normal run. The seed defaults to zero for this option. If the game ends sooner, the final board is shown.

## Controls

| Action | Keys |
| --- | --- |
| A* Auto, Circuit, Manual | **1**, **2**, **3** |
| Steer in Manual | **Arrows** or **WASD** |
| Inspect an automated decision | **I** |
| Browse projected moves | **←** and **→** while inspecting |
| Pause or resume | **Space** |
| Take one actual step | **.** |
| Restart this seed or choose a new one | **R** or **N** |
| Enter a seed from 0 to 999999 | **G**, digits, **Enter** |
| Toggle route | **P** |
| Change target speed | **−** or **+** |
| Toggle sound, initially muted | **M** |
| Fullscreen | **F** or **F11** |
| Controls | **H** or **?** |
| Close the current view or quit | **Esc** |

Changing pilots starts a fresh run on the same seed. Best scores last for the session and are separate for each pilot. Manual starts on the first valid direction, buffers up to two turns and pauses when the window loses focus.

## How the pilots work

### A* Auto

The 25 × 25 board has 19 walls and a clear perimeter. The generator protects the starting body and keeps two routes from each interior cell to the edge. The game samples apples uniformly from the vacant cells.

A* ranks candidates by path length plus Manhattan distance to the apple. It knows **when** a cell becomes free. On move one the tail can leave its current cell. On move two the next segment can leave, and so on until the snake grows.

Before committing to a route, the planner simulates growth and searches for an escape to the tail. It can try entering the apple from another side. A verified route is reused only while the body and food match predictions. The expansion count includes search and escape checks for the original decision, including repeat visits across searches.

If no approach looks safe, the pilot favors reachable tails and less-visited cells. If cut off, it chooses the largest open area. After waiting three times the number of walkable cells, it may risk a meal. A* records only the earliest arrival at each cell, so it can miss a route requiring a later arrival. It can still become trapped.

### Circuit

A Hamiltonian cycle visits each cell once before returning to the start. On an open 24 × 24 board the pilot may take a shortcut if the body stays in cyclic order and the move passes neither the food nor the tail. Every move reduces the forward distance to the current apple. At half occupancy the pilot follows the cycle directly to close gaps.

This guarantees a clear from the supplied start on supported open boards. The full score is **572**. Circuit previews at most 12 moves, stopping at the apple. A plus sign means the route continues.

## Run experiments

From this directory, with Python 3.10 or newer, run

```sh
python -m coil --headless --seed 0 --runs 20 --steps 10000
python -m coil --headless --mode circuit --runs 10
python -m coil --headless --cols 32 --rows 18 --density 0.06 --seed 7
python -m benchmarks.compare --check
```

Each headless run writes a JSON line. The result is `won`, `lost` or `limit`. A limit means the game was still running at the move cap, which defaults to 100,000. Seeds start at zero in headless mode, increment for each run and wrap after 999999. Use the same Python version for exact comparisons.

Custom headless boards accept 6–40 cells per side and a wall fraction from 0 to 0.2. Circuit needs zero walls and at least one even side. See the [benchmark method and results](benchmarks/README.md) for the matched comparison against static A*.

## Credits

Pygame draws the board and sprites. The sound effects are synthesized locally. [Space Grotesk](https://github.com/floriankarsten/space-grotesk) and [IBM Plex Mono](https://github.com/IBM/plex) ship with their [font licenses](coil/fonts/).
