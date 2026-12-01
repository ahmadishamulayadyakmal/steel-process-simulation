"""Structured cell-centred 2D grid and divergence-free face velocities.

Units are SI throughout: lengths in m, diffusivity in m^2/s, velocity in
m/s, concentration in wt% (mass fraction percent).
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class Grid:
    """Uniform Cartesian grid with ``nx * ny`` control volumes.

    Cell centres are at ``x = (i + 0.5) * dx`` and ``y = (j + 0.5) * dy``.
    """

    nx: int
    ny: int
    lx: float = 1.0
    ly: float = 1.0

    def __post_init__(self) -> None:
        if self.nx < 2 or self.ny < 2:
            raise ValueError("grid needs at least 2 cells per direction")
        if self.lx <= 0.0 or self.ly <= 0.0:
            raise ValueError("domain lengths must be positive")

    @property
    def dx(self) -> float:
        return self.lx / self.nx

    @property
    def dy(self) -> float:
        return self.ly / self.ny

    @property
    def x(self) -> np.ndarray:
        return (np.arange(self.nx) + 0.5) * self.dx

    @property
    def y(self) -> np.ndarray:
        return (np.arange(self.ny) + 0.5) * self.dy

    @property
    def shape(self) -> tuple[int, int]:
        return (self.nx, self.ny)

    @property
    def area(self) -> float:
        """Area of one control volume in m^2."""
        return self.dx * self.dy

    def field_from(self, fn) -> np.ndarray:
        """Evaluate a function of (x, y) at all cell centres."""
        xx, yy = np.meshgrid(self.x, self.y, indexing="ij")
        return np.asarray(fn(xx, yy), dtype=float)


@dataclass
class VelocityField:
    """Face velocities on a staggered layout.

    ``u`` has shape ``(nx + 1, ny)`` and is positive in +x; ``v`` has
    shape ``(nx, ny + 1)`` and is positive in +y. Boundary faces carry
    zero normal velocity for the no-flux case.
    """

    u: np.ndarray
    v: np.ndarray

    @classmethod
    def zero(cls, grid: Grid) -> "VelocityField":
        return cls(np.zeros((grid.nx + 1, grid.ny)), np.zeros((grid.nx, grid.ny + 1)))

    @classmethod
    def recirculating(cls, grid: Grid, amplitude: float) -> "VelocityField":
        """Divergence-free cell built from a discrete stream function.

        The stream function vanishes on the domain boundary, so the normal
        velocity there is zero. Corner values are differenced with the same
        stencils used by the flux divergence, making ``div(u)`` exactly zero
        to round-off on any rectangular grid.

        ``amplitude`` has units of m^2/s; peak speed scales as amplitude*pi/L.
        """
        xs = np.arange(grid.nx + 1) * grid.dx
        ys = np.arange(grid.ny + 1) * grid.dy
        xx, yy = np.meshgrid(xs, ys, indexing="ij")
        psi = amplitude * np.sin(np.pi * xx / grid.lx) * np.sin(np.pi * yy / grid.ly)
        u = (psi[:, 1:] - psi[:, :-1]) / grid.dy
        v = -(psi[1:, :] - psi[:-1, :]) / grid.dx
        return cls(u, v)

    def divergence(self, grid: Grid) -> np.ndarray:
        """Discrete cell divergence in 1/s (should be ~0 for recirculating)."""
        return (self.u[1:, :] - self.u[:-1, :]) / grid.dx + (
            self.v[:, 1:] - self.v[:, :-1]
        ) / grid.dy

    def peak_speed(self) -> float:
        return max(float(np.max(np.abs(self.u))), float(np.max(np.abs(self.v))))


def stable_dt(
    grid: Grid,
    diffusivity: float,
    velocity: VelocityField | None = None,
    safety: float = 0.5,
) -> float:
    """Explicit Euler stability limit from diffusion + upwind advection.

    The returned step satisfies ``dt * (2D/dx^2 + 2D/dy^2 + |u|max/dx +
    |v|max/dy) <= safety``. Dirichlet boundary cells have an extra diffusive
    contribution from the half-cell wall distance; keep ``safety <= 0.6``
    for Dirichlet runs (the default 0.5 is safe).
    """
    if velocity is None:
        velocity = VelocityField.zero(grid)
    if not 0.0 < safety <= 1.0:
        raise ValueError("safety factor must be in (0, 1]")
    rate = 2.0 * diffusivity * (1.0 / grid.dx**2 + 1.0 / grid.dy**2)
    rate += float(np.max(np.abs(velocity.u))) / grid.dx
    rate += float(np.max(np.abs(velocity.v))) / grid.dy
    if rate == 0.0:
        return np.inf
    return safety / rate
