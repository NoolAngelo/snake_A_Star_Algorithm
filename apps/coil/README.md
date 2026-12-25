# Coil · Autonomous Snake

Watch A* steer through obstacles, run a full-board demonstration or take the controls. The default game keeps the 25 × 25 grid and 12 moves per second. The snake starts four cells long, so you can see its heading and tail immediately. Each apple adds one cell and one point.

## Play

On Apple silicon, a local **Coil.app** build may be available. It contains Python, pygame-ce and the fonts, but is ad-hoc signed and not notarized. The app bundle is a local build artifact and is not included in the source repository.

To run the source on macOS or Linux, use Python 3.10 or later from the directory containing `snake.py`.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python snake.py
```

On Windows, run these commands in PowerShell.

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe snake.py
```

Use that same interpreter wherever the examples below say `python`. The desktop version was tested with Python 3.14.11 and pygame-ce 2.5.9. Headless runs need only the Python standard library.

## Try a run

1. Press **G**, type **418213** and press **Enter**. Drag the speed control to the right to accelerate. Hover over **Show route** to see how many nodes the last A* decision examined.
2. Press **Space** to pause, then **.** to step. The cyan dots trace the planned route. A dot can lie behind the snake when the planner expects the tail to move out of the way. A one-cell preview often means the pilot is waiting for room.
3. Press **2** for Circuit and move the slider to its maximum to watch a full clear. The preview shows up to 12 future cells. A plus sign means the route continues.
4. Press **3** for Manual. Use the arrow keys or WASD to start. The first turn must be forward or sideways. Your next two turns can be buffered.

| Action | Keys |
| --- | --- |
| A* Auto, Circuit, Manual | 1, 2, 3 |
| Pause or resume | Space |
| Advance one move and pause | Period |
| Replay this seed, pick a new seed | R, N |
| Enter a seed from 0 to 999999 | G, digits, Enter |
| Show or hide the planned route | P |
| Slow down or speed up | − or + |
| Toggle effects, initially muted | M |
| Fullscreen | F or F11 |
| Controls | H or ? |
| Cancel seed entry, close controls, exit fullscreen or quit | Esc |

Changing pilots starts a fresh run on the same seed. Best scores last for the current session and are separate for each pilot. Manual pauses if the window loses focus. The speed is a target. If a frame is slow, the app limits catch-up work to keep input responsive.

## How the pilots work

**A* Auto** uses a priority queue and Manhattan distance. Each occupied cell has an earliest entry time based on when the tail will vacate it. The planner simulates the meal, checks for a path back to the tail, and can try approaching the apple from a different side. It reuses a checked route only while the body and food match its predictions.

When a meal looks unsafe, the pilot prefers moves that keep the tail reachable. Visit counts discourage short loops. If cut off, it compares available space. After waiting three times the number of walkable cells, it can take a risky meal. This is a heuristic. A* keeps just the earliest arrival at each cell and can miss a route that requires a later arrival. It can still become trapped.

**Circuit** uses an obstacle-free 24 × 24 grid. A Hamiltonian cycle visits every cell exactly once before returning to its start. The pilot may take an adjacent shortcut if it preserves the order of the body along the cycle and skips neither the food nor the tail. Every move reduces the forward distance to the current apple. At half capacity it follows the cycle directly to close gaps. This guarantees a clear from the supplied starting position on a supported open board. The full score is 572, with all 576 cells occupied.

**Board generation** protects the spawn, its first forward cell and the perimeter. A constraint on diagonal wall pairs keeps each open interior cell connected to the edge by two disjoint routes. Food is sampled uniformly from actual vacancies. Filling the last vacancy wins. Collisions freeze the last valid position.

## Measured results

On 20 seeds with 19 obstacles and a 10,000-move cap per run, both pilots started with identical boards, four-cell bodies and first apples.

| Pilot | Mean score | Score range | Reached 10,000 moves |
| --- | ---: | ---: | ---: |
| Supplied `getpath` | 57.3 | 33–79 | 0 / 20 |
| Coil A* | 254.3 | 245–268 | 20 / 20 |

The original planner stopped with legal moves still available on 18 boards. This comparison measures score and survival under the same move limit. It does not measure search speed. On longer tests the A* pilot eventually lost on seeds 0, 1, 2, 3 and 42. Circuit cleared all ten open boards on seeds 0–9 in 40,563–44,273 moves.

The [seed-by-seed CSV](benchmarks/comparison.csv) was collected using the pasted `getpath` and `Spot` definitions with the new engine supplying the same starting conditions to both pilots. The baseline treats the entire body as blocked, as in the original. Food uses a local seeded generator. Once the two snakes choose different paths, their vacant cells can differ, so later apples may differ too. The compact baseline in [compare.py](benchmarks/compare.py) reproduced every recorded row in this environment.

## Run experiments

```sh
python -m coil --seed 42 --paused
python -m coil --mode manual --speed 6
python -m coil --headless --seed 0 --runs 20 --steps 10000
python -m coil --headless --mode circuit --runs 10
python -m coil --headless --cols 32 --rows 18 --density 0.06 --seed 7
python -m benchmarks.compare
python -m unittest discover -s tests -v
```

The headless command writes one JSON record per run. A result of `limit` means the snake was still running when the move budget ran out. The default limit is 100,000. The seed defaults to zero for headless runs and is random in the window. Multiple runs increment the seed and wrap to zero after 999999. For exact comparisons use the same Python version.

Custom headless boards support 6–40 cells per side and wall fractions from 0 to 0.2. Circuit requires zero walls and at least one even side. Three display tests use SDL’s in-memory drivers and are skipped when pygame-ce is absent.

## Code map

| File | Responsibility |
| --- | --- |
| [model.py](coil/model.py) | Immutable board and snapshots, placement, movement and collisions |
| [planner.py](coil/planner.py) | A* search, post-meal simulation, escape checks and fallback moves |
| [circuit.py](coil/circuit.py) | Hamiltonian cycle, safe shortcuts and route preview |
| [session.py](coil/session.py) | Shared run logic and manual turn queue |
| [controls.py](coil/controls.py) | Input commands, pause, step, speed and fixed-step clock |
| [arena.py](coil/arena.py), [art.py](coil/art.py), [ui.py](coil/ui.py) | Cached art, playfield, live metrics and hit boxes |
| [app.py](coil/app.py), [__main__.py](coil/__main__.py) | Window, effects, event loop and headless CLI |

All game art is drawn in Pygame. Effects are generated locally. The bundled fonts are [Space Grotesk](https://github.com/floriankarsten/space-grotesk) and [IBM Plex Mono](https://github.com/IBM/plex). Their license texts are in [coil/fonts](coil/fonts/).
