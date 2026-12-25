import csv
from pathlib import Path


def load_trials():
    path = Path(__file__).parent / "data" / "trials.csv"
    with path.open(newline="", encoding="utf-8") as source:
        return [
            (int(row["trial"]), int(row["score"]), float(row["time_seconds"]))
            for row in csv.DictReader(source)
        ]
