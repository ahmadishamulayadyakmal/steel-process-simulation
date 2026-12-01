"""Analytical Stefan benchmark: equation, scaling and boundary conditions."""

import math

import pytest

from src.stefan import (
    front_position_m,
    stefan_lambda,
    stefan_number,
    temperature_K,
    thermal_diffusivity,
)


@pytest.mark.parametrize("Ste", [0.01, 0.1, 0.2877777778, 1.0, 5.0])
def test_lambda_solves_transcendental_equation(Ste):
    lam = stefan_lambda(Ste)
    residual = math.sqrt(math.pi) * lam * math.exp(lam * lam) * math.erf(lam)
    assert residual == pytest.approx(Ste, rel=1e-9)


def test_front_follows_square_root_of_time():
    Ste = stefan_number(1811.0, 1700.0, 700.0, 270000.0)
    lam = stefan_lambda(Ste)
    alpha = thermal_diffusivity(30.0, 7000.0, 700.0)
    s1 = front_position_m(300.0, lam, alpha)
    s4 = front_position_m(1200.0, lam, alpha)
    assert s4 == pytest.approx(2.0 * s1, rel=1e-12)
    assert s1 > 0.0


def test_temperature_field_respects_benchmark_boundaries():
    T_m, T_s = 1811.0, 1700.0
    Ste = stefan_number(T_m, T_s, 700.0, 270000.0)
    lam = stefan_lambda(Ste)
    alpha = thermal_diffusivity(30.0, 7000.0, 700.0)
    t = 600.0
    s = front_position_m(t, lam, alpha)

    assert temperature_K(0.0, t, lam, alpha, T_s, T_m) == pytest.approx(T_s)
    assert temperature_K(s, t, lam, alpha, T_s, T_m) == pytest.approx(T_m, rel=1e-10)
    assert temperature_K(s + 0.01, t, lam, alpha, T_s, T_m) == T_m
    assert T_s < temperature_K(0.5 * s, t, lam, alpha, T_s, T_m) < T_m


def test_stefan_number_uses_kelvin_difference_and_joules():
    # cp[K^-1] * deltaT[K] / L[J/kg] must be dimensionless.
    Ste = stefan_number(1811.0, 1700.0, 700.0, 270000.0)
    assert Ste == pytest.approx(700.0 * 111.0 / 270000.0)
    with pytest.raises(ValueError):
        stefan_number(1700.0, 1811.0, 700.0, 270000.0)
