# 1D enthalpy solidification of a cast strand: front position checked against the Stefan solution (C03)

## Industrial problem

As a steel strand solidifies the mushy zone resists feeding; shrinkage porosity and hot tearing appear near the shell. Operators need a fast, verified model of shell growth and front position. This solver computes only the 1D front position and energy balance. It does **not** model shrinkage, porosity, feeding or hot tearing.

**Why it happens.** Latent-heat release, Darcy drag in the mushy zone and convection interact; a fixed-grid method must handle a moving phase boundary without losing conservation.

This repository implements the **conduction-controlled verification slice** of that problem: a 1D fixed-grid enthalpy solver for shell growth, checked against an analytical Stefan benchmark. Darcy drag, fluid flow and a hot-tearing criterion are deliberately out of scope (see Limitations).

## Data (no plant data)

Open/journal benchmark only: the fixed-grid enthalpy formulation of Voller & Prakash (1987, R16) together with the one-phase analytical Stefan solution (Crank, 1984, R31; see also Voller, Cross & Markatos, 1987, R18). Material constants in `case.yml` (T_m = 1811 K, rho = 7000 kg/m^3, cp = 700 J/(kg K), k = 30 W/(m K), L = 270000 J/kg) are **synthetic benchmark inputs**, chosen to be physically representative of an iron-like pure substance. The binary-alloy entry is likewise **synthetic and explicitly labelled illustrative**; it is an algebraic lever-rule calculation, not a fitted model. No plant or measured data are used as inputs.

> Only open datasets and published literature are used. No plant or proprietary data are held here. Numbers quoted from papers or taken as physical constants are external literature; every number in the Results section is computed locally from those inputs.

## Tool chain

Python 3.10+ with a **standard-library-only runtime** (`math`, `json`, `dataclasses`). `pytest` is the only development dependency, installed into a repo-local `.venv`. `scripts/run_case.py` reads `case.yml`, runs the solver on four grids and regenerates `docs/results.md` and `results.json`. CI (the root `.github/workflows/ci.yml` (matrix job `solidification`)) installs `requirements.txt`, runs `pytest`, and reproduces the case.

The original skeleton also listed a Fortran/`fpm`/`libthermo`/HDF5/FVM-SIMPLE implementation. That larger code is **not present here**; this repository is a minimal, genuinely runnable and verified Python slice, not a claim of that full implementation.

## Method

Fixed-grid enthalpy (mushy-zone) method in 1D:

- `dH/dt = k d^2T/dx^2`, with `H(T)` piecewise linear across a mushy band `[T_m - 0.1 K, T_m]`.
- Uniform finite volumes with centred diffusion and Dirichlet faces; explicit stepping at `courant = 0.25` of the diffusion stability limit `dx^2/alpha`, `alpha = k/(rho cp)` in m^2/s.
- Initially liquid at `T_m` (K); the cold face is held at `T_s = 1700 K`; the far face at `T_m`.
- Interface thickness from the cell-averaged liquid fraction, `s = L - integral(f_l dx)` (m), which avoids the O(dx) bias of sampling `T = T_m` at cell centres.
- Analytical baseline: `s(t) = 2*lambda*sqrt(alpha*t)`, with `sqrt(pi)*lambda*exp(lambda^2)*erf(lambda) = Ste` and `Ste = cp*(T_m - T_s)/L` (dimensionless).
- Verification metrics: front-position error vs Stefan, a domain enthalpy/boundary-heat audit, an MMS check of the centred diffusion operator (`u = sin(pi x/L)`), and a fine-grid GCI on cumulative cold-face heat using three uniformly refined grids (100/200/400 cells).
- Binary alloy (separate algebraic helper): `T_liquidus = T_m + m*C0`, `T_solidus = T_m + (m/k)*C0`, with `C0` in **wt%**, `m` in **K/wt%** and all temperatures in **K**; equilibrium lever-rule liquid fraction clamped to [0, 1].

## Results

All numbers below are computed locally by `python scripts/run_case.py` from `case.yml`; full tables and the exact command are in `docs/results.md`.

| Metric | Computed | Baseline | Error / status |
|---|---:|---:|---|
| Front at t = 1200 s (400 cells) | 0.062213 m | 0.062211 m (Stefan analytical) | 0.003 % |
| Energy conservation residual | 1.5e-13 (-) | 0 (exact balance) | pass (limit 0.5 %) |
| MMS observed order | 2.007 (-) | >= 2 (-) | pass |
| GCI fine grid (cold-face heat) | 0.0078 % | apparent order 1.550 (-) | reported |
| Synthetic alloy freezing range (C0 = 0.500 wt%) | 195.294 K | lever rule | synthetic inputs |

Grid study (front error vs Stefan): 0.503 % (50 cells), 0.155 % (100), 0.043 % (200), 0.003 % (400). Runtime of the full case: about 3 s on a Windows 11 laptop (Python 3.13, CPython, no NumPy).

## Journal references

- **R16** — Voller, V.R. & Prakash, C. (1987), "A fixed grid numerical modelling methodology for convection-diffusion mushy region phase-change problems", *Int. J. Heat Mass Transfer* 30(8), 1709–1719. [DOI](https://doi.org/10.1016/0017-9310(87)90317-6) — formulation background.
- **R17** — Brent, A.D., Voller, V.R. & Reid, K.J. (1988), "Enthalpy-porosity technique for modeling convection-diffusion phase change", *Numerical Heat Transfer* 13, 297–318. [DOI](https://doi.org/10.1080/10407788808913615) — enthalpy-porosity background (porosity/Darcy term not implemented here).
- **R18** — Voller, V.R., Cross, M. & Markatos, N.C. (1987), "An enthalpy method for convection/diffusion phase change", *Int. J. Numerical Methods in Engineering* 24, 271–284. [DOI](https://doi.org/10.1002/nme.1620240119) — fixed-grid enthalpy method.
- **R19** — Voller, V.R. & Swaminathan, C.R. (1991), "Source-based method for solidification phase change", *Numerical Heat Transfer Part B* 19, 175–189. [DOI](https://doi.org/10.1080/10407799108944962) — cited as background only; source-term linearisation is not implemented.
- **R31** — Crank, J. (1984), *Free and Moving Boundary Problems*, Oxford University Press — analytical Stefan solution used as the verification baseline.
- **GCI** — Celik, I.B., Ghia, U., Roache, P.J., Freitas, C.J., Coleman, H. & Raad, P.E. (2008), "Procedure for Estimation and Reporting of Uncertainty Due to Discretization in CFD Applications", *ASME J. Fluids Eng.* 130(7), 078001. [DOI](https://doi.org/10.1115/1.2960953) — external verification procedure; the GCI values reported here are computed locally with that formula.

## Validation & claims

- **Computed here:** MMS observed order = 2.007 (>= 2 target); Stefan front-position error = 0.003 % (< 1 % target); energy conservation error = 1.5e-13 (< 0.5 % target); GCI = 0.0078 % with apparent order 1.550.
- **External literature, not reproduced here:** the benchmark formulation and analytical solution cited above (formulation/procedure provenance); no plant measurements are quoted as results.
- **Synthetic inputs:** the material constants and the binary-alloy freezing range (195.294 K at C0 = 0.5 wt%) are algebraic results from explicitly declared illustrative inputs and have no experimental status.
- Verification against an analytical/benchmark solution is **not** validation against a plant.

## How to run

From this folder (`solidification/`; a repo-local `.venv` is the supported environment):

```bash
python -m venv .venv
# Windows:
.venv/Scripts/python.exe -m pip install -r requirements.txt
.venv/Scripts/python.exe -m pytest -q
.venv/Scripts/python.exe scripts/run_case.py
# Linux/macOS: replace .venv/Scripts/python.exe with .venv/bin/python
```

The run script regenerates `docs/results.md` and `results.json`. No absolute paths or hidden state are used.

## Limitations

- 1D conduction only. No 2D, no Darcy/momentum source, no convection, no turbulence, no stress and no hot-tearing or porosity criterion. The industrial problem above motivates the case; only shell growth is verified.
- The mushy band is a numerical regularisation of a pure substance. The binary-alloy helper uses constant partition coefficient and synthetic inputs; it is not a CALPHAD/phase-diagram calculation and does not feed the Stefan verification.
- The front estimator is quantised by cell size: on very coarse grids or short times the error can exceed 1 % (e.g. 5.8 % at 40 cells and t = 100 s). The headline error is the one actually computed for the stated grid.
- Exact energy conservation is an algebraic property of the update, not evidence that the physical closure is correct.
- Verification against analytical/benchmark solutions is NOT validation against a plant. No plant data were used.

## Repository layout

- `README.md` — case summary, data policy, method, computed results and limitations.
- `case.yml` — all inputs with explicit units (K, wt%, m, s, J/kg).
- `src/stefan.py` — analytical one-phase Stefan solution.
- `src/alloy.py` — equilibrium binary-alloy lever rule (wt% / K).
- `src/enthalpy.py` — 1D fixed-grid enthalpy solver and energy audit.
- `src/verification.py` — front error, MMS order and GCI metrics.
- `scripts/run_case.py` — reproducible entry point; writes `docs/results.md` and `results.json`.
- `tests/` — 26 pytest cases covering physics, units, conservation and report integrity.
- `docs/results.md` — generated evidence tables; `docs/index.md`, `docs/model_card.md`, `docs/vv_template.md` — documentation and reporting templates.
- the root `.github/workflows/ci.yml` (matrix job `solidification`) — hygiene check, pytest and case reproduction on push/PR.

Only open data and published literature are used. No plant or proprietary data are included. All artefacts are written in English.
