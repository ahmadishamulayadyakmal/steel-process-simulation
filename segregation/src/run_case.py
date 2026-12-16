"""Reproduce all results reported in README.md.

Usage from the repository root:

    python -m src.run_case          # full grids
    python -m src.run_case --smoke  # smaller grids, fast CI check

All outputs are deterministic (no random numbers, no seed needed).
"""

from __future__ import annotations

import argparse
import csv
import math
from pathlib import Path

import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # repository root, for common/
from common.params import load_shared_params  # noqa: E402

from .analytical import relative_l2, two_mode_field
from .grid import Grid, VelocityField, stable_dt
from .metrics import centre_segregation_index, global_segregation_ratio
from .solver import solve

ROOT = Path(__file__).resolve().parent.parent
BENCH = ROOT / "benchmarks"

# Verification case: nondimensional diffusion on a unit square.
D_VERIFY = 1.0       # m^2/s (nondimensional units)
L_VERIFY = 1.0       # m
T_VERIFY = 0.05      # s

# Physical surrogate case: small liquid pool, solute rejection + prescribed flow.
L_PHYS = 0.01        # m
D_PHYS = 5.0e-9      # m^2/s, solute diffusivity in liquid steel (order of magnitude)
C0_PHYS = load_shared_params()["C0_wt_pct"]  # wt% carbon, shared via common/params.json
U_AMP = 3.2e-8       # m^2/s stream-function amplitude -> peak speed ~1.0e-5 m/s
T_PHYS = 600.0       # s
S0 = 2.0e-4          # wt%/s, peak mushy-zone solute rejection rate
TAU = 300.0          # s, rejection decay time
SIGMA = 0.002        # m, width of rejection zone


def rejection_source(x, y, t):
    """Solute rejected into the liquid by a locally solidifying region."""
    return (
        S0
        * np.exp(-t / TAU)
        * np.exp(-((x - L_PHYS / 2.0) ** 2 + (y - L_PHYS / 2.0) ** 2) / (2.0 * SIGMA**2))
    )


def _write_csv(name: str, header: list[str], rows: list[list], output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    with (output_dir / name).open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(header)
        writer.writerows(rows)


def diffusion_verification(grids: list[int]) -> list[dict]:
    """Compare numerical diffusion against analytical eigenmode decay."""
    rows: list[dict] = []
    for n in grids:
        grid = Grid(n, n, L_VERIFY, L_VERIFY)
        c0 = grid.field_from(lambda x, y: two_mode_field(x, y, 0.0, D_VERIFY))
        dt = stable_dt(grid, D_VERIFY, safety=0.4)
        sol = solve(grid, c0, D_VERIFY, T_VERIFY, dt=dt, boundary=lambda x, y, t: 0.0)
        exact = grid.field_from(lambda x, y: two_mode_field(x, y, T_VERIFY, D_VERIFY))
        err = relative_l2(sol.final, exact)
        rows.append(
            {
                "nx": n,
                "ny": n,
                "dx_m": grid.dx,
                "dt_s": dt,
                "steps": int(math.ceil(T_VERIFY / dt)),
                "rel_l2_error": err,
            }
        )
    for i in range(1, len(rows)):
        rows[i]["observed_order"] = math.log2(rows[i - 1]["rel_l2_error"] / rows[i]["rel_l2_error"])
    if rows:
        rows[0]["observed_order"] = float("nan")
    return rows


def mass_and_segregation(n: int, with_flow: bool, with_source: bool):
    grid = Grid(n, n, L_PHYS, L_PHYS)
    c0 = np.full(grid.shape, C0_PHYS)
    velocity = (
        VelocityField.recirculating(grid, U_AMP) if with_flow else VelocityField.zero(grid)
    )
    sol = solve(
        grid,
        c0,
        D_PHYS,
        T_PHYS,
        velocity=velocity,
        source=rejection_source if with_source else None,
        safety=0.4,
    )
    return grid, velocity, sol


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--smoke", action="store_true", help="use smaller grids for CI")
    args = parser.parse_args()

    verify_grids = [16, 32] if args.smoke else [32, 64, 128]
    phys_n = 24 if args.smoke else 64
    out_dir = BENCH / "smoke" if args.smoke else BENCH

    verify = diffusion_verification(verify_grids)
    _write_csv(
        "diffusion_convergence.csv",
        ["nx", "ny", "dx_m", "dt_s", "steps", "rel_l2_error", "observed_order"],
        [
            [
                r["nx"], r["ny"], f"{r['dx_m']:.6g}", f"{r['dt_s']:.6g}",
                r["steps"], f"{r['rel_l2_error']:.6e}",
                "" if math.isnan(r.get("observed_order", float("nan")))
                else f"{r['observed_order']:.3f}",
            ]
            for r in verify
        ],
        output_dir=out_dir,
    )
    print("Verification: decaying sine modes, Dirichlet walls, D=1 m^2/s, t=0.05 s")
    for r in verify:
        order = r.get("observed_order", float("nan"))
        order_txt = "-" if math.isnan(order) else f"{order:.2f}"
        print(f"  grid {r['nx']:>3}: dx={r['dx_m']:.3g} m  "
              f"rel L2={r['rel_l2_error']:.3e}  order={order_txt}")

    grid, velocity, no_source = mass_and_segregation(phys_n, True, False)
    _, _, baseline = mass_and_segregation(phys_n, False, True)
    _, _, with_flow = mass_and_segregation(phys_n, True, True)

    drift = abs(no_source.mass[-1] - no_source.mass[0]) / abs(no_source.mass[0])
    source_added = with_flow.source_integral[-1]
    balance_err = abs((with_flow.mass[-1] - with_flow.mass[0]) - source_added)
    balance_rel = balance_err / abs(source_added)
    div_max = float(np.max(np.abs(velocity.divergence(grid))))

    _write_csv(
        "mass_balance.csv",
        ["dx_m", "dt_s", "peak_speed_m_s", "max_divergence_1_s",
         "mass_drift_no_source_rel", "mass_drift_no_source_wt_pct_m2",
         "source_added_wt_pct_m2", "source_balance_rel_error"],
        [[
            f"{grid.dx:.6g}",
            f"{stable_dt(grid, D_PHYS, velocity, 0.4):.6g}",
            f"{velocity.peak_speed():.6g}",
            f"{div_max:.3e}",
            f"{drift:.3e}",
            f"{abs(no_source.mass[-1] - no_source.mass[0]):.3e}",
            f"{source_added:.6g}",
            f"{balance_rel:.3e}",
        ]],
        output_dir=out_dir,
    )
    print("\nMass balance: no-flux, prescribed recirculating flow, D=5e-9 m^2/s")
    print(f"  peak speed = {velocity.peak_speed():.3e} m/s, max div = {div_max:.3e} 1/s")
    print(f"  relative mass drift (no source) = {drift:.3e}")
    print(f"  relative source-balance error    = {balance_rel:.3e}")

    idx_base = centre_segregation_index(baseline.final, grid)
    idx_flow = centre_segregation_index(with_flow.final, grid)
    cbase = baseline.final
    cflow = with_flow.final
    _write_csv(
        "segregation_metrics.csv",
        ["case", "t_end_s", "C0_wt_pct", "mean_C_wt_pct", "max_C_wt_pct",
         "min_C_wt_pct", "centre_index", "max_mean_ratio"],
        [
            ["diffusion_only_baseline", f"{T_PHYS:.6g}", f"{C0_PHYS:.6g}",
             f"{np.mean(cbase):.6g}", f"{np.max(cbase):.6g}", f"{np.min(cbase):.6g}",
             f"{idx_base:.6g}", f"{global_segregation_ratio(cbase):.6g}"],
            ["source_plus_prescribed_flow", f"{T_PHYS:.6g}", f"{C0_PHYS:.6g}",
             f"{np.mean(cflow):.6g}", f"{np.max(cflow):.6g}", f"{np.min(cflow):.6g}",
             f"{idx_flow:.6g}", f"{global_segregation_ratio(cflow):.6g}"],
        ],
        output_dir=out_dir,
    )
    print(f"\nSegregation surrogate: L=0.01 m, C0={C0_PHYS:g} wt%, t=600 s")
    print(f"  centre index, diffusion baseline = {idx_base:+.4f}")
    print(f"  centre index, with flow          = {idx_flow:+.4f}")
    print(f"  max C with flow                  = {np.max(cflow):.4f} wt%")
    print(f"\nWrote CSV results to {out_dir}")


if __name__ == "__main__":
    main()
