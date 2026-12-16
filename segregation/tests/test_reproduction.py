"""Clean-checkout reproduction and evidence-integrity checks."""

import hashlib
import subprocess
import sys

from src.run_case import BENCH, ROOT

CANONICAL = (
    "diffusion_convergence.csv",
    "mass_balance.csv",
    "segregation_metrics.csv",
)


def _digest(path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_case_runs_from_repo_root_and_smoke_keeps_canonical_results():
    before = {name: _digest(BENCH / name) for name in CANONICAL}
    result = subprocess.run(
        [sys.executable, "-m", "src.run_case", "--smoke"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    assert "relative mass drift" in result.stdout
    after = {name: _digest(BENCH / name) for name in CANONICAL}
    assert after == before, "smoke run must not overwrite the documented CSV results"
    assert (BENCH / "smoke" / CANONICAL[0]).is_file()
