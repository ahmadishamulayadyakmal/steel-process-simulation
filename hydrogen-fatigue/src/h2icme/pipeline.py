"""End-to-end deterministic pipeline: synthetic data -> surrogate -> evidence."""

from __future__ import annotations

import json
import platform
from pathlib import Path

import numpy as np

from . import __version__, data, physics
from .surrogate import (
    NOMINAL_COVERAGE,
    AirParisBaseline,
    conformal_coverage,
    fit_grade,
    mae_log10,
)

CORE_KEYS = (
    "dataset_sha256",
    "split",
    "rows_total",
    "rows_train",
    "rows_holdout",
    "per_grade",
    "pooled",
    "life_scenario",
)


def core_results(results: dict) -> dict:
    """Environment-independent subset, safe to compare across Python/numpy versions."""
    return {key: results[key] for key in CORE_KEYS}


SCENARIO = {
    "grade": "X100",
    "pressure_MPa": 7.0,
    "dSigma_MPa": 200.0,
    "Y": 1.12,
    "a0_mm": 2.0,
    "dK_end_MPa_sqrtm": 40.0,
}


def _split(rows: list[dict]) -> tuple[list[dict], dict[str, list[dict]], dict[str, float]]:
    holdouts = {grade: spec["holdout_MPa"] for grade, spec in data.GRADES.items()}
    train, test = [], {}
    for grade in data.GRADES:
        test[grade] = []
    for row in rows:
        if row["pressure_MPa"] == holdouts[row["grade"]]:
            test[row["grade"]].append(row)
        else:
            train.append(row)
    return train, test, holdouts


def compute_results(
    data_path: str | Path = "data/synthetic_hafc.csv",
    manifest_path: str | Path = "data/MANIFEST.json",
) -> dict:
    """Run the chain and return a JSON-serialisable results dictionary."""
    data_path, manifest_path = Path(data_path), Path(manifest_path)
    rows = data.load_dataset(data_path)
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if data.sha256_file(data_path) != manifest["sha256"]:
        raise ValueError("dataset checksum does not match provenance manifest")

    train, test, holdouts = _split(rows)
    grades = {}
    for grade in data.GRADES:
        surrogate, air = fit_grade(train, grade)
        holdout_rows = test[grade]
        holdout_p = holdouts[grade]
        pred = surrogate.predict_log10(
            np.asarray([r["pressure_MPa"] for r in holdout_rows]),
            np.asarray([r["dK_MPa_sqrtm"] for r in holdout_rows]),
        )
        obs = np.log10(np.asarray([r["dadN_m_per_cycle"] for r in holdout_rows]))
        baseline_pred = air.predict_log10(
            np.asarray([r["dK_MPa_sqrtm"] for r in holdout_rows])
        )
        coverage, surrogate_mae = conformal_coverage(surrogate, holdout_rows)
        baseline_mae = mae_log10(baseline_pred, obs)
        grades[grade] = {
            "holdout_pressure_MPa": holdout_p,
            "train_pressures_MPa": sorted(
                {r["pressure_MPa"] for r in train if r["grade"] == grade}
            ),
            "holdout_rows": len(holdout_rows),
            "surrogate_mae_log10_m_per_cycle": surrogate_mae,
            "air_paris_baseline_mae_log10_m_per_cycle": baseline_mae,
            "improvement_factor_vs_baseline": baseline_mae / surrogate_mae,
            "surrogate_mae_multiplicative_on_dadN": 10.0**surrogate_mae,
            "conformal_half_width_dex": surrogate.conformal_half_width_dex,
            "conformal_interval_factor_on_dadN": 10.0 ** surrogate.conformal_half_width_dex,
            "nominal_coverage": NOMINAL_COVERAGE,
            "held_out_pressure_coverage": coverage,
        }

    # Life scenario: X100 at the held-out pressure; same stress range for both.
    scenario = dict(SCENARIO)
    surrogate, air = fit_grade(train, scenario["grade"])
    a0 = scenario["a0_mm"] / 1000.0
    a_end = (scenario["dK_end_MPa_sqrtm"] / (scenario["Y"] * scenario["dSigma_MPa"])) ** 2 / np.pi
    if a_end <= a0:
        raise ValueError("scenario endpoint crack length must exceed a0")

    def air_rate(dK):
        return air.predict_rate(dK)

    def h2_rate(dK):
        return surrogate.predict_rate(scenario["pressure_MPa"], dK)

    def h2_rate_lo(dK):
        return h2_rate(dK) * 10.0 ** surrogate.conformal_half_width_dex

    def h2_rate_hi(dK):
        return h2_rate(dK) * 10.0 ** (-surrogate.conformal_half_width_dex)

    n_air = physics.cycles_to_failure(air_rate, a0, a_end, scenario["dSigma_MPa"], scenario["Y"])
    n_h2 = physics.cycles_to_failure(h2_rate, a0, a_end, scenario["dSigma_MPa"], scenario["Y"])
    n_h2_lo = physics.cycles_to_failure(h2_rate_lo, a0, a_end, scenario["dSigma_MPa"], scenario["Y"])
    n_h2_hi = physics.cycles_to_failure(h2_rate_hi, a0, a_end, scenario["dSigma_MPa"], scenario["Y"])
    scenario.update(
        {
            "a0_m": a0,
            "a_end_mm": a_end * 1000.0,
            "cycles_air_baseline": n_air,
            "cycles_h2_surrogate": n_h2,
            "cycles_h2_conformal_low": n_h2_lo,
            "cycles_h2_conformal_high": n_h2_hi,
            "life_reduction_percent": 100.0 * (1.0 - n_h2 / n_air),
        }
    )

    pooled_surr = float(np.mean([g["surrogate_mae_log10_m_per_cycle"] for g in grades.values()]))
    pooled_base = float(
        np.mean([g["air_paris_baseline_mae_log10_m_per_cycle"] for g in grades.values()])
    )
    return {
        "schema_version": 1,
        "tool_version": __version__,
        "evidence_level": "synthetic demonstration; code verification only, NOT experimental validation",
        "python": platform.python_version(),
        "numpy_version": np.__version__,
        "random_seed": manifest["seed"],
        "dataset": manifest["dataset"],
        "dataset_sha256": manifest["sha256"],
        "rows_total": len(rows),
        "rows_train": len(train),
        "rows_holdout": sum(len(v) for v in test.values()),
        "split": "group split by hydrogen pressure; intermediate pressure held out per grade",
        "dK_range_MPa_sqrtm": [data.DK_MIN_MPa_sqrtm, data.DK_MAX_MPa_sqrtm],
        "scatter_sigma_log10_dex": data.SIGMA_LOG10_DEX,
        "per_grade": grades,
        "pooled": {
            "surrogate_mae_log10_m_per_cycle": pooled_surr,
            "air_paris_baseline_mae_log10_m_per_cycle": pooled_base,
            "improvement_factor_vs_baseline": pooled_base / pooled_surr,
        },
        "life_scenario": scenario,
    }


def render_markdown(r: dict) -> str:
    """Render results/results.md from the computed dictionary."""
    lines = [
        "# Results — H2-ICME surrogate chain",
        "",
        f"**Evidence level:** {r['evidence_level']}  ",
        f"**Dataset:** `{r['dataset']}` (sha256 `{r['dataset_sha256'][:16]}...`), "
        f"{r['rows_total']} synthetic rows, seed {r['random_seed']}  ",
        f"**Split:** {r['split']} — {r['rows_train']} train / {r['rows_holdout']} hold-out rows.  ",
        f"**Domain:** delta_K {r['dK_range_MPa_sqrtm'][0]:.0f}–{r['dK_range_MPa_sqrtm'][1]:.0f} MPa*sqrt(m), "
        f"R = {data.R_RATIO}, T = {data.TEMPERATURE_C:.0f} C, log10 scatter sigma = "
        f"{r['scatter_sigma_log10_dex']:.3f} dex.",
        "",
        "## Pressure interpolation stress test",
        "",
        "Baseline = Paris law fitted on air data only and applied to hydrogen data "
        "with no degradation term. Errors are on log10(da/dN) in dex "
        "(1 dex = factor 10 in da/dN, m/cycle).",
        "",
        "| Grade | Hold-out p (MPa) | Surrogate MAE (dex) | Air-only baseline MAE (dex) | Improvement (x) | "
        "90% band half-width (dex) | Coverage at hold-out p |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for grade, g in r["per_grade"].items():
        lines.append(
            f"| {grade} | {g['holdout_pressure_MPa']:g} | "
            f"{g['surrogate_mae_log10_m_per_cycle']:.3f} | "
            f"{g['air_paris_baseline_mae_log10_m_per_cycle']:.3f} | "
            f"{g['improvement_factor_vs_baseline']:.1f} | "
            f"{g['conformal_half_width_dex']:.3f} | "
            f"{g['held_out_pressure_coverage'] * 100:.0f}% |"
        )
    p = r["pooled"]
    lines += [
        "",
        f"Pooled: surrogate {p['surrogate_mae_log10_m_per_cycle']:.3f} dex vs baseline "
        f"{p['air_paris_baseline_mae_log10_m_per_cycle']:.3f} dex "
        f"({p['improvement_factor_vs_baseline']:.1f}x lower error).",
        "",
        "## Life scenario (screening calculation, not fitness-for-service)",
        "",
    ]
    s = r["life_scenario"]
    lines += [
        f"- Grade {s['grade']}, hydrogen pressure {s['pressure_MPa']:g} MPa, "
        f"stress range {s['dSigma_MPa']:g} MPa, Y = {s['Y']}, "
        f"a0 = {s['a0_mm']:g} mm, endpoint a = {s['a_end_mm']:.2f} mm "
        f"(delta_K = {s['dK_end_MPa_sqrtm']:g} MPa*sqrt(m)).",
        f"- Air Paris baseline: **{s['cycles_air_baseline']:,.0f} cycles**.",
        f"- H2 surrogate: **{s['cycles_h2_surrogate']:,.0f} cycles** "
        f"(rate-scaling band {s['cycles_h2_conformal_low']:,.0f}–"
        f"{s['cycles_h2_conformal_high']:,.0f} cycles obtained by scaling da/dN by "
        f"10^(+/- conformal half-width); not a calibrated interval for life).",
        f"- Predicted life reduction in hydrogen: **{s['life_reduction_percent']:.1f}%**.",
        "",
        "## Limits",
        "",
        "- Synthetic data generated from the same closed-form law used to build the "
        "surrogate: these numbers verify the code chain, not physical validity.",
        "- Coverage bands are calibrated at training pressures; coverage at an "
        "untrained pressure is reported but not guaranteed.",
        "- No crack-closure, load-ratio, temperature, microstructure-evolution or "
        "threshold-stress effect is modelled; no safety claim is made.",
    ]
    return "\n".join(lines) + "\n"
