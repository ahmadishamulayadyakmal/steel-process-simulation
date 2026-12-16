"""Analytical diffusion solutions used for code verification."""

from __future__ import annotations

import numpy as np


def decaying_mode(
    x,
    y,
    t: float,
    mx: int,
    my: int,
    amplitude: float,
    diffusivity: float,
    lx: float = 1.0,
    ly: float = 1.0,
):
    """Sine eigenmode of the diffusion equation with zero Dirichlet walls.

    C(t) = A sin(mx*pi*x/Lx) sin(my*pi*y/Ly)
           * exp(-D*pi^2*((mx/Lx)^2 + (my/Ly)^2)*t)
    """
    decay = np.exp(
        -diffusivity * np.pi**2 * ((mx / lx) ** 2 + (my / ly) ** 2) * t
    )
    return amplitude * np.sin(mx * np.pi * x / lx) * np.sin(my * np.pi * y / ly) * decay


def two_mode_field(x, y, t: float, diffusivity: float, lx: float = 1.0, ly: float = 1.0):
    """Verification initial condition: modes (1,1) and (2,1).

    Amplitudes are 1.0 and 0.5 (dimensionless) so the field is non-trivial
    and the second mode decays faster, exercising both spatial scales.
    """
    return decaying_mode(x, y, t, 1, 1, 1.0, diffusivity, lx, ly) + decaying_mode(
        x, y, t, 2, 1, 0.5, diffusivity, lx, ly
    )


def relative_l2(numerical: np.ndarray, exact: np.ndarray) -> float:
    """L2 error norm normalised by the exact field's L2 norm."""
    denom = np.sqrt(np.mean(exact**2))
    if denom == 0.0:
        raise ValueError("exact field has zero norm")
    return float(np.sqrt(np.mean((numerical - exact) ** 2)) / denom)
