"""Fixed-grid enthalpy (mushy-zone) solver for 1D conduction solidification.

The latent heat is carried by the enthalpy field rather than by an
explicitly tracked interface (Voller & Prakash, 1987; Voller, Cross &
Markatos, 1987). The governing equation is

    dH/dt = k * d2T/dx2,        H = H(T)

with H(T) piecewise linear across a finite mushy band
[T_solidus, T_liquidus]. The diffusion operator is the same centred
finite-volume stencil whose formal order is checked by the MMS test in
``src/verification.py``. Boundary conditions are Dirichlet at both faces;
ghost cells enforce the face value at the half-cell distance dx/2.

Units: enthalpy [J/m^3], temperature [K], length [m], time [s].
No third-party packages are required.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Material:
    """Constant-property material with a linear mushy band.

    T_liquidus may be set to T_m and T_solidus to T_m - mushy_width for the
    pure-substance Stefan benchmark: the liquid then starts isothermal at
    T_m (fully liquid) and the band is a small numerical regularisation of
    the sharp interface.
    """

    rho_kg_m3: float
    cp_J_kgK: float
    k_W_mK: float
    L_J_kg: float
    T_solidus_K: float
    T_liquidus_K: float
    name: str = "material"

    def __post_init__(self) -> None:
        for value, label in (
            (self.rho_kg_m3, "rho_kg_m3"),
            (self.cp_J_kgK, "cp_J_kgK"),
            (self.k_W_mK, "k_W_mK"),
            (self.L_J_kg, "L_J_kg"),
        ):
            if value <= 0.0:
                raise ValueError(f"{label} must be positive")
        if self.T_liquidus_K <= self.T_solidus_K:
            raise ValueError("T_liquidus_K must exceed T_solidus_K")

    @property
    def mushy_width_K(self) -> float:
        return self.T_liquidus_K - self.T_solidus_K


def enthalpy_J_m3(T_K: float, mat: Material, T_ref_K: float) -> float:
    """Enthalpy per unit volume [J/m^3] relative to T_ref_K."""
    rho_cp = mat.rho_kg_m3 * mat.cp_J_kgK
    rho_L = mat.rho_kg_m3 * mat.L_J_kg
    if T_K <= mat.T_solidus_K:
        return rho_cp * (T_K - T_ref_K)
    if T_K >= mat.T_liquidus_K:
        return (
            rho_cp * (mat.T_liquidus_K - T_ref_K)
            + rho_L
            + rho_cp * (T_K - mat.T_liquidus_K)
        )
    return (
        rho_cp * (mat.T_solidus_K - T_ref_K)
        + rho_L * (T_K - mat.T_solidus_K) / mat.mushy_width_K
    )


def temperature_K(H_J_m3: float, mat: Material, T_ref_K: float) -> float:
    """Invert enthalpy_J_m3 to temperature [K]."""
    rho_cp = mat.rho_kg_m3 * mat.cp_J_kgK
    rho_L = mat.rho_kg_m3 * mat.L_J_kg
    H_sol = rho_cp * (mat.T_solidus_K - T_ref_K)
    H_liq = rho_cp * (mat.T_liquidus_K - T_ref_K) + rho_L
    if H_J_m3 <= H_sol:
        return T_ref_K + H_J_m3 / rho_cp
    if H_J_m3 >= H_liq:
        return mat.T_liquidus_K + (H_J_m3 - H_liq) / rho_cp
    return mat.T_solidus_K + (H_J_m3 - H_sol) * mat.mushy_width_K / rho_L


def liquid_fraction(T_K: float, mat: Material) -> float:
    """Linear mushy liquid fraction [-] used by the enthalpy model."""
    if T_K <= mat.T_solidus_K:
        return 0.0
    if T_K >= mat.T_liquidus_K:
        return 1.0
    return (T_K - mat.T_solidus_K) / mat.mushy_width_K


@dataclass
class SimulationResult:
    """State and conservation audit of one 1D simulation."""

    x_m: list[float]
    temperature_K: list[float]
    enthalpy_J_m3: list[float]
    time_s: float
    dt_s: float
    n_steps: int
    n_cells: int
    front_m: float
    enthalpy_initial_J_m2: float
    enthalpy_final_J_m2: float
    heat_removed_left_J_m2: float
    heat_added_right_J_m2: float
    metadata: dict[str, float | str] = field(default_factory=dict)

    @property
    def enthalpy_loss_J_m2(self) -> float:
        """Enthalpy lost by the domain [J/m^2]."""
        return self.enthalpy_initial_J_m2 - self.enthalpy_final_J_m2

    @property
    def net_heat_removed_J_m2(self) -> float:
        """Boundary heat out minus boundary heat in [J/m^2]."""
        return self.heat_removed_left_J_m2 - self.heat_added_right_J_m2

    @property
    def conservation_residual_J_m2(self) -> float:
        """Enthalpy loss minus net boundary heat [J/m^2]."""
        return self.enthalpy_loss_J_m2 - self.net_heat_removed_J_m2

    def conservation_error(self) -> float:
        """Relative energy-conservation error [-], zero when perfectly balanced."""
        scale = max(abs(self.net_heat_removed_J_m2), 1e-30)
        return abs(self.conservation_residual_J_m2) / scale


def _front_position_m(temperature: list[float], mat: Material, dx: float) -> float:
    """Solid thickness from the cell-averaged liquid fraction [m].

    The fixed-grid interface is reconstructed globally as

        s = L - integral(f_l dx)

    where L = n_cells*dx. Because f_l is derived from the cell-averaged
    enthalpy, this estimator is conservative and avoids the O(dx) bias of
    locating T = T_liquidus between cell centres (liquid cells are exactly
    isothermal in the one-phase Stefan setup).
    """
    liquid = sum(liquid_fraction(t, mat) for t in temperature)
    return dx * (len(temperature) - liquid)


def simulate(
    mat: Material,
    *,
    T_left_K: float,
    T_right_K: float,
    T_initial_K: float,
    domain_m: float,
    t_end_s: float,
    n_cells: int,
    courant: float = 0.25,
) -> SimulationResult:
    """Run the explicit fixed-grid enthalpy solver.

    Parameters
    ----------
    mat : Material
        Constant properties and mushy band [K].
    T_left_K, T_right_K : float
        Dirichlet face temperatures [K].
    T_initial_K : float
        Uniform initial temperature [K]; use T_liquidus for the Stefan case.
    domain_m, t_end_s : float
        Domain length [m] and final time [s].
    n_cells : int
        Number of uniform finite volumes.
    courant : float
        Fraction of the explicit diffusion stability limit dx^2/alpha [-].
    """
    if n_cells < 3:
        raise ValueError("n_cells must be at least 3")
    if domain_m <= 0.0 or t_end_s <= 0.0:
        raise ValueError("domain_m and t_end_s must be positive")
    if not 0.0 < courant <= 0.5:
        raise ValueError("courant must lie in (0, 0.5]")

    dx = domain_m / n_cells
    alpha = mat.k_W_mK / (mat.rho_kg_m3 * mat.cp_J_kgK)
    dt_max = courant * dx * dx / alpha
    n_steps = max(1, math.ceil(t_end_s / dt_max))
    dt = t_end_s / n_steps

    x = [(i + 0.5) * dx for i in range(n_cells)]
    T = [T_initial_K] * n_cells
    H = [enthalpy_J_m3(T_initial_K, mat, T_left_K) for _ in range(n_cells)]
    H_initial_total = sum(H) * dx

    fac = mat.k_W_mK * dt / (dx * dx)
    q_left_total = 0.0
    q_right_total = 0.0

    for _ in range(n_steps):
        # Face heat fluxes [W/m^2]: positive left = out of domain,
        # positive right = into domain. Ghost values sit dx/2 from the face.
        q_left = 2.0 * mat.k_W_mK * (T[0] - T_left_K) / dx
        q_right = 2.0 * mat.k_W_mK * (T_right_K - T[-1]) / dx
        q_left_total += q_left * dt
        q_right_total += q_right * dt

        H_new = [0.0] * n_cells
        H_new[0] = H[0] + fac * (T[1] - 3.0 * T[0] + 2.0 * T_left_K)
        for i in range(1, n_cells - 1):
            H_new[i] = H[i] + fac * (T[i + 1] - 2.0 * T[i] + T[i - 1])
        H_new[-1] = H[-1] + fac * (T[-2] - 3.0 * T[-1] + 2.0 * T_right_K)

        for i in range(n_cells):
            H[i] = H_new[i]
            T[i] = temperature_K(H_new[i], mat, T_left_K)

    return SimulationResult(
        x_m=x,
        temperature_K=T,
        enthalpy_J_m3=H,
        time_s=t_end_s,
        dt_s=dt,
        n_steps=n_steps,
        n_cells=n_cells,
        front_m=_front_position_m(T, mat, dx),
        enthalpy_initial_J_m2=H_initial_total,
        enthalpy_final_J_m2=sum(H) * dx,
        heat_removed_left_J_m2=q_left_total,
        heat_added_right_J_m2=q_right_total,
        metadata={
            "dx_m": dx,
            "alpha_m2_s": alpha,
            "courant": courant,
            "mushy_width_K": mat.mushy_width_K,
        },
    )
