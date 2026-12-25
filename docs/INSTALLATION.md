# Install and run Coil

Coil requires Python 3.10 or later and a desktop display.

From the repository root:

```bash
cd apps/coil
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python snake.py
```

On Windows, run `py -m venv .venv`, then
`.venv\Scripts\python.exe -m pip install -r requirements.txt` and
`.venv\Scripts\python.exe snake.py`.

Run Coil's tests from `apps/coil` with
`python -m unittest discover -s tests -v`. For modes, controls, and headless
experiments, see the [full game guide](../apps/coil/README.md).

The original Snake implementations and analysis tools remain available in
[legacy/](../legacy/README.md).
