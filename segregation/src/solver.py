"""Explicit finite-volume solver for 2D solute transport.

Equation solved (per unit depth):

    dC/dt + div(u C) = D laplacian(C) + S(x, y, t)

with first-order upwind advection, central diffusion and either zero-flux
(Neumann) or Dirichlet boundaries. The velocity is prescribed; it is not
computed from momentum or phase-change equations.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

import numpy as np

from .grid import Grid, VelocityField, stable_dt

NO_FLUX = "no_flux"


@dataclass
class Solution:
    """Saved snapshots of a transport run."""

    grid: Grid
    times: np.ndarray
    fields: np.ndarray
    mass: np.ndarray
    source_integral: np.ndarray

    @property
    def final(self) -> np.ndarray:
        return self.fields[-1]


def _broadcast(values, shape: tuple[int, ...]) -> np.ndarray:
    arr = np.asarray(values, dtype=float)
    return np.broadcast_to(arr, shape)


def _face_fluxes(
    c: np.ndarray,
    grid: Grid,
    diffusivity: float,
    velocity: VelocityField,
    boundary,
    t: float,
) -> tuple[np.ndarray, np.ndarray]:
    """Return total (diffusive + advective) face fluxes, positive in +x/+y."""
    nx, ny = grid.nx, grid.ny
    u, v = velocity.u, velocity.v
    fx = np.empty((nx + 1, ny))
    fy = np.empty((nx, ny + 1))

    # Interior faces: central diffusion + first-order upwind advection.
    fx[1:nx, :] = -diffusivity * (c[1:, :] - c[:-1, :]) / grid.dx
    fx[1:nx, :] += u[1:nx, :] * np.where(u[1:nx, :] > 0.0, c[:-1, :], c[1:, :])
    fy[:, 1:ny] = -diffusivity * (c[:, 1:] - c[:, :-1]) / grid.dy
    fy[:, 1:ny] += v[:, 1:ny] * np.where(v[:, 1:ny] > 0.0, c[:, :-1], c[:, 1:])

    if boundary == NO_FLUX:
        fx[0, :] = 0.0
        fx[nx, :] = 0.0
        fy[:, 0] = 0.0
        fy[:, ny] = 0.0
    elif callable(boundary):
        # Dirichlet: ghost value = 2*C_b - C_centre, so the half-cell face
        # flux uses a distance dx/2 (similarly dy/2 for y faces).
        c_left = _broadcast(boundary(0.0, grid.y, t), (ny,))
        c_right = _broadcast(boundary(grid.lx, grid.y, t), (ny,))
        c_bottom = _broadcast(boundary(grid.x, 0.0, t), (nx,))
        c_top = _broadcast(boundary(grid.x, grid.ly, t), (nx,))
        fx[0, :] = -diffusivity * (c[0, :] - c_left) / (grid.dx / 2.0) + u[0, :] * c_left
        fx[nx, :] = -diffusivity * (c_right - c[nx - 1, :]) / (grid.dx / 2.0)
        fx[nx, :] += u[nx, :] * c_right
        fy[:, 0] = -diffusivity * (c[:, 0] - c_bottom) / (grid.dy / 2.0)
        fy[:, 0] += v[:, 0] * c_bottom
        fy[:, ny] = -diffusivity * (c_top - c[:, ny - 1]) / (grid.dy / 2.0)
        fy[:, ny] += v[:, ny] * c_top
    else:
        raise ValueError("boundary must be 'no_flux' or a callable bc(x, y, t)")
    return fx, fy


def step(
    c: np.ndarray,
    grid: Grid,
    diffusivity: float,
    dt: float,
    velocity: VelocityField | None = None,
    boundary=NO_FLUX,
    source: Callable | None = None,
    t: float = 0.0,
) -> np.ndarray:
    """Advance one explicit Euler step and return a new concentration array."""
    if diffusivity < 0.0:
        raise ValueError("diffusivity must be non-negative")
    if dt <= 0.0:
        raise ValueError("dt must be positive")
    if velocity is None:
        velocity = VelocityField.zero(grid)
    fx, fy = _face_fluxes(c, grid, diffusivity, velocity, boundary, t)
    dc = -(fx[1:, :] - fx[:-1, :]) / grid.dx - (fy[:, 1:] - fy[:, :-1]) / grid.dy
    if source is not None:
        xx, yy = np.meshgrid(grid.x, grid.y, indexing="ij")
        dc = dc + np.asarray(source(xx, yy, t), dtype=float)
    return c + dt * dc


def total_mass(c: np.ndarray, grid: Grid) -> float:
    """Integrated solute mass per unit depth, in wt% * m^2."""
    return float(np.sum(c)) * grid.area


def solve(
    grid: Grid,
    c0: np.ndarray,
    diffusivity: float,
    t_end: float,
    dt: float | None = None,
    velocity: VelocityField | None = None,
    boundary=NO_FLUX,
    source: Callable | None = None,
    safety: float = 0.5,
    save_every: int = 0,
) -> Solution:
    """Run the solver to ``t_end`` and return saved snapshots.

    If ``dt`` is None it is chosen from :func:`stable_dt`. ``save_every``
    controls intermediate snapshots (0 saves only initial and final states).
    """
    if velocity is None:
        velocity = VelocityField.zero(grid)
    if dt is None:
        dt = stable_dt(grid, diffusivity, velocity, safety)
    if dt <= 0.0:
        raise ValueError("stable dt is non-positive; check grid and velocity")
    n_steps = max(1, int(np.ceil(t_end / dt)))
    dt = t_end / n_steps

    c = np.array(c0, dtype=float, copy=True)
    if c.shape != grid.shape:
        raise ValueError(f"c0 shape {c.shape} does not match grid {grid.shape}")

    times = [0.0]
    fields = [c.copy()]
    mass = [total_mass(c, grid)]
    source_integral = [0.0]
    xx, yy = np.meshgrid(grid.x, grid.y, indexing="ij")

    for n in range(n_steps):
        t = n * dt
        if source is not None:
            source_integral[-1] += dt * float(np.sum(source(xx, yy, t))) * grid.area
        c = step(c, grid, diffusivity, dt, velocity, boundary, source, t)
        t_next = (n + 1) * dt
        if save_every and (n + 1) % save_every == 0 and (n + 1) < n_steps:
            times.append(t_next)
            fields.append(c.copy())
            mass.append(total_mass(c, grid))
            source_integral.append(source_integral[-1])

    times.append(t_end)
    fields.append(c.copy())
    mass.append(total_mass(c, grid))
    source_integral.append(source_integral[-1])

    return Solution(
        grid=grid,
        times=np.asarray(times),
        fields=np.asarray(fields),
        mass=np.asarray(mass),
        source_integral=np.asarray(source_integral),
    )
