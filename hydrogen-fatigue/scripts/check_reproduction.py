"""Compare regenerated results with the committed results.

Usage (from hydrogen-fatigue/):
    PYTHONPATH=src python -m h2icme.cli --out <dir>
    PYTHONPATH=src python scripts/check_reproduction.py <dir>
"""

import json
import math
import sys
from pathlib import Path

from h2icme.pipeline import core_results


def close(actual, expected, path="root"):
    if isinstance(actual, dict):
        assert set(actual) == set(expected), f"{path}: keys differ"
        for key in actual:
            close(actual[key], expected[key], f"{path}.{key}")
    elif isinstance(actual, (list, tuple)):
        assert len(actual) == len(expected), f"{path}: length differs"
        for i, (a, e) in enumerate(zip(actual, expected)):
            close(a, e, f"{path}[{i}]")
    elif isinstance(actual, float) or isinstance(expected, float):
        assert math.isclose(actual, expected, rel_tol=1e-9, abs_tol=1e-12), f"{path}: {actual} != {expected}"
    else:
        assert actual == expected, f"{path}: {actual} != {expected}"


if __name__ == "__main__":
    committed = json.loads(Path("results/results.json").read_text())
    regenerated = json.loads((Path(sys.argv[1]) / "results.json").read_text())
    close(core_results(committed), core_results(regenerated))
    print("regenerated scientific results match committed results")
