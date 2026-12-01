"""Verification metrics: front error, energy audit, MMS order and GCI.

These are code-verification quantities, not plant validation. Every value
is computed locally from the solver in ``src/enthalpy.py`` and the
analytical solution in ``src/stefan.py``.
"""

from __future__ import annotations

import math

from .enthalpy import SimulationResult


def relative_error(computed: float, reference: float) -> float:
    """Absolute relative error |c-r|/|r| [-]."""
    if reference == 0.0:
        raise ValueError("reference must be non-zero")
    return abs(computed - reference) / abs(reference)


def front_error(
    result: SimulationResult, analytical_front_m: float
) -> dict[str, float]:
    """Compare the numerical interface to the Stefan front."""
    return {
        "numerical_front_m": result.front_m,
        "analytical_front_m": analytical_front_m,
        "absolute_error_m": abs(result.front_m - analytical_front_m),
        "relative_error": relative_error(result.front_m, analytical_front_m),
    }


def grid_convergence(
    values: list[float], refinement: float = 2.0
) -> dict[str, float]:
    """Richardson apparent order and fine-grid GCI from three solutions.

    ``values`` must be ordered coarse -> medium -> fine on uniformly
    refined grids and converge monotonically. Uses the standard Richardson
    extrapolation estimate

        p = ln|(s2-s1)/(s3-s2)| / ln(r),
        GCI_fine = 1.25 * |s3-s2| / (|s3| * (r**p - 1))

    (Roache, 1998; Celik et al., 2008; reported here as a code-verification
    procedure, not as external case data).
    """
    if len(values) != 3:
        raise ValueError("exactly three grid levels are required")
    s1, s2, s3 = values
    d12, d23 = s2 - s1, s3 - s2
    if d12 == 0.0 or d23 == 0.0:
        raise ValueError("grid differences must be non-zero")
    if d12 * d23 < 0.0:
        raise ValueError("values must be monotone across grids")
    p = math.log(abs(d12 / d23)) / math.log(refinement)
    denominator = refinement**p - 1.0
    if denominator <= 0.0:
        raise ValueError("non-positive GCI denominator; check ordering")
    gci_fine = 1.25 * abs(d23) / (abs(s3) * denominator)
    richardson_extrapolated = s3 + d23 / denominator
    return {
        "apparent_order": p,
        "gci_fine_fraction": gci_fine,
        "gci_fine_percent": 100.0 * gci_fine,
        "richardson_value": richardson_extrapolated,
    }


def mms_laplacian_order(
    grid_sizes: tuple[int, int, int] = (40, 80, 160), domain_m: float = 1.0
) -> dict[str, object]:
    """Manufactured-solution check of the centred diffusion operator.

    Choose u(x) = sin(pi*x/L), for which u''(x) = -(pi/L)^2*u(x) exactly.
    Apply the same centred stencil used by the solver on a node-centred
    grid with exact Dirichlet data at x=0 and x=L. The discrete L2 norm of
    the residual should fall by ~4x per grid halving (order ~2).
    """
    n_coarse, n_medium, n_fine = grid_sizes
    if not (n_coarse < n_medium < n_fine):
        raise ValueError("grid sizes must be increasing")

    errors: list[float] = []
    for n in (n_coarse, n_medium, n_fine):
        dx = domain_m / n
        k2 = (math.pi / domain_m) ** 2
        sq = 0.0
        count = 0
        for i in range(1, n):
            x = i * dx
            u = math.sin(math.pi * x / domain_m)
            u_left = math.sin(math.pi * (x - dx) / domain_m)
            u_right = math.sin(math.pi * (x + dx) / domain_m)
            d2u_h = (u_left - 2.0 * u + u_right) / (dx * dx)
            residual = d2u_h + k2 * u
            sq += residual * residual
            count += 1
        errors.append(math.sqrt(sq / count))

    order_1 = math.log(errors[0] / errors[1]) / math.log(2.0)
    order_2 = math.log(errors[1] / errors[2]) / math.log(2.0)
    return {
        "grid_sizes": list(grid_sizes),
        "l2_errors": errors,
        "observed_orders": [order_1, order_2],
        "observed_order": 0.5 * (order_1 + order_2),
        "manufactured_solution": "u(x)=sin(pi*x/L), u''=-(pi/L)^2*u",
    }
