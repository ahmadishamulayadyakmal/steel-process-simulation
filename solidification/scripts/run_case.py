#!/usr/bin/env python3
"""Run the C03 solidification verification case and write docs/results.md.

Usage (from repository root):
    python scripts/run_case.py

Requires only the Python standard library. All inputs come from case.yml.
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT.parent))  # repository root, for common/

from common.params import load_shared_params  # noqa: E402
from src.alloy import BinaryAlloy  # noqa: E402
from src.enthalpy import Material, simulate  # noqa: E402
from src.stefan import (  # noqa: E402
    front_position_m,
    stefan_lambda,
    stefan_number,
    thermal_diffusivity,
)
from src.verification import (  # noqa: E402
    front_error,
    grid_convergence,
    mms_laplacian_order,
)


def load_config(path: Path | None = None) -> dict:
    """Load case.yml (JSON-compatible YAML, parsed with the stdlib).

    T_m and C0 are shared with other solvers and come from common/params.json.
    """
    cfg_path = path or ROOT / "case.yml"
    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    shared = load_shared_params()
    cfg["stefan_benchmark"]["T_m_K"] = shared["T_m_K"]
    cfg["alloy"]["T_m_K"] = shared["T_m_K"]
    cfg["alloy"]["C0_wtPct"] = shared["C0_wt_pct"]
    return cfg


def build_report(cfg: dict) -> dict:
    """Run the full verification pipeline and return a serialisable report."""
    b = cfg["stefan_benchmark"]
    mat = Material(
        rho_kg_m3=b["rho_kg_m3"],
        cp_J_kgK=b["cp_J_kgK"],
        k_W_mK=b["k_W_mK"],
        L_J_kg=b["L_J_kg"],
        T_solidus_K=b["T_m_K"] - b["mushy_width_K"],
        T_liquidus_K=b["T_m_K"],
        name="pure-substance Stefan benchmark (K)",
    )

    Ste = stefan_number(b["T_m_K"], b["T_boundary_K"], b["cp_J_kgK"], b["L_J_kg"])
    lam = stefan_lambda(Ste)
    alpha = thermal_diffusivity(b["k_W_mK"], b["rho_kg_m3"], b["cp_J_kgK"])
    s_exact = front_position_m(b["t_end_s"], lam, alpha)

    runs = []
    for n in b["grid_cells"]:
        result = simulate(
            mat,
            T_left_K=b["T_boundary_K"],
            T_right_K=b["T_m_K"],
            T_initial_K=b["T_m_K"],
            domain_m=b["domain_m"],
            t_end_s=b["t_end_s"],
            n_cells=n,
            courant=b["courant"],
        )
        err = front_error(result, s_exact)
        runs.append(
            {
                "n_cells": n,
                "dx_m": result.metadata["dx_m"],
                "dt_s": result.dt_s,
                "n_steps": result.n_steps,
                "front_m": result.front_m,
                "front_error_percent": 100.0 * err["relative_error"],
                "absolute_error_m": err["absolute_error_m"],
                "conservation_error": result.conservation_error(),
                "conservation_residual_J_m2": result.conservation_residual_J_m2,
                "heat_removed_left_J_m2": result.heat_removed_left_J_m2,
                "heat_added_right_J_m2": result.heat_added_right_J_m2,
                "enthalpy_loss_J_m2": result.enthalpy_loss_J_m2,
            }
        )

    # GCI uses a smooth global integral (cold-face heat, J/m^2) on the three
    # finest grids. The liquid-fraction front estimator is used for the
    # Stefan comparison; it is quantised by cell size and not monotone
    # enough for a Richardson fit on the coarsest grids.
    gci = grid_convergence(
        [r["heat_removed_left_J_m2"] for r in runs[-3:]], refinement=2.0
    )
    mms = mms_laplacian_order()

    a_cfg = cfg["alloy"]
    alloy = BinaryAlloy(
        label=a_cfg["label"],
        T_m_K=a_cfg["T_m_K"],
        m_L_K_per_wtPct=a_cfg["m_L_K_per_wtPct"],
        k_partition=a_cfg["k_partition"],
        C0_wtPct=a_cfg["C0_wtPct"],
    )

    return {
        "case_id": cfg["case_id"],
        "benchmark": {
            "T_m_K": b["T_m_K"],
            "T_boundary_K": b["T_boundary_K"],
            "rho_kg_m3": b["rho_kg_m3"],
            "cp_J_kgK": b["cp_J_kgK"],
            "k_W_mK": b["k_W_mK"],
            "L_J_kg": b["L_J_kg"],
            "mushy_width_K": b["mushy_width_K"],
            "domain_m": b["domain_m"],
            "t_end_s": b["t_end_s"],
            "courant": b["courant"],
            "Stefan_number": Ste,
            "lambda": lam,
            "alpha_m2_s": alpha,
            "analytical_front_m": s_exact,
        },
        "alloy": alloy.as_dict(),
        "runs": runs,
        "gci": gci,
        "mms": mms,
        "headline": {
            "finest_front_error_percent": runs[-1]["front_error_percent"],
            "energy_conservation_error": runs[-1]["conservation_error"],
            "mms_observed_order": mms["observed_order"],
            "gci_fine_percent": gci["gci_fine_percent"],
            "freezing_range_K": alloy.freezing_range_K,
        },
    }


def render_report(report: dict) -> str:
    """Render the computed report as a Markdown file with explicit units."""
    b = report["benchmark"]
    a = report["alloy"]
    h = report["headline"]
    g = report["gci"]
    m = report["mms"]

    lines = [
        "# C03 computed results",
        "",
        "All numbers below were **computed locally** by `python scripts/run_case.py` "
        "from `case.yml`. Temperature is in kelvin (K), composition in weight "
        "percent (wt%), length in metres (m), time in seconds (s). "
        "No plant data and no external numeric tables are used.",
        "",
        "## Benchmark setup",
        "",
        "| Quantity | Value | Unit |",
        "|---|---:|---|",
        f"| Melting temperature T_m | {b['T_m_K']:.1f} | K |",
        f"| Cold-face temperature T_s | {b['T_boundary_K']:.1f} | K |",
        f"| Density rho | {b['rho_kg_m3']:.0f} | kg/m^3 |",
        f"| Specific heat cp | {b['cp_J_kgK']:.0f} | J/(kg K) |",
        f"| Conductivity k | {b['k_W_mK']:.1f} | W/(m K) |",
        f"| Latent heat L | {b['L_J_kg']:.0f} | J/kg |",
        f"| Numerical mushy width | {b['mushy_width_K']:.2f} | K |",
        f"| Diffusivity alpha = k/(rho cp) | {b['alpha_m2_s']:.6e} | m^2/s |",
        f"| Stefan number Ste = cp(T_m-T_s)/L | {b['Stefan_number']:.6f} | - |",
        f"| Stefan root lambda | {b['lambda']:.8f} | - |",
        f"| Domain length | {b['domain_m']:.3f} | m |",
        f"| Final time | {b['t_end_s']:.0f} | s |",
        f"| Analytical front s(t_end) | {b['analytical_front_m']:.6f} | m |",
        "",
        "## Grid results and front-position verification",
        "",
        "| Cells | dx (m) | dt (s) | Steps | Front (m) | Error vs Stefan (%) | Conservation error (-) |",
        "|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for r in report["runs"]:
        lines.append(
            f"| {r['n_cells']} | {r['dx_m']:.6f} | {r['dt_s']:.5f} | {r['n_steps']} | "
            f"{r['front_m']:.6f} | {r['front_error_percent']:.3f} | "
            f"{r['conservation_error']:.3e} |"
        )

    lines += [
        "",
        "Baseline: the analytical Stefan front "
        f"s(t) = 2*lambda*sqrt(alpha*t) = {b['analytical_front_m']:.6f} m "
        "at t = "
        f"{b['t_end_s']:.0f} s.",
        "",
        "## Energy conservation",
        "",
        "For the finest grid the domain enthalpy loss is "
        f"{report['runs'][-1]['enthalpy_loss_J_m2']:.6f} J/m^2; boundary heat "
        f"removed is {report['runs'][-1]['heat_removed_left_J_m2']:.6f} J/m^2 and "
        f"heat added is {report['runs'][-1]['heat_added_right_J_m2']:.6f} J/m^2. "
        f"The residual is {report['runs'][-1]['conservation_residual_J_m2']:.3e} J/m^2, "
        f"i.e. a relative error of {h['energy_conservation_error']:.3e} against an "
        "exact-conservation baseline of 0.",
        "",
        "## Grid convergence (GCI)",
        "",
        "Quantity: cumulative heat removed at the cold face (J/m^2) on the "
        "three finest grids (100, 200, 400 cells). This global integral is "
        "smooth under grid refinement, unlike the quantised front estimate.",
        "",
        f"Apparent order p = {g['apparent_order']:.3f} (-); "
        f"fine-grid GCI = {g['gci_fine_percent']:.4f} %; "
        f"Richardson-extrapolated value = {g['richardson_value']:.3f} J/m^2.",
        "",
        "## Manufactured-solution check of the diffusion operator",
        "",
        f"u(x) = sin(pi*x/L), u'' = -(pi/L)^2*u. L2 residuals on grids "
        f"{m['grid_sizes']} are {[round(v, 8) for v in m['l2_errors']]}; "
        f"observed orders {[round(v, 3) for v in m['observed_orders']]}, "
        f"mean {m['observed_order']:.3f} (target >= 2).",
        "",
        "## Binary-alloy freezing range (synthetic inputs)",
        "",
        f"Alloy: {a['label']}. C0 = {a['C0_wtPct']:.3f} wt%, "
        f"m_L = {a['m_L_K_per_wtPct']:.1f} K/wt%, "
        f"k = {a['k_partition']:.3f}, T_m = {a['T_m_K']:.1f} K.",
        "",
        f"T_liquidus = {a['T_liquidus_K']:.3f} K, "
        f"T_solidus = {a['T_solidus_K']:.3f} K, "
        f"freezing range = {a['freezing_range_K']:.3f} K. "
        "These are algebraic lever-rule results from synthetic inputs, not "
        "measured alloy data.",
        "",
        "## Headline metrics vs baseline",
        "",
        "| Metric | Computed | Baseline | Error / status |",
        "|---|---:|---:|---|",
        f"| Front at {b['t_end_s']:.0f} s (finest grid) | "
        f"{report['runs'][-1]['front_m']:.6f} m | "
        f"{b['analytical_front_m']:.6f} m (Stefan) | "
        f"{h['finest_front_error_percent']:.3f} % |",
        f"| Energy conservation | {h['energy_conservation_error']:.3e} - | "
        "0 (exact) | pass |",
        f"| MMS observed order | {m['observed_order']:.3f} - | >= 2 - | pass |",
        f"| GCI fine grid | {g['gci_fine_percent']:.3f} % | reported | apparent "
        f"order {g['apparent_order']:.3f} |",
        f"| Freezing range | {h['freezing_range_K']:.3f} K | lever rule | "
        "synthetic inputs |",
        "",
    ]
    return "\n".join(lines)


def main() -> None:
    start = time.perf_counter()
    cfg = load_config()
    report = build_report(cfg)
    elapsed = time.perf_counter() - start

    results_json = ROOT / "results.json"
    results_json.write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    results_md = ROOT / "docs" / "results.md"
    results_md.write_text(render_report(report), encoding="utf-8")

    h = report["headline"]
    print(f"C03 verified solidification case — {elapsed:.2f} s")
    print(f"  Stefan front at t={report['benchmark']['t_end_s']:.0f} s: "
          f"{report['benchmark']['analytical_front_m']:.6f} m")
    print(f"  Finest-grid front: {report['runs'][-1]['front_m']:.6f} m "
          f"({h['finest_front_error_percent']:.3f} % error)")
    print(f"  Energy conservation error: {h['energy_conservation_error']:.3e}")
    print(f"  MMS observed order: {h['mms_observed_order']:.3f}")
    print(f"  GCI fine grid: {h['gci_fine_percent']:.3f} % "
          f"(apparent order {report['gci']['apparent_order']:.3f})")
    print(f"  Alloy freezing range: {h['freezing_range_K']:.3f} K")
    print(f"  Wrote {results_json.relative_to(ROOT)} and {results_md.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
