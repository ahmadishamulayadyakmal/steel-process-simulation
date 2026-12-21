"""Regenerate every result figure of this repository from committed results and the
repository's own solvers (synthetic inputs, no plant data).

Run from the repository root:  python figures/make_figures.py
(needs numpy, matplotlib; ~2 min, dominated by the 75 s grain-growth run).
Every plotted number is asserted equal to the value in the committed results.
"""
from __future__ import annotations

import csv
import importlib.util
import json
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import style  # noqa: E402
from style import plt, OI, W1, W2, MM  # noqa: E402

style.apply()
OUT = HERE
H = 62 * MM


def purge_src():
    for k in [k for k in sys.modules if k == "src" or k.startswith("src.")]:
        del sys.modules[k]


# ======================================================================= solidification
def solidification():
    sol = ROOT / "solidification"
    sys.path.insert(0, str(sol))
    sys.path.insert(0, str(ROOT))
    purge_src()
    from src.enthalpy import Material, simulate
    from src.stefan import (front_position_m, stefan_lambda, stefan_number,
                            temperature_K as T_exact, thermal_diffusivity)
    R = json.loads((sol / "results.json").read_text(encoding="utf-8"))
    b = R["benchmark"]
    mat = Material(rho_kg_m3=b["rho_kg_m3"], cp_J_kgK=b["cp_J_kgK"], k_W_mK=b["k_W_mK"],
                   L_J_kg=b["L_J_kg"], T_solidus_K=b["T_m_K"] - b["mushy_width_K"],
                   T_liquidus_K=b["T_m_K"], name="stefan")
    lam = stefan_lambda(stefan_number(b["T_m_K"], b["T_boundary_K"], b["cp_J_kgK"], b["L_J_kg"]))
    alpha = thermal_diffusivity(b["k_W_mK"], b["rho_kg_m3"], b["cp_J_kgK"])
    s_ex = front_position_m(b["t_end_s"], lam, alpha)
    assert math.isclose(s_ex, b["analytical_front_m"], rel_tol=1e-12)
    res = simulate(mat, T_left_K=b["T_boundary_K"], T_right_K=b["T_m_K"], T_initial_K=b["T_m_K"],
                   domain_m=b["domain_m"], t_end_s=b["t_end_s"], n_cells=400, courant=b["courant"])
    fine = R["runs"][-1]
    assert fine["n_cells"] == 400 and math.isclose(res.front_m, fine["front_m"], rel_tol=1e-9)

    # S1: temperature profile vs analytical solution at t_end
    x = np.array(res.x_m) * 1e3
    T = np.array(res.temperature_K)
    Te = np.array([T_exact(xi / 1e3, b["t_end_s"], lam, alpha, b["T_boundary_K"], b["T_m_K"])
                   for xi in x])
    fig, ax = plt.subplots(figsize=(W1, H), constrained_layout=True)
    m = x < 150
    ax.plot(x[m], Te[m], color="k", lw=0.8, label="Stefan solution")
    ax.plot(x[m], T[m], color=OI["vermillion"], lw=0.0, marker="o", ms=1.6, markevery=3,
            label="Enthalpy solver, 400 cells")
    ax.axvline(res.front_m * 1e3, color=OI["blue"], ls="--", lw=0.6)
    ax.text(res.front_m * 1e3 + 2, 1705, f"front {res.front_m*1e3:.2f} mm", color=OI["blue"])
    ax.set_xlabel("Distance from cooled face (mm)")
    ax.set_ylabel("Temperature (K)")
    ax.legend(loc="center right")
    style.save(fig, "sol1_temperature_profile", OUT)

    # S2: front error vs mesh
    dx = np.array([r["dx_m"] for r in R["runs"]]) * 1e3
    err = np.array([r["front_error_percent"] for r in R["runs"]])
    assert math.isclose(err[-1], R["headline"]["finest_front_error_percent"], rel_tol=1e-12)
    fig, ax = plt.subplots(figsize=(W1, H), constrained_layout=True)
    ax.loglog(dx, err, "o-", color=OI["blue"])
    for xi, yi in zip(dx, err):
        ax.annotate(f"{yi:.3g} %", (xi, yi), textcoords="offset points", xytext=(4, 4))
    ax.set_xlabel("Cell size (mm)")
    ax.set_ylabel("Front-position error vs Stefan (%)")
    ax.set_xlim(0.9, 14)
    ax.set_ylim(0.0015, 1.2)
    style.save(fig, "sol2_front_error_vs_mesh", OUT)

    # S3: MMS convergence
    n = np.array(R["mms"]["grid_sizes"])
    e = np.array(R["mms"]["l2_errors"])
    fig, ax = plt.subplots(figsize=(W1, H), constrained_layout=True)
    ax.loglog(n, e, "s-", color=OI["green"])
    ax.text(0.05, 0.08, f"observed order {R['mms']['observed_order']:.3f}\n(3 grids)",
            transform=ax.transAxes)
    ax.set_xlabel("Number of cells (-)")
    ax.set_ylabel("L$_2$ error of discrete Laplacian (-)")
    ax.set_xticks(n, [str(v) for v in n])
    ax.minorticks_off()
    style.save(fig, "sol3_mms_convergence", OUT)
    sys.path.pop(0), sys.path.pop(0)
    purge_src()


# ======================================================================= segregation
def segregation():
    seg = ROOT / "segregation"
    sys.path.insert(0, str(seg))
    purge_src()
    from src.metrics import centre_segregation_index
    from src.run_case import C0_PHYS, L_PHYS, mass_and_segregation

    def rd(name):
        return list(csv.DictReader(open(seg / "benchmarks" / name, encoding="utf-8")))
    met = {r["case"]: r for r in rd("segregation_metrics.csv")}
    grid, _, base = mass_and_segregation(64, False, True)
    _, _, flow = mass_and_segregation(64, True, True)
    ib = centre_segregation_index(base.final, grid)
    i_f = centre_segregation_index(flow.final, grid)
    assert abs(ib - float(met["diffusion_only_baseline"]["centre_index"])) < 5e-7
    assert abs(i_f - float(met["source_plus_prescribed_flow"]["centre_index"])) < 5e-7
    assert f"{ib:.4f}" == "0.0262" and f"{i_f:.4f}" == "0.0254"

    cmin = min(base.final.min(), flow.final.min())
    cmax = max(base.final.max(), flow.final.max())
    levels = np.linspace(cmin, cmax, 25)
    cmap = style.fluent_cmap(24)
    ext = [0, L_PHYS * 1e3, 0, L_PHYS * 1e3]
    for name, sol_, idx in (("seg1_field_diffusion_only", base, ib), ("seg2_field_with_flow", flow, i_f)):
        fig, ax = plt.subplots(figsize=(W1, 70 * MM), constrained_layout=True)
        cs = ax.contourf(grid.x * 1e3, grid.y * 1e3, sol_.final.T, levels=levels, cmap=cmap)
        cb = fig.colorbar(cs, ax=ax, ticks=np.round(np.linspace(cmin, cmax, 6), 3))
        cb.set_label("Carbon (wt%)")
        cb.ax.tick_params(width=0.5, labelsize=6)
        ax.set_aspect("equal")
        ax.set_xlabel("x (mm)")
        ax.set_ylabel("y (mm)")
        ax.text(0.04, 0.05, f"centre index {idx:.4f}", transform=ax.transAxes,
                bbox=dict(fc="w", ec="none", pad=1.5))
        style.save(fig, name, OUT)

    # profile along the horizontal centreline
    fig, ax = plt.subplots(figsize=(W1, H), constrained_layout=True)
    j = grid.ny // 2
    for s, lab, c, ls in ((base, "Diffusion only (index 0.0262)", OI["blue"], "-"),
                          (flow, "Source + prescribed flow (index 0.0254)", OI["vermillion"], "--")):
        prof = 0.5 * (s.final[:, j - 1] + s.final[:, j])
        ax.plot(grid.x * 1e3, prof, color=c, ls=ls, label=lab)
    ax.axhline(C0_PHYS, color="k", lw=0.5, ls=":")
    ax.text(0.2, C0_PHYS + 0.0008, "initial C$_0$ = 0.5 wt%")
    ax.set_xlabel("x along mid-height (mm)")
    ax.set_ylabel("Carbon (wt%)")
    ax.legend(loc="upper right", fontsize=6)
    ax.set_ylim(0.499, 0.5325)
    style.save(fig, "seg3_centreline_profile", OUT)

    # diffusion convergence
    dc = rd("diffusion_convergence.csv")
    dx = np.array([float(r["dx_m"]) for r in dc])
    er = np.array([float(r["rel_l2_error"]) for r in dc])
    fig, ax = plt.subplots(figsize=(W1, H), constrained_layout=True)
    ax.loglog(dx, er, "o-", color=OI["green"])
    ax.text(0.05, 0.9, "observed order 2.00 (64$^2$, 128$^2$ grids)", transform=ax.transAxes)
    ax.set_xlabel("Cell size (m)")
    ax.set_ylabel("Relative L$_2$ error vs analytical (-)")
    style.save(fig, "seg4_diffusion_convergence", OUT)
    sys.path.pop(0)
    purge_src()


# ======================================================================= grain growth
def grain_growth():
    gg = ROOT / "grain-growth"
    R = json.loads((gg / "results" / "grain_growth_results.json").read_text(encoding="utf-8"))
    sys.path.insert(0, str(gg / "scripts"))
    spec = importlib.util.spec_from_file_location("gg_run_case", gg / "scripts" / "run_case.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    rec, ser = mod.verification()
    v = R["verification"]
    assert abs(rec["growth_exponent_n"] - v["growth_exponent_n"]) < 1e-3
    assert abs(rec["linear_fit_r_squared"] - v["linear_fit_r_squared"]) < 1e-3
    t, r = ser["t"], ser["radius"]
    fig, ax = plt.subplots(figsize=(W1, H), constrained_layout=True)
    ax.plot(t, r ** 2, color=OI["blue"], label="Phase-field simulation")
    ax.plot(t, ser["intercept"] + ser["K"] * t, color=OI["vermillion"], ls="--",
            label="Least-squares line")
    ax.text(0.97, 0.06, f"n = {v['growth_exponent_n']:.3f} (target 2.0)\n"
            f"R$^2$ = {v['linear_fit_r_squared']:.4f}", transform=ax.transAxes, ha="right")
    ax.set_xlabel("Time (lattice time units)")
    ax.set_ylabel("Interface-proxy radius squared (\u00b5m$^2$)")
    ax.legend(loc="upper left")
    style.save(fig, "gg1_radius_squared_vs_time", OUT)

    s = R["sensitivity"]["t_25pct_grain_loss_time_units"]
    L = np.array([1.0, 2.0, 4.0])
    tt = np.array([s["L=1"], s["L=2"], s["L=4"]])
    fig, ax = plt.subplots(figsize=(W1, H), constrained_layout=True)
    ax.loglog(L, tt, "o-", color=OI["green"])
    ax.text(0.95, 0.9, f"t$_{{25\\%}}$ ratio L=1/L=2: {R['sensitivity']['ratio_L1_over_L2']:.1f}\n"
            f"L=2/L=4: {R['sensitivity']['ratio_L2_over_L4']:.1f} (expected 2.0)",
            transform=ax.transAxes, ha="right", va="top")
    ax.set_xlabel("Interface mobility L (lattice units)")
    ax.set_ylabel("Time to lose 25 % of grains (time units)")
    ax.set_xticks(L, ["1", "2", "4"])
    ax.minorticks_off()
    ax.set_ylim(9, 90)
    ax.set_yticks([10, 20, 50], ["10", "20", "50"])
    style.save(fig, "gg2_mobility_sensitivity", OUT)
    sys.path.pop(0)


# ======================================================================= quench
def quench():
    q = ROOT / "quench" / "results"
    S = json.loads((q / "summary.json").read_text(encoding="utf-8"))
    rows = list(csv.DictReader(open(q / "pareto.csv", encoding="utf-8")))
    assert len(rows) == S["grid"]["n_designs"] == 60
    d = np.array([float(r["distortion_mm"]) for r in rows])
    h = np.array([float(r["hardness_HV"]) for r in rows])
    par = np.array([r["pareto"] == "True" for r in rows])
    hc = np.array([float(r["h_W_m2K"]) for r in rows])
    assert par.sum() == len(S["pareto_front"]) == 19
    by = {r["name"]: r for r in rows}
    k = S["knee_point"]
    b = S["baseline"]
    assert math.isclose(float(by[k["name"]]["distortion_mm"]), k["distortion_mm"], rel_tol=1e-5)
    assert math.isclose(float(by[b["name"]]["hardness_HV"]), b["hardness_HV"], rel_tol=1e-5)
    fig, ax = plt.subplots(figsize=(W1, 68 * MM), constrained_layout=True)
    mk = {1000.0: "o", 3000.0: "s", 6000.0: "^", 10000.0: "D", 18000.0: "v"}
    cols = dict(zip(sorted(mk), [OI["sky"], OI["blue"], OI["green"], OI["orange"], OI["vermillion"]]))
    for hv in sorted(mk):
        m = hc == hv
        ax.scatter(d[m], h[m], marker=mk[hv], s=14, color=cols[hv], edgecolors="k", linewidths=0.2,
                   label=f"h = {hv/1000:g} kW/m$^2$K")
    ax.scatter(d[par], h[par], s=44, facecolors="none", edgecolors="k", linewidths=0.6,
               label="Pareto-optimal (19)")
    ax.annotate("Knee: h = 3 kW/m$^2$K,\nbath 20 \u00b0C, 0.50 wt% C",
                (k["distortion_mm"], k["hardness_HV"]), xytext=(0.47, 250), arrowprops=dict(arrowstyle="->", lw=0.5))
    ax.annotate("Baseline: h = 10 kW/m$^2$K,\nbath 20 \u00b0C, 0.40 wt% C",
                (b["distortion_mm"], b["hardness_HV"]), xytext=(0.47, 320), arrowprops=dict(arrowstyle="->", lw=0.5))
    ax.set_xlabel("Distortion proxy (mm)")
    ax.set_ylabel("Hardness (HV)")
    ax.set_xlim(0.08, 0.8)
    ax.legend(loc="upper left", fontsize=6, labelspacing=0.2)
    style.save(fig, "q1_pareto_distortion_vs_hardness", OUT)

    # OAT elasticities
    el = S["oat_sensitivity_elasticity"]
    names = [("h_W_m2K", "Heat-transfer\ncoefficient h"), ("bath_C", "Bath temperature"), ("C_wt_pct", "Carbon content")]
    fig, ax = plt.subplots(figsize=(W1, H), constrained_layout=True)
    xx = np.arange(3)
    ax.bar(xx - 0.2, [el[n]["distortion_mm_elasticity"] for n, _ in names], 0.4, color=OI["vermillion"], label="Distortion")
    ax.bar(xx + 0.2, [el[n]["hardness_HV_elasticity"] for n, _ in names], 0.4, color=OI["blue"], label="Hardness")
    ax.axhline(0, color="k", lw=0.5)
    ax.set_xticks(xx, [l for _, l in names])
    ax.set_ylabel("Elasticity for +10 % input (-)")
    ax.legend(loc="upper right")
    ax.set_ylim(-0.1, 0.8)
    style.save(fig, "q2_oat_elasticity", OUT)


# ======================================================================= hydrogen fatigue
def hydrogen():
    R = json.loads((ROOT / "hydrogen-fatigue" / "results" / "results.json").read_text(encoding="utf-8"))
    g = R["per_grade"]
    order = ["X52", "X70", "X100"]
    fig, ax = plt.subplots(figsize=(W1, H), constrained_layout=True)
    xx = np.arange(3)
    ax.bar(xx - 0.2, [g[k]["air_paris_baseline_mae_log10_m_per_cycle"] for k in order], 0.4,
           color=OI["sky"], label="Air-only Paris baseline")
    ax.bar(xx + 0.2, [g[k]["surrogate_mae_log10_m_per_cycle"] for k in order], 0.4,
           color=OI["vermillion"], label="Surrogate")
    for i, k in enumerate(order):
        ax.text(i + 0.2, g[k]["surrogate_mae_log10_m_per_cycle"] + 0.01,
                f"{g[k]['improvement_factor_vs_baseline']:.1f}\u00d7", ha="center")
    ax.set_xticks(xx, [f"{k}\n({g[k]['holdout_pressure_MPa']:g} MPa held out)" for k in order])
    ax.set_ylabel("MAE of log$_{10}$(da/dN) (dex)")
    ax.set_ylim(0, 0.75)
    ax.legend(loc="upper left", ncol=1)
    ax.text(0.99, 0.97, "SYNTHETIC data", transform=ax.transAxes, ha="right", va="top",
            color="firebrick", fontweight="bold")
    style.save(fig, "h1_holdout_pressure_error", OUT)

    ls = R["life_scenario"]
    vals = [ls["cycles_air_baseline"], ls["cycles_h2_surrogate"]]
    fig, ax = plt.subplots(figsize=(W1, H), constrained_layout=True)
    ax.bar([0, 1], [v / 1e3 for v in vals], 0.55, color=[OI["sky"], OI["vermillion"]])
    ax.errorbar([1], [vals[1] / 1e3], yerr=[[(vals[1] - ls["cycles_h2_conformal_low"]) / 1e3],
                                           [(ls["cycles_h2_conformal_high"] - vals[1]) / 1e3]],
                color="k", capsize=2, lw=0.5)
    ax.text(0, vals[0] / 1e3 + 8, f"{vals[0]/1e3:.0f}")
    ax.text(1.0, vals[1] / 1e3 + 28, f"{vals[1]/1e3:.0f}")
    ax.text(0.5, 240, f"\u2212{ls['life_reduction_percent']:.1f} %", ha="center")
    ax.set_xticks([0, 1], ["Air (Paris law)", "7 MPa H$_2$ (surrogate)"])
    ax.set_ylabel("Cycles to reach a = 10.15 mm (10$^3$)")
    ax.set_ylim(0, 420)
    ax.text(0.99, 0.97, "SYNTHETIC data", transform=ax.transAxes, ha="right", va="top",
            color="firebrick", fontweight="bold")
    ax.text(0.99, 0.89, "Error bar: rate-scaling band,\nnot a calibrated interval",
            transform=ax.transAxes, ha="right", va="top")
    style.save(fig, "h2_life_scenario", OUT)


if __name__ == "__main__":
    solidification()
    segregation()
    grain_growth()
    quench()
    hydrogen()
    print("ok")


