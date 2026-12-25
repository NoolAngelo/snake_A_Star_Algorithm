# Legacy installation and usage

From the `legacy/` directory, install the dependencies:

```bash
python3 -m pip install -r requirements.txt
```

Run the games:

```bash
python3 games/snake_game_with_Astar.py
python3 games/snake_game_manual.py
```

Run analysis modules from the same directory:

```bash
python3 -m analysis.snake_tripplot_trials
python3 -m analysis.advanced_performance_analysis
python3 -m analysis.performance_comparison
```

Other analysis tools and trial data are listed in the
[legacy README](README.md).
