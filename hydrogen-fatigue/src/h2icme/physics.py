"""Closed-form and numerical physics kernels (units are explicit in names).

Paris law:  da/dN = C * (delta_K)**m
    delta_K : MPa*sqrt(m)  (stress-intensity-factor range)
    da/dN   : m/cycle
    C       : m/cycle / (MPa*sqrt(m))**m
"""

from __future__ import annotations

import numpy as np


def paris_rate(C: float, m: float, dK_MPa_sqrtm: float | np.ndarray) -> float | np.ndarray:
    """Paris-law crack growth rate in m/cycle for dK in MPa*sqrt(m)."""
    dK = np.asarray(dK_MPa_sqrtm, dtype=float)
    if np.any(dK <= 0):
        raise ValueError("delta_K must be positive (MPa*sqrt(m))")
    out = C * dK**m
    return float(out) if out.ndim == 0 else out


def hydrogen_factor(
    pressure_MPa: float,
    dK_MPa_sqrtm: float | np.ndarray,
    alpha: float = 3.0,
    beta: float = 0.7,
    gamma: float = 0.5,
    p_ref_MPa: float = 10.0,
    dK_ref_MPa_sqrtm: float = 20.0,
    dK_th_MPa_sqrtm: float = 5.0,
) -> float | np.ndarray:
    """Synthetic hydrogen acceleration multiplier (dimensionless).

    Deliberately non-separable in pressure and delta_K: the pressure exponent
    beta=0.7 is different from the surrogate's sqrt(p) basis, so interpolation
    to an untrained pressure is not exact. Air (p=0) gives 1.0.
    """
    if pressure_MPa < 0:
        raise ValueError("pressure_MPa must be non-negative")
    dK = np.asarray(dK_MPa_sqrtm, dtype=float)
    if pressure_MPa == 0:
        out = np.ones_like(dK)
        return float(out) if out.ndim == 0 else out
    effective = np.maximum(dK, dK_th_MPa_sqrtm) / dK_ref_MPa_sqrtm
    out = 1.0 + alpha * (pressure_MPa / p_ref_MPa) ** beta * effective**gamma
    return float(out) if out.ndim == 0 else out


def delta_k_from_crack(a_m: float | np.ndarray, dSigma_MPa: float, Y: float = 1.12) -> float | np.ndarray:
    """delta_K in MPa*sqrt(m) from crack length a in m and stress range in MPa."""
    a = np.asarray(a_m, dtype=float)
    if np.any(a <= 0):
        raise ValueError("crack length must be positive (m)")
    out = Y * dSigma_MPa * np.sqrt(np.pi * a)
    return float(out) if out.ndim == 0 else out


def cycles_to_failure(
    rate_fn,
    a0_m: float,
    a_end_m: float,
    dSigma_MPa: float,
    Y: float = 1.12,
    n_steps: int = 4000,
) -> float:
    """Integrate da/(da/dN) from a0 to a_end using a log-spaced grid.

    rate_fn(dK_MPa_sqrtm) -> da/dN in m/cycle. Returns cycles.
    """
    if not 0 < a0_m < a_end_m:
        raise ValueError("require 0 < a0_m < a_end_m")
    a = np.geomspace(a0_m, a_end_m, n_steps)
    dK = delta_k_from_crack(a, dSigma_MPa, Y)
    rate = np.asarray(rate_fn(dK), dtype=float)
    if np.any(rate <= 0) or not np.all(np.isfinite(rate)):
        raise ValueError("rate_fn returned non-positive or non-finite rates")
    inv_rate = 1.0 / rate
    # Manual trapezoidal rule: works with numpy 1.26 as well as 2.x.
    return float(np.sum(np.diff(a) * (inv_rate[:-1] + inv_rate[1:]) / 2.0))


def cycles_analytic_m2(
    C: float, a0_m: float, a_end_m: float, dSigma_MPa: float, Y: float = 1.12
) -> float:
    """Analytic life for m=2: da/dN = C*(Y*dSigma)^2*pi*a -> exponential growth."""
    return float(np.log(a_end_m / a0_m) / (C * (Y * dSigma_MPa) ** 2 * np.pi))
