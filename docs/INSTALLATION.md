# Install and run Coil

Use Python 3.10 or newer. Start in the root of this repository. The desktop game needs a display. The simulation and benchmark run with the Python standard library.

## macOS or Linux

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install ./apps/coil
coil
```

## Windows PowerShell

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install .\apps\coil
.\.venv\Scripts\coil.exe
```

If the environment is inactive, use `.venv/bin/coil` on macOS or Linux, or `.\.venv\Scripts\coil.exe` on Windows. You can also start the game with the environment's `python -m coil`. The package bundles its fonts and notices.

## Run from the checkout

To work on Coil, activate the virtual environment and use an editable install from the repository root.

```sh
python -m pip install -e ./apps/coil
coil --seed 418213 --at-step 934
```

The source-only workflow also works. From `apps/coil`, install `python -m pip install -r requirements.txt`, then run `python snake.py` or `python -m coil`. The dependency is `pygame-ce`. It imports as `pygame`.

## Run without a display

From the repository root, change to the game directory and run a seeded simulation. You can skip the desktop installation entirely.

```sh
cd apps/coil
python -m coil --headless --seed 42 --steps 1000
python -m coil --headless --mode circuit --seed 0
python -m benchmarks.compare --check
```

Use `python3` or `py` if that is how you normally launch Python. The first two commands write JSON. The third checks the [recorded study](../apps/coil/benchmarks/README.md) from the checkout.

## Common issues

- **Command not found.** Activate the environment where you installed the game or use its executable directly. Run `python -m pip show coil-snake` to check that interpreter.
- **An edit is missing.** A regular install copies the package. Use the editable install above while developing.
- **No available video device.** Use `--headless` on a server. The test suite uses SDL's in-memory display to check the UI.
- **Running the historical games.** Use a [separate legacy environment](../CONTRIBUTING.md#legacy-checks). The original games use a different Pygame distribution with the same import name.

[Game guide](../apps/coil/README.md) · [Development checks](../CONTRIBUTING.md) · [Repository overview](../README.md)
