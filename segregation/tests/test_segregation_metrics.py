"""Segregation metric behaviour and solver input validation."""

import numpy as np
import pytest

from src.grid import Grid, VelocityField
from src.metrics import centre_segregation_index, global_segregation_ratio
from src.solver import solve

from src.run_case import L_PHYS, C0_PHYS, T_PHYS, D_PHYS, rejection_source


def test_centre_index_detects_enrichment():
    grid = Grid(20, 20, 0.01, 0.01)
    c = np.full(grid.shape, 0.60)
    xx, yy = np.meshgrid(grid.x, grid.y, indexing="ij")
    c += 0.2 * np.exp(-((xx - 0.005) ** 2 + (yy - 0.005) ** 2) / (2.0 * 0.0015**2))
    idx = centre_segregation_index(c, grid)
    assert idx > 0.05
    assert global_segregation_ratio(c) > 1.0


def test_prescribed_flow_redistributes_rejected_solute():
    grid = Grid(16, 16, L_PHYS, L_PHYS)
    c0 = np.full(grid.shape, C0_PHYS)
    base = solve(grid, c0, D_PHYS, T_PHYS, source=rejection_source, safety=0.4)
    flow = VelocityField.recirculating(grid, 3.2e-8)
    moved = solve(
        grid, c0, D_PHYS, T_PHYS, velocity=flow, source=rejection_source, safety=0.4
    )
    relative_change = np.linalg.norm(moved.final - base.final) / np.linalg.norm(base.final)
    assert relative_change > 1.0e-3, "prescribed flow should change the solute field"
    assert abs(moved.mass[-1] - moved.mass[0] - moved.source_integral[-1]) < 1.0e-12


def test_solver_rejects_bad_inputs():
    grid = Grid(8, 8, 1.0, 1.0)
    with pytest.raises(ValueError):
        solve(grid, np.zeros((4, 4)), 1.0, 0.1)
    with pytest.raises(ValueError):
        Grid(1, 8, 1.0, 1.0)
    with pytest.raises(ValueError):
        centre_segregation_index(np.ones((8, 8)), grid, radius_frac=1e-6)
