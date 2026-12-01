"""Dimensionless segregation metrics computed from a concentration field."""

from __future__ import annotations

import numpy as np

from .grid import Grid


def centre_segregation_index(c: np.ndarray, grid: Grid, radius_frac: float = 0.25) -> float:
    """Relative enrichment of the central disc versus the domain mean.

    ``index = mean(C in central disc) / mean(C whole domain) - 1``.
    A positive value means positive (centre) segregation.
    """
    if not 0.0 < radius_frac <= 1.0:
        raise ValueError("radius_frac must be in (0, 1]")
    xx, yy = np.meshgrid(grid.x, grid.y, indexing="ij")
    rx = radius_frac * grid.lx / 2.0
    ry = radius_frac * grid.ly / 2.0
    mask = ((xx - grid.lx / 2.0) / rx) ** 2 + ((yy - grid.ly / 2.0) / ry) ** 2 <= 1.0
    if not np.any(mask):
        raise ValueError("radius_frac too small for this grid")
    return float(np.mean(c[mask]) / np.mean(c) - 1.0)


def global_segregation_ratio(c: np.ndarray) -> float:
    """Maximum to mean concentration ratio (dimensionless)."""
    return float(np.max(c) / np.mean(c))
