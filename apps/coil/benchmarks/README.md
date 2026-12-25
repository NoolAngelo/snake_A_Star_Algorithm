# Reproduce the Snake planner comparison

From the repository root, use Python 3.10 or later. The comparison needs only the standard library.

```sh
cd apps/coil
python -m benchmarks.compare --check
```

The check reruns both planners on seeds 0–19. It parses [comparison.csv](comparison.csv),
checks the header, row count, seed order and every result field, then summarizes the
rerun. A mismatch exits with status 1 and reports the first difference on standard error.
To save a fresh table without changing the reference file, run
`python -m benchmarks.compare > rerun.csv` from the same directory.

## Recorded results

| Planner | Mean points | Range | Moves across 20 runs | Runs at the 10,000-move cap |
| --- | ---: | ---: | ---: | ---: |
| Static A* | 57.3 | 33–79 | 21,313 | 0 / 20 |
| Coil A* | 254.3 | 245–268 | 200,000 | 20 / 20 |

The static planner stopped with `no path` on every seed. On 18 boards it still had
at least one legal next move. A legal step alone does not establish that the snake
could reach the apple. Seeds 6 and 9 had no legal moves left.

## What the comparison measures

Each planner gets its own Coil game with the same seed, 25 × 25 board, 19 walls
and four-cell snake. Before moving, the runner checks that the boards and full
starting states match, including the first apple. Each apple scores one point.
Later apples can differ because each game samples from its own vacant cells.

The `old_` columns use the pathfinding rules of the supplied
[`getpath` and `Spot` code](../../../legacy/games/snake_game_with_Astar.py).
The recorded study used those definitions directly. The [rerun](compare.py)
implements the same static-body search with Euclidean distance, left/up/right/down
neighbor order and insertion-order ties. It follows each route to the apple and
stops if the next search fails. The standalone game's one-cell start, random wall
placement, graphics and timing are outside this comparison. The historical
[trial data](../../../legacy/analysis/data/trials.csv) are a separate experiment.

The `new_` columns use [Coil's A* pilot](../coil/planner.py), which considers
when the tail moves and checks whether the snake has an escape after eating.
`limit` means the game was still running at the cap. A win or loss takes priority
even on the last move. The results describe score and survival over these 20
starts. They cannot establish search speed, indefinite survival or performance
on other board distributions.
