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
