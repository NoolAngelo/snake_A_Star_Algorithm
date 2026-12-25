# Contributing to Coil

Start with the [editable install](docs/INSTALLATION.md#run-from-the-checkout). Keep the active game under `apps/coil`. The [legacy collection](legacy/README.md) preserves the earlier games, analysis and trial records.

## Reproduce a problem

Include the Python and pygame-ce versions, OS, pilot, seed and last successful move. For example, `coil --seed 418213 --at-step 934` opens a known position. Press **I** to inspect the plan. For Manual, include the sequence of turns. For a custom simulation, include the complete headless command and JSON line.

## Find the right code

| Change | Start here |
| --- | --- |
| Movement, growth, walls and food | [model.py](apps/coil/coil/model.py) |
| Route search and escape checks | [planner.py](apps/coil/coil/planner.py) |
| Hamiltonian cycle and shortcuts | [circuit.py](apps/coil/coil/circuit.py) |
| Applying moves and projecting a plan | [session.py](apps/coil/coil/session.py) |
| Pause, inspection and stepping | [controls.py](apps/coil/coil/controls.py) |
| Board, sprites and interface | [arena.py](apps/coil/coil/arena.py), [art.py](apps/coil/coil/art.py), [ui.py](apps/coil/coil/ui.py) |
| Desktop and command line | [app.py](apps/coil/coil/app.py), [__main__.py](apps/coil/coil/__main__.py) |

The engine represents a cell as `y * cols + x`. A body's first cell is the head. A plan lists future cells in order, excluding the current head. The first move is binding. Reading a preview must leave the game, pilot history and food generator untouched.

## Check a change

With the Coil environment active, start at the repository root.

```sh
cd apps/coil
python -m pip install ruff
ruff check .
ruff format --check .
python -m unittest discover -s tests -v
python -S -m unittest discover -s tests
python -m benchmarks.compare --check
```

The first test run covers SDL input and drawing. The second removes site packages so desktop tests skip and the engine must work on its own. The [benchmark check](apps/coil/benchmarks/README.md) compares every value in the recorded study. For an intentional policy change, save a new result separately and explain the differences. Keep the original reference available.

For a UI change, inspect the running game at a smaller window size as well as the default. Check the inspector with a one-cell fallback, a longer route and an ended game. Include a capture and the command to recreate it. For a packaging change, build a wheel and test `coil --headless --steps 100` from outside the checkout in a clean environment.

## Legacy checks

Use a fresh environment for the original games. They depend on `pygame`, while Coil uses `pygame-ce`. Both distributions provide the same Python import. These commands use Python 3.12 on macOS or Linux, starting at the repository root.

```sh
cd legacy
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m unittest discover -s tests -v
```

The [test workflow](.github/workflows/tests.yml) runs the two projects in separate jobs.
