"""Verification metrics and end-to-end report integrity."""

import math

import pytest

from scripts.run_case import build_report, load_config
from src.verification import grid_convergence, mms_laplacian_order, relative_error


def test_gci_recovers_known_second_order_sequence():
    # Errors 0.1, 0.025, 0.00625 -> exact factor 4 per refinement.
    metrics = grid_convergence([0.9, 0.975, 0.99375], refinement=2.0)
    assert metrics["apparent_order"] == pytest.approx(2.0, rel=1e-9)
    assert 0.0 < metrics["gci_fine_percent"] < 1.0


def test_gci_rejects_nonmonotone_values():
    with pytest.raises(ValueError):
        grid_convergence([1.0, 1.2, 1.1])


def test_mms_diffusion_operator_is_second_order():
    metrics = mms_laplacian_order()
    assert 1.8 < metrics["observed_order"] < 2.2
    assert all(a > b for a, b in zip(metrics["l2_errors"], metrics["l2_errors"][1:]))


def test_relative_error_uses_reference_as_denominator():
    assert relative_error(1.05, 1.0) == pytest.approx(0.05)
    with pytest.raises(ValueError):
        relative_error(1.0, 0.0)


def test_end_to_end_report_from_case_config():
    cfg = load_config()
    cfg["stefan_benchmark"]["t_end_s"] = 600.0
    cfg["stefan_benchmark"]["grid_cells"] = [40, 80, 160]
    report = build_report(cfg)

    headline = report["headline"]
    assert headline["finest_front_error_percent"] < 1.0
    assert headline["energy_conservation_error"] < 1e-8
    assert headline["mms_observed_order"] >= 1.8
    assert math.isfinite(headline["gci_fine_percent"])
    assert report["alloy"]["freezing_range_K"] > 0.0
    assert len(report["runs"]) == 3
