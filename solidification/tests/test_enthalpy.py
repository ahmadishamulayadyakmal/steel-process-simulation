"""Enthalpy solver: H(T) integrity, conservation and Stefan front."""

import pytest

from src.enthalpy import Material, enthalpy_J_m3, liquid_fraction, simulate, temperature_K
from src.stefan import (
    front_position_m,
    stefan_lambda,
    stefan_number,
    thermal_diffusivity,
)


def make_material() -> Material:
    return Material(
        rho_kg_m3=7000.0,
        cp_J_kgK=700.0,
        k_W_mK=30.0,
        L_J_kg=270000.0,
        T_solidus_K=1811.0 - 0.1,
        T_liquidus_K=1811.0,
    )


def make_result(t_end_s=600.0, n_cells=160):
    return simulate(
        make_material(),
        T_left_K=1700.0,
        T_right_K=1811.0,
        T_initial_K=1811.0,
        domain_m=0.5,
        t_end_s=t_end_s,
        n_cells=n_cells,
        courant=0.25,
    )


@pytest.mark.parametrize("T", [1700.0, 1750.0, 1810.95, 1811.0, 1900.0])
def test_enthalpy_inversion_roundtrip(T):
    mat = make_material()
    H = enthalpy_J_m3(T, mat, 1700.0)
    assert temperature_K(H, mat, 1700.0) == pytest.approx(T, rel=1e-10)


def test_liquid_fraction_endpoints_use_kelvin_band():
    mat = make_material()
    assert liquid_fraction(mat.T_solidus_K, mat) == 0.0
    assert liquid_fraction(mat.T_liquidus_K, mat) == 1.0
    assert 0.0 < liquid_fraction(mat.T_solidus_K + 0.05, mat) < 1.0


def test_solver_conserves_energy_to_roundoff():
    result = make_result()
    assert result.conservation_error() < 1e-8
    assert result.enthalpy_loss_J_m2 > 0.0
    assert result.heat_removed_left_J_m2 > 0.0
    assert abs(result.heat_added_right_J_m2) < 1e-3


def test_solver_front_matches_analytical_stefan_solution():
    result = make_result()
    Ste = stefan_number(1811.0, 1700.0, 700.0, 270000.0)
    lam = stefan_lambda(Ste)
    alpha = thermal_diffusivity(30.0, 7000.0, 700.0)
    exact = front_position_m(600.0, lam, alpha)
    assert abs(result.front_m - exact) / exact < 0.01
    assert 0.0 < result.front_m < 0.5


def test_front_grows_monotonically_in_time():
    early = make_result(t_end_s=300.0)
    late = make_result(t_end_s=600.0)
    assert late.front_m > early.front_m
    assert late.enthalpy_loss_J_m2 > early.enthalpy_loss_J_m2
