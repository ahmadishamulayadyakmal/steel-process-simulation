"""Mass-conservation checks with units wt% and m^2."""

import numpy as np

from src.grid import Grid, VelocityField
from src.solver import solve


def test_no_flux_diffusion_conserves_total_solute():
    grid = Grid(24, 24, 0.01, 0.01)
    c0 = np.full(grid.shape, 0.60)
    c0[4:8, 10:14] = 1.20
    sol = solve(grid, c0, 5.0e-9, 120.0, safety=0.4)
    drift = abs(sol.mass[-1] - sol.mass[0]) / abs(sol.mass[0])
    assert drift < 1.0e-12, f"relative mass drift {drift:.3e}"


def test_recirculating_velocity_is_discretely_divergence_free():
    grid = Grid(20, 30, 0.01, 0.008)
    velocity = VelocityField.recirculating(grid, 3.2e-8)
    div = velocity.divergence(grid)
    assert np.max(np.abs(div)) < 1.0e-12
    assert np.max(np.abs(velocity.u[0, :])) < 1.0e-18  # west wall
    assert np.max(np.abs(velocity.u[-1, :])) < 1.0e-18  # east wall
    assert np.max(np.abs(velocity.v[:, 0])) < 1.0e-18  # south wall
    assert np.max(np.abs(velocity.v[:, -1])) < 1.0e-18  # north wall


def test_advection_diffusion_conserves_total_solute():
    grid = Grid(20, 20, 0.01, 0.01)
    velocity = VelocityField.recirculating(grid, 3.2e-8)
    c0 = np.full(grid.shape, 0.60)
    c0[2:6, 2:6] = 1.0
    sol = solve(grid, c0, 5.0e-9, 100.0, velocity=velocity, safety=0.4)
    drift = abs(sol.mass[-1] - sol.mass[0]) / abs(sol.mass[0])
    assert drift < 1.0e-12, f"relative mass drift with flow {drift:.3e}"


def test_source_addition_matches_integrated_source():
    grid = Grid(16, 16, 0.01, 0.01)
    velocity = VelocityField.recirculating(grid, 3.2e-8)
    c0 = np.full(grid.shape, 0.60)

    def source(x, y, t):
        return 2.0e-4 * np.exp(-t / 300.0) * np.exp(
            -((x - 0.005) ** 2 + (y - 0.005) ** 2) / (2.0 * 0.002**2)
        )

    sol = solve(grid, c0, 5.0e-9, 200.0, velocity=velocity, source=source, safety=0.4)
    added = sol.mass[-1] - sol.mass[0]
    relative_error = abs(added - sol.source_integral[-1]) / abs(sol.source_integral[-1])
    assert added > 0.0
    assert relative_error < 1.0e-10, f"source balance error {relative_error:.3e}"
