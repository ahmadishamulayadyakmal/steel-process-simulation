"""Minimal 2D finite-volume solute transport case study (C07).

This package implements diffusion + prescribed advection + an optional
source term on a structured cell-centred grid. It is deliberately NOT a
multiphase CFD solver: the velocity field is prescribed, not solved for.
"""

from .grid import Grid, VelocityField, stable_dt
from .solver import Solution, solve, step, total_mass
from .metrics import centre_segregation_index, global_segregation_ratio

__all__ = [
    "Grid",
    "VelocityField",
    "stable_dt",
    "Solution",
    "solve",
    "step",
    "total_mass",
    "centre_segregation_index",
    "global_segregation_ratio",
]

__version__ = "0.2.0"
