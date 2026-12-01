"""Physics-kernel verification with explicit units."""

import numpy as np
import pytest

from h2icme.physics import (
    cycles_analytic_m2,
    cycles_to_failure,
    delta_k_from_crack,
    hydrogen_factor,
    paris_rate,
)


def test_paris_rate_power_law_scaling():
    C, m = 1.0e-12, 3.0  # m/cycle / (MPa*sqrt(m))**m
    dK = 20.0  # MPa*sqrt(m)
    rate = paris_rate(C, m, dK)  # m/cycle
    assert rate == pytest.approx(C * 20.0**3.0, rel=1e-12)
    # Doubling delta_K multiplies rate by 2**m.
    assert paris_rate(C, m, 2 * dK) == pytest.approx(rate * 2**m, rel=1e-12)
    with pytest.raises(ValueError):
        paris_rate(C, m, 0.0)


def test_hydrogen_factor_units_and_bounds():
    assert hydrogen_factor(0.0, 20.0) == 1.0
    assert np.shape(hydrogen_factor(0.0, np.array([10.0, 20.0]))) == (2,)
    hi = hydrogen_factor(21.0, 20.0)
    lo = hydrogen_factor(7.0, 20.0)
    assert 1.0 < lo < hi  # dimensionless multiplier increases with pressure
    # Non-separable interaction: acceleration grows with delta_K at fixed p.
    assert hydrogen_factor(7.0, 40.0) > hydrogen_factor(7.0, 10.0)


def test_life_integration_matches_analytic_m2():
    # da/dN = C*(Y*dSigma)^2*pi*a => N = ln(a1/a0)/(C*(Y*dSigma)^2*pi).
    C, Y, dSigma = 2.0e-11, 1.12, 200.0  # MPa
    a0, a1 = 0.002, 0.010  # m
    analytic = cycles_analytic_m2(C, a0, a1, dSigma, Y)
    numeric = cycles_to_failure(
        lambda dK: paris_rate(C, 2.0, dK), a0, a1, dSigma, Y, n_steps=8000
    )
    assert numeric == pytest.approx(analytic, rel=2e-4)
    assert analytic > 0  # cycles
    assert delta_k_from_crack(a0, dSigma, Y) > 0  # MPa*sqrt(m)


def test_life_integration_invalid_grid_rejected():
    with pytest.raises(ValueError):
        cycles_to_failure(lambda dK: paris_rate(1e-12, 3.0, dK), 0.01, 0.002, 200.0)


def test_life_integration_does_not_require_numpy_2_trapezoid(monkeypatch):
    # numpy 1.26 has no np.trapezoid; the declared requirement allows 1.26.
    def missing(*args, **kwargs):
        raise AssertionError("np.trapezoid is not available in numpy 1.26")

    monkeypatch.setattr(np, "trapezoid", missing, raising=False)
    value = cycles_to_failure(lambda dK: paris_rate(2e-11, 2.0, dK), 0.002, 0.010, 200.0)
    assert value > 0
