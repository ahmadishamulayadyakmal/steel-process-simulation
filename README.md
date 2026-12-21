# steel-process-simulation

[![CI](https://github.com/ahmadishamulayadyakmal/steel-process-simulation/actions/workflows/ci.yml/badge.svg)](https://github.com/ahmadishamulayadyakmal/steel-process-simulation/actions/workflows/ci.yml)

Five small, open Python solvers for steel-process physics, each with tests that check the code against an analytical solution or a hand calculation. All inputs are published constants or synthetic values. **No plant data is used, and nothing here is validated against a plant.**

This repository replaces five separate repositories. Their commit history is kept in the matching folder (`git log -- <folder>`).

| Folder | What it computes | Moved from | Verified here (reproducible by `pytest` or the run script) | NOT verified |
|---|---|---|---|---|
| [`solidification/`](solidification) | 1D enthalpy solidification of a strand: front position, energy balance | `verified-cast-solidification` (this repo, renamed) | Front position vs Stefan solution, error 0.003 %; MMS order 2.007; energy balance error 1.5e-13; GCI 0.0078 % | Shrinkage, porosity, hot tearing (not modelled). No plant data. |
| [`segregation/`](segregation) | 2D solute transport with a prescribed flow and a synthetic solute source | `casting-segregation-cfd` | Diffusion vs analytical eigenmode (order 2.00); mass balance to machine precision | Not a CFD solver: no momentum or energy solve, no phase change. Ingot segregation maps are literature context only. |
| [`grain-growth/`](grain-growth) | 2D phase-field grain growth | `phase-field-grain-growth` | Growth exponent 1.995 vs 2.0 (tolerance 0.4); R^2 vs t linearity 0.9804 | No comparison with a PRISMS-PF run or with measured grain sizes. |
| [`quench/`](quench) | Quench distortion vs hardness trade-off (Pareto study) | `quench-distortion-optimizer` | JMAK and Koistinen-Marburger checks, Andrews Ms hand check, mesh check (0.049 %), 14 tests | Surrogate model is not validated against measured distortion. |
| [`hydrogen-fatigue/`](hydrogen-fatigue) | Hydrogen-assisted fatigue crack growth (synthetic data): Paris-law life and a small surrogate | `hydrogen-fatigue-icme` | Paris-law units, life integral vs analytic m = 2 case, grouped split without leakage, clean-checkout run reproduces committed results | Real API 5L specimens, fitness-for-service. Data are synthetic. |

Numbers in the table come from each folder's own README and `docs/`. The tests run in CI. The `grain-growth` run script (about 75 s) was re-run locally and reproduces the committed numbers (differences only in the last digits). The `quench` study script was not re-run in this consolidation; only its tests were. Where a number could not be reproduced by a test or script, it is not claimed.

## Results at a glance

Run `python figures/make_figures.py` from the repository root to regenerate every figure (PNG 600 dpi in `figures/png/`, PDF in `figures/pdf/`, about 2 min). The script re-runs the repository's own solvers where a field is needed and asserts that each plotted number equals the committed result. Style: Springer Nature (84 mm single column, Times, 7 pt, Okabe-Ito palette, Fluent-style rainbow for the concentration fields).

**All inputs are synthetic or published constants. Nothing here is validated against plant data.** The hydrogen-fatigue data are synthetic and generated from the same closed-form law as the surrogate, so those figures verify the code chain only.

### Solidification

- **Fig. S1** (`sol1_temperature_profile`): temperature profile at t = 1200 s, 400 cells, against the Stefan solution. *Reading:* the solver follows the analytical profile and puts the front at 62.21 mm.
- **Fig. S2** (`sol2_front_error_vs_mesh`): front-position error against cell size, 50 to 400 cells. *Reading:* the error falls from 0.503 % to 0.0028 % (fine grid, matching the 0.003 % in the table above).
- **Fig. S3** (`sol3_mms_convergence`): L2 error of the discrete Laplacian on 40, 80, 160 cells (manufactured solution). *Reading:* observed order 2.007.

### Segregation (2D, prescribed flow, synthetic solute source)

- **Fig. G1 / G2** (`seg1_field_diffusion_only`, `seg2_field_with_flow`): carbon field at t = 600 s, 64 x 64 cells, same colour scale. One field per figure.
- **Fig. G3** (`seg3_centreline_profile`): carbon along the mid-height line, both cases. *Reading:* the prescribed circulation lowers the centre segregation index from 0.0262 to 0.0254 (about 3 %). The circulation is a prescribed field, not a momentum solution, so this is a comparison between two synthetic cases.
- **Fig. G4** (`seg4_diffusion_convergence`): relative L2 error against an analytical eigenmode solution on 32^2, 64^2, 128^2 grids. *Reading:* second order (2.00).

### Grain growth (2D phase field, 96 x 96 cells, 24 initial grains, seed 20240117)

- **Fig. P1** (`gg1_radius_squared_vs_time`): squared interface-proxy radius against time with the least-squares line. *Reading:* growth exponent n = 1.995 (target 2.0), R^2 = 0.9804. The curve wiggles around the line, so this is one realisation of a small system.
- **Fig. P2** (`gg2_mobility_sensitivity`): time to lose 25 % of the grains for mobility L = 1, 2, 4 (48 x 48 cells, 12 grains). *Reading:* each doubling of L halves the time (ratio 2.0 and 2.0).

### Quench (60 designs: 5 h values x 4 bath temperatures x 3 carbon contents)

- **Fig. Q1** (`q1_pareto_distortion_vs_hardness`): distortion proxy against hardness for all 60 designs, 19 Pareto-optimal ones ringed. *Reading:* the knee point (h = 3 kW/m2K, 20 degC bath, 0.50 wt% C) has 26.9 % less distortion than the baseline for 5.5 % less hardness.
- **Fig. Q2** (`q2_oat_elasticity`): one-at-a-time elasticity of distortion and hardness for a +10 % change of each input. *Reading:* h drives distortion (0.22); carbon drives hardness (0.63). Association only, not causal attribution.

### Hydrogen-assisted fatigue (540 synthetic rows)

- **Fig. H1** (`h1_holdout_pressure_error`): log10(da/dN) error on a held-out hydrogen pressure for three grades. *Reading:* the surrogate is 4.1 to 6.6 times better than an air-only Paris law. Interval coverage at the held-out pressure is only 10 to 28 % against 90 % nominal (see `hydrogen-fatigue/results/results.md`).
- **Fig. H2** (`h2_life_scenario`): cycles from a = 2 mm to 10.15 mm, X100, 7 MPa, stress range 200 MPa. *Reading:* 355,546 cycles in air against 117,104 in hydrogen (-67.1 %). The bar shows the rate-scaling band (100,836 to 135,998), not a calibrated confidence interval. A screening calculation, not fitness for service.

## Shared parameters

Values used by more than one solver live in one file, [`common/params.json`](common/params.json): carbon content `C0_wt_pct = 0.5` and melting temperature `T_m_K = 1811.0`. `solidification/` and `segregation/` both read it, and `python -m pytest common` fails if they disagree. These values are synthetic and illustrative. Other constants (for example density and heat capacity) differ between folders on purpose: they describe different materials or states (liquid or mushy strand vs a solid quenched part) and are documented in each folder.

## How to run

Python 3.10 or newer. Run every command inside the folder.

| Folder | Install | Test | Reproduce results |
|---|---|---|---|
| `solidification/` | `pip install -r requirements.txt` | `python -m pytest -q` | `python scripts/run_case.py` |
| `segregation/` | `pip install -r requirements.txt` | `python -m pytest -q` | `python -m src.run_case` (add `--smoke` for the fast grids) |
| `grain-growth/` | `pip install -r requirements.txt` | `python -m pytest -q` | `python scripts/run_case.py` |
| `quench/` | `pip install -r requirements.txt` | `python -m pytest -q` | `python -m quenchopt.study` (see folder README) |
| `hydrogen-fatigue/` | `pip install -r requirements.txt` | `PYTHONPATH=src python -m pytest -q` | `PYTHONPATH=src python -m h2icme.cli --out results` |

Shared-parameter check, from the repository root: `python -m pytest common -q`.

## Continuous integration

One workflow, [`.github/workflows/ci.yml`](.github/workflows/ci.yml), runs a matrix over the five folders (README check, install, tests, and a reproduction step for `solidification`, `segregation` and `hydrogen-fatigue`) plus the shared-parameter test. The old per-folder workflows were removed because GitHub only runs workflows in the root `.github/`.

## Limits

- Verification (the code solves the equations correctly) is not validation (the equations describe a real plant). Only verification is claimed.
- The solvers are small teaching-scale codes. They are not production models.
- Literature values quoted in folder READMEs are external context, not results of this code.

## Cite and licence

See [`CITATION.cff`](CITATION.cff). MIT licence ([`LICENSE`](LICENSE)). Each folder also keeps its own `CITATION.cff` and `LICENSE`.
