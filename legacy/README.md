# Legacy Snake games and analysis

This folder preserves the repository's original standalone A* and manual Snake
games, their trial data, analysis scripts, and research assets. The actively
maintained game is [Coil](../apps/coil/README.md).

Install legacy dependencies from this directory:

```bash
python3 -m pip install -r requirements.txt
```

Run a game or analysis from `legacy/`:

```bash
python3 games/snake_game_with_Astar.py
python3 games/snake_game_manual.py
python3 -m analysis.snake_tripplot_trials
```

All recorded scores and durations are stored in
[`analysis/data/trials.csv`](analysis/data/trials.csv). See
[INSTALLATION.md](INSTALLATION.md) for additional commands.
