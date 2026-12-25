# Coil — Autonomous Snake

Coil is the primary game in this repository: a desktop Snake game with A*,
Circuit, and manual pilots.

[Watch Coil gameplay](apps/coil/assets/Coil-gameplay.mp4) ·
[Read the full game guide](apps/coil/README.md)

## Quick start

```bash
cd apps/coil
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python snake.py
```

On Windows, create the environment with `py -m venv .venv`, then use
`.venv\Scripts\python.exe` for the install and run commands.

Press `1`, `2`, or `3` to switch pilots. Use `H` to see all controls.

## Results

On 20 identical seeded boards with a 10,000-move limit, Coil A* averaged 254.3
points and reached the limit on all 20 runs. The supplied original planner
averaged 57.3 and reached the limit on none. This compares score and survival,
not search speed. See the
[methodology](apps/coil/README.md#measured-results) and
[seed-by-seed results](apps/coil/benchmarks/comparison.csv).

## Repository layout

```text
apps/coil/   Primary game, source, tests, and gameplay video
legacy/      Original standalone games, analysis, data, and references
docs/        Repository-level installation guide
.github/     CI for Coil and the legacy project
```

The original games and trial records are retained under [legacy/](legacy/README.md).
