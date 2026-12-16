"""Analytical one-phase Stefan solution used as the verification baseline.

Problem (Crank, 1984, ch. 1): a semi-infinite region x >= 0 is initially
liquid at its melting temperature T_m [K]. At t = 0 the face x = 0 is
lowered to T_s < T_m and held there. Solid grows into the liquid; the
interface position is s(t) = 2*lambda*sqrt(alpha*t).

lambda is the positive root of

    sqrt(pi) * lambda * exp(lambda**2) * erf(lambda) = Ste,

with the Stefan number Ste = cp*(T_m - T_s)/L (dimensionless).

All temperatures are in kelvin (K); lengths in metres (m); time in
seconds (s).
"""

from __future__ import annotations

import math

SQRT_PI = math.sqrt(math.pi)


def stefan_number(T_m_K: float, T_s_K: float, cp_J_kgK: float, L_J_kg: float) -> float:
    """Dimensionless Stefan number Ste = cp*(T_m - T_s)/L."""
    if cp_J_kgK <= 0.0 or L_J_kg <= 0.0:
        raise ValueError("cp and L must be positive")
    if T_s_K >= T_m_K:
        raise ValueError("T_s_K must be below T_m_K for solidification")
    return cp_J_kgK * (T_m_K - T_s_K) / L_J_kg


def thermal_diffusivity(k_W_mK: float, rho_kg_m3: float, cp_J_kgK: float) -> float:
    """Thermal diffusivity alpha = k/(rho*cp) in m^2/s."""
    if k_W_mK <= 0.0 or rho_kg_m3 <= 0.0 or cp_J_kgK <= 0.0:
        raise ValueError("k, rho and cp must be positive")
    return k_W_mK / (rho_kg_m3 * cp_J_kgK)


def stefan_lambda(Ste: float, tol: float = 1e-14) -> float:
    """Solve sqrt(pi)*lambda*exp(lambda^2)*erf(lambda) = Ste by bisection.

    The left-hand side is monotonically increasing for lambda > 0, so
    bracketing plus bisection is robust for any Ste > 0.
    """
    if Ste < 0.0:
        raise ValueError("Ste must be non-negative")
    if Ste == 0.0:
        return 0.0

    def residual(lam: float) -> float:
        return SQRT_PI * lam * math.exp(lam * lam) * math.erf(lam) - Ste

    lo, hi = 0.0, 1.0
    while residual(hi) < 0.0:
        hi *= 2.0
    while hi - lo > tol:
        mid = 0.5 * (lo + hi)
        if residual(mid) < 0.0:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def front_position_m(t_s: float, lam: float, alpha_m2_s: float) -> float:
    """Analytical interface position s(t) = 2*lambda*sqrt(alpha*t), in m."""
    if t_s < 0.0:
        raise ValueError("time must be non-negative")
    return 2.0 * lam * math.sqrt(alpha_m2_s * t_s)


def temperature_K(
    x_m: float,
    t_s: float,
    lam: float,
    alpha_m2_s: float,
    T_s_K: float,
    T_m_K: float,
) -> float:
    """Analytical temperature in the solid, T = T_s + (T_m-T_s)*erf(x/2sqrt(at))/erf(lam).

    For x beyond the interface the one-phase solution is replaced by the
    isothermal liquid value T_m (the model assumption of the benchmark).
    """
    if t_s <= 0.0:
        return T_m_K
    s = front_position_m(t_s, lam, alpha_m2_s)
    if x_m >= s:
        return T_m_K
    arg = x_m / (2.0 * math.sqrt(alpha_m2_s * t_s))
    return T_s_K + (T_m_K - T_s_K) * math.erf(arg) / math.erf(lam)
