"""Binary-alloy thermodynamics: wt% / K bookkeeping and lever rule."""

import pytest

from src.alloy import BinaryAlloy


def make_alloy() -> BinaryAlloy:
    return BinaryAlloy(
        label="synthetic Fe-C-like binary alloy (illustrative, not plant data)",
        T_m_K=1811.0,
        m_L_K_per_wtPct=-80.0,
        k_partition=0.17,
        C0_wtPct=0.5,
    )


def test_freezing_range_endpoints_from_lever_rule():
    alloy = make_alloy()
    assert alloy.T_liquidus_K == pytest.approx(1811.0 - 80.0 * 0.5)
    assert alloy.T_solidus_K == pytest.approx(1811.0 - (80.0 / 0.17) * 0.5)
    assert alloy.freezing_range_K == pytest.approx(
        alloy.T_liquidus_K - alloy.T_solidus_K
    )
    assert alloy.T_liquidus_K > alloy.T_solidus_K


def test_liquid_fraction_bounds_at_endpoints_and_monotonicity():
    alloy = make_alloy()
    assert alloy.liquid_fraction(alloy.T_liquidus_K) == pytest.approx(1.0)
    assert alloy.liquid_fraction(alloy.T_solidus_K) == pytest.approx(0.0)
    assert alloy.liquid_fraction(alloy.T_solidus_K - 10.0) == 0.0
    assert alloy.liquid_fraction(alloy.T_liquidus_K + 10.0) == 1.0

    temps = [
        alloy.T_solidus_K + i * alloy.freezing_range_K / 10 for i in range(11)
    ]
    fractions = [alloy.liquid_fraction(T) for T in temps]
    assert all(a <= b for a, b in zip(fractions, fractions[1:]))


def test_serialised_summary_keeps_units_and_wt_percent():
    summary = make_alloy().as_dict()
    assert summary["C0_wtPct"] == 0.5
    for key in ("T_m_K", "T_liquidus_K", "T_solidus_K", "freezing_range_K"):
        assert key in summary
    assert "synthetic" in summary["label"].lower()


def test_unphysical_partition_coefficient_is_rejected():
    with pytest.raises(ValueError):
        BinaryAlloy("bad", 1811.0, -80.0, 1.5, 0.5)
