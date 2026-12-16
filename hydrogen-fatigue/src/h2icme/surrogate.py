"""Physics-informed surrogate and split-conformal bands (numpy only).

Structure leg uses a deterministic grade-to-descriptor lookup (see data.py).
Performance leg fits log10(da/dN) on [1, log10(dK), sqrt(p/10), sqrt(p/10)*log10(dK)].
The sqrt(p) basis cannot exactly represent the synthetic p^0.7 interaction,
which is the point of the pressure-interpolation stress test.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

P_REF_MPa = 10.0
NOMINAL_COVERAGE = 0.90


@dataclass
class GradeSurrogate:
    grade: str
    coef: np.ndarray  # length 4, predicts log10(m/cycle)
    conformal_half_width_dex: float
    n_fit: int
    n_calibration: int
    nominal_coverage: float = NOMINAL_COVERAGE

    def features(self, pressure_MPa: float | np.ndarray, dK_MPa_sqrtm: float | np.ndarray) -> np.ndarray:
        dK = np.asarray(dK_MPa_sqrtm, dtype=float)
        p = np.broadcast_to(np.asarray(pressure_MPa, dtype=float), dK.shape)
        L = np.log10(dK)
        s = np.sqrt(p / P_REF_MPa)
        X = np.column_stack([np.ones_like(L), L, s, s * L])
        return X.reshape(1, 4) if X.ndim == 1 else X

    def predict_log10(self, pressure_MPa: float | np.ndarray, dK_MPa_sqrtm: float | np.ndarray) -> np.ndarray:
        return self.features(pressure_MPa, dK_MPa_sqrtm) @ self.coef

    def predict_rate(self, pressure_MPa: float, dK_MPa_sqrtm: float | np.ndarray) -> np.ndarray:
        """Predict da/dN in m/cycle for one pressure and an array of dK."""
        return 10.0 ** self.predict_log10(pressure_MPa, dK_MPa_sqrtm)


@dataclass
class AirParisBaseline:
    coef: np.ndarray  # [log10(C), m]

    def predict_log10(self, dK_MPa_sqrtm: float | np.ndarray) -> np.ndarray:
        L = np.log10(np.asarray(dK_MPa_sqrtm, dtype=float))
        return self.coef[0] + self.coef[1] * L

    def predict_rate(self, dK_MPa_sqrtm: float | np.ndarray) -> np.ndarray:
        return 10.0 ** self.predict_log10(dK_MPa_sqrtm)


def _columns(rows: list[dict], keys: tuple[str, ...]) -> dict[str, np.ndarray]:
    return {key: np.asarray([r[key] for r in rows], dtype=float) for key in keys}


def fit_grade(
    rows: list[dict], grade: str, nominal_coverage: float = NOMINAL_COVERAGE
) -> tuple[GradeSurrogate, AirParisBaseline]:
    """Fit surrogate + conformal band on training pressures; fit air-only baseline."""
    train = [r for r in rows if r["grade"] == grade]
    if not train:
        raise ValueError(f"no training rows for grade {grade}")
    col = _columns(train, ("pressure_MPa", "dK_MPa_sqrtm", "dadN_m_per_cycle"))
    X = np.column_stack([
        np.ones(len(train)),
        np.log10(col["dK_MPa_sqrtm"]),
        np.sqrt(col["pressure_MPa"] / P_REF_MPa),
        np.sqrt(col["pressure_MPa"] / P_REF_MPa) * np.log10(col["dK_MPa_sqrtm"]),
    ])
    y = np.log10(col["dadN_m_per_cycle"])

    # Deterministic split: every 4th row is conformal calibration.
    idx = np.arange(len(train))
    is_cal = idx % 4 == 0
    coef, *_ = np.linalg.lstsq(X[~is_cal], y[~is_cal], rcond=None)
    cal_resid = np.abs(y[is_cal] - X[is_cal] @ coef)
    k = int(np.ceil((len(cal_resid) + 1) * nominal_coverage))
    k = min(max(k, 1), len(cal_resid))
    q = float(np.sort(cal_resid)[k - 1])

    surrogate = GradeSurrogate(
        grade=grade,
        coef=coef,
        conformal_half_width_dex=q,
        n_fit=int((~is_cal).sum()),
        n_calibration=int(is_cal.sum()),
        nominal_coverage=nominal_coverage,
    )

    air = [r for r in train if r["pressure_MPa"] == 0.0]
    air_col = _columns(air, ("dK_MPa_sqrtm", "dadN_m_per_cycle"))
    X_air = np.column_stack([np.ones(len(air)), np.log10(air_col["dK_MPa_sqrtm"])])
    air_coef, *_ = np.linalg.lstsq(X_air, np.log10(air_col["dadN_m_per_cycle"]), rcond=None)
    return surrogate, AirParisBaseline(coef=air_coef)


def mae_log10(predicted: np.ndarray, observed: np.ndarray) -> float:
    """Mean absolute error in log10(m/cycle); 1 dex = factor 10 in da/dN."""
    return float(np.mean(np.abs(np.asarray(predicted) - np.asarray(observed))))


def conformal_coverage(
    surrogate: GradeSurrogate, rows: list[dict]
) -> tuple[float, float]:
    """Empirical coverage and MAE on a held-out pressure group."""
    col = _columns(rows, ("pressure_MPa", "dK_MPa_sqrtm", "dadN_m_per_cycle"))
    predicted = surrogate.predict_log10(col["pressure_MPa"], col["dK_MPa_sqrtm"])
    observed = np.log10(col["dadN_m_per_cycle"])
    covered = np.abs(observed - predicted) <= surrogate.conformal_half_width_dex
    return float(np.mean(covered)), mae_log10(predicted, observed)
