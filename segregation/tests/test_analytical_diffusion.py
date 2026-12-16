"""Code verification against analytical diffusion eigenmodes."""

import numpy as np

from src.analytical import relative_l2, two_mode_field
from src.grid import Grid, stable_dt
from src.solver import solve


def _verify_error(n: int) -> float:
    grid = Grid(n, n, 1.0, 1.0)
    c0 = grid.field_from(lambda x, y: two_mode_field(x, y, 0.0, 1.0))
    dt = stable_dt(grid, 1.0, safety=0.4)
    sol = solve(grid, c0, 1.0, 0.05, dt=dt, boundary=lambda x, y, t: 0.0)
    exact = grid.field_from(lambda x, y: two_mode_field(x, y, 0.05, 1.0))
    return relative_l2(sol.final, exact)


def test_numerical_solution_matches_analytical_decay():
    error = _verify_error(32)
    assert error < 5.0e-3, f"relative L2 error {error:.3e} too large"


def test_error_decreases_under_grid_refinement():
    coarse = _verify_error(16)
    fine = _verify_error(32)
    assert fine < coarse / 3.0, f"expected ~2nd order, got {coarse:.3e} -> {fine:.3e}"


def test_dirichlet_run_stays_stable_with_default_time_step():
    grid = Grid(32, 32, 1.0, 1.0)
    c0 = grid.field_from(lambda x, y: two_mode_field(x, y, 0.0, 1.0))
    sol = solve(grid, c0, 1.0, 0.2, boundary=lambda x, y, t: 0.0)
    assert np.all(np.isfinite(sol.final))
    assert np.max(np.abs(sol.final)) < np.max(np.abs(c0))


def test_relative_l2_rejects_zero_reference():
    try:
        relative_l2(np.ones((2, 2)), np.zeros((2, 2)))
    except ValueError:
        return
    raise AssertionError("relative_l2 should reject a zero reference field")
