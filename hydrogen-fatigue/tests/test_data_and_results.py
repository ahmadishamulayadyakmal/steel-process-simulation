"""Dataset integrity, group-splitting and results/reproducibility checks."""

import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

from h2icme import data
from h2icme.pipeline import _split, compute_results, core_results

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def results():
    return compute_results(ROOT / "data/synthetic_hafc.csv", ROOT / "data/MANIFEST.json")


def test_synthetic_dataset_is_deterministic_and_integrity_checked():
    a = data.generate_rows(seed=1234)
    b = data.generate_rows(seed=1234)
    c = data.generate_rows(seed=9999)
    assert a == b
    assert a != c  # seed actually changes the lognormal scatter

    raw = (ROOT / "data/synthetic_hafc.csv").read_bytes()
    assert b"\r\n" not in raw  # checksummed bytes must survive any checkout platform
    rows = data.load_dataset(ROOT / "data/synthetic_hafc.csv")
    manifest = json.loads((ROOT / "data/MANIFEST.json").read_text(encoding="utf-8"))
    assert len(rows) == manifest["rows"] == 540
    assert data.sha256_file(ROOT / "data/synthetic_hafc.csv") == manifest["sha256"]
    assert all(np.isfinite(r["dadN_m_per_cycle"]) and r["dadN_m_per_cycle"] > 0 for r in rows)
    assert all(10.0 <= r["dK_MPa_sqrtm"] <= 40.0 for r in rows)
    assert all(r["temperature_C"] == 25.0 and r["R_ratio"] == 0.1 for r in rows)


def test_group_split_has_no_holdout_pressure_leakage():
    rows = data.load_dataset(ROOT / "data/synthetic_hafc.csv")
    train, test, holdouts = _split(rows)
    for grade, holdout_p in holdouts.items():
        train_pressures = {r["pressure_MPa"] for r in train if r["grade"] == grade}
        assert holdout_p not in train_pressures
        assert {r["pressure_MPa"] for r in test[grade]} == {holdout_p}
    assert len(train) + sum(len(v) for v in test.values()) == len(rows)


def test_surrogate_beats_air_baseline_on_interpolation(results):
    p = results["pooled"]
    assert p["surrogate_mae_log10_m_per_cycle"] < 0.2  # dex, factor <1.6 in da/dN
    assert p["improvement_factor_vs_baseline"] > 2.0
    for grade, g in results["per_grade"].items():
        assert g["surrogate_mae_log10_m_per_cycle"] < g["air_paris_baseline_mae_log10_m_per_cycle"]
        assert 0.0 <= g["held_out_pressure_coverage"] <= 1.0
        assert g["conformal_half_width_dex"] > 0.0


def test_hydrogen_reduces_predicted_life_with_conformal_band(results):
    s = results["life_scenario"]
    assert 0.0 < s["cycles_h2_conformal_low"] < s["cycles_h2_surrogate"] < s["cycles_h2_conformal_high"]
    assert s["cycles_h2_surrogate"] < s["cycles_air_baseline"]
    assert 0.0 < s["life_reduction_percent"] < 100.0


def test_life_band_is_labelled_as_rate_scaling_not_a_calibrated_interval():
    # A conformal band on da/dN does not retain 90% coverage after integration.
    report = (ROOT / "results/results.md").read_text(encoding="utf-8")
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "rate-scaling band" in report
    assert "not a calibrated interval for life" in report
    assert "rate-scaling band" in readme


def _assert_nested_close(actual, expected, path="root"):
    """Compare nested results with float tolerance, not exact text/repr equality."""
    if isinstance(actual, dict):
        assert isinstance(expected, dict), f"{path}: type mismatch"
        assert set(actual) == set(expected), f"{path}: key mismatch"
        for key in actual:
            _assert_nested_close(actual[key], expected[key], f"{path}.{key}")
    elif isinstance(actual, (list, tuple)):
        assert isinstance(expected, (list, tuple)), f"{path}: type mismatch"
        assert len(actual) == len(expected), f"{path}: length mismatch"
        for i, (a, e) in enumerate(zip(actual, expected)):
            _assert_nested_close(a, e, f"{path}[{i}]")
    elif isinstance(actual, float) or isinstance(expected, float):
        assert actual == pytest.approx(expected, rel=1e-9, abs=1e-12), f"{path}: {actual} != {expected}"
    else:
        assert actual == expected, f"{path}: {actual} != {expected}"


def test_committed_results_are_reproducible_and_readme_is_synced(results):
    committed = json.loads((ROOT / "results/results.json").read_text(encoding="utf-8"))
    # Float last-bit differences are expected across BLAS/platform builds; compare
    # numerically instead of requiring identical JSON reprs.
    _assert_nested_close(core_results(committed), core_results(results))
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    s = results["life_scenario"]
    assert f"{s['cycles_air_baseline']:,.0f}" in readme
    assert f"{s['cycles_h2_surrogate']:,.0f}" in readme
    assert f"{s['life_reduction_percent']:.1f}%" in readme


def test_cli_runs_from_repository_root(tmp_path):
    env = dict(os.environ, PYTHONPATH=str(ROOT / "src"))
    proc = subprocess.run(
        [sys.executable, "-m", "h2icme.cli", "--out", str(tmp_path)],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert proc.returncode == 0, proc.stderr
    assert (tmp_path / "results.json").is_file()
    assert (tmp_path / "results.md").is_file()
