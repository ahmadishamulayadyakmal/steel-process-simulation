"""Equilibrium binary-alloy freezing range (illustrative, synthetic inputs).

This is a *thermodynamic* helper, not a fitted model. It converts a nominal
composition C0 [wt%] into liquidus/solidus temperatures [K] for a binary
alloy with constant partition coefficient k = C_s/C_l and liquidus slope
m [K per wt%]:

    T_liq(C_l) = T_m + m * C_l
    T_sol(C_s) = T_m + (m / k) * C_s

For an alloy of nominal composition C0 the equilibrium freezing interval is
    T_solidus = T_m + (m/k)*C0   (last solid, C_s = C0)
    T_liquidus = T_m + m*C0      (first solid, C_l = C0)
and the lever-rule liquid fraction at temperature T is
    f_l(T) = (C0/C_l(T) - k)/(1-k),  C_l(T) = (T - T_m)/m.

The parameter set shipped in case.yml is explicitly labelled synthetic /
illustrative (a steel-like Fe-C analogue). It is NOT plant data and is not
claimed to reproduce any measured alloy. Features: composition in wt%,
temperatures in K; no at% or degrees Celsius are used anywhere.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class BinaryAlloy:
    """Equilibrium binary alloy with constant partition coefficient.

    Attributes
    ----------
    label : str
        Provenance label (must state that inputs are illustrative).
    T_m_K : float
        Melting temperature of the pure solvent [K].
    m_L_K_per_wtPct : float
        Liquidus slope, negative for the usual case [K per wt%].
    k_partition : float
        Equilibrium partition coefficient C_s/C_l, 0 < k < 1 [-].
    C0_wtPct : float
        Nominal alloy composition [wt%].
    """

    label: str
    T_m_K: float
    m_L_K_per_wtPct: float
    k_partition: float
    C0_wtPct: float

    def __post_init__(self) -> None:
        if not 0.0 < self.k_partition < 1.0:
            raise ValueError("k_partition must be strictly between 0 and 1")
        if self.C0_wtPct <= 0.0:
            raise ValueError("C0_wtPct must be positive for a binary alloy")
        if self.m_L_K_per_wtPct >= 0.0:
            raise ValueError("m_L_K_per_wtPct must be negative for this model")

    @property
    def T_liquidus_K(self) -> float:
        """Temperature where the first solid appears [K]."""
        return self.T_m_K + self.m_L_K_per_wtPct * self.C0_wtPct

    @property
    def T_solidus_K(self) -> float:
        """Temperature where the last liquid disappears [K]."""
        return self.T_m_K + (self.m_L_K_per_wtPct / self.k_partition) * self.C0_wtPct

    @property
    def freezing_range_K(self) -> float:
        """Equilibrium freezing interval T_liquidus - T_solidus [K]."""
        return self.T_liquidus_K - self.T_solidus_K

    def liquid_composition_wtPct(self, T_K: float) -> float:
        """Liquid composition on the liquidus at temperature T [wt%]."""
        return (T_K - self.T_m_K) / self.m_L_K_per_wtPct

    def liquid_fraction(self, T_K: float) -> float:
        """Equilibrium lever-rule liquid fraction [-], clamped to [0, 1]."""
        C_l = self.liquid_composition_wtPct(T_K)
        f_l = (self.C0_wtPct / C_l - self.k_partition) / (1.0 - self.k_partition)
        return min(1.0, max(0.0, f_l))

    def as_dict(self) -> dict[str, float | str]:
        """Serialisable summary with explicit units in the keys."""
        return {
            "label": self.label,
            "T_m_K": self.T_m_K,
            "m_L_K_per_wtPct": self.m_L_K_per_wtPct,
            "k_partition": self.k_partition,
            "C0_wtPct": self.C0_wtPct,
            "T_liquidus_K": self.T_liquidus_K,
            "T_solidus_K": self.T_solidus_K,
            "freezing_range_K": self.freezing_range_K,
        }
