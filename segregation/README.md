# Centre segregation and inclusion bands in casting (C07)

## Industrial problem

Continuously cast slabs show centre inclusion bands found by ultrasonic testing of rolled plate; a 231 t steel ingot shows positive segregation in the hot top and negative at the bottom. Both cause rejected plate and forgings. Solute rejected at the solidification front, buoyancy-driven flow, and argon-bubble/inclusion capture in the mushy zone are the suspected mechanisms.

**Scope of this repository (important).** This is a *minimal, verifiable slice*: a 2D finite-volume **solute-transport** solver with prescribed flow and a source-term surrogate for solute rejection. It is **not** a multiphase CFD model: there is no momentum/energy solve, no enthalpy–porosity phase change, no inclusion particle tracking, and no plant validation. Literature values quoted below are external context, not reproduced here.

## Data (no plant data)

No plant or proprietary data are held. The verification uses an analytical diffusion eigenmode computed from the heat/mass diffusion equation. The segregation demonstration uses a fully synthetic 0.01 m × 0.01 m liquid pool with a prescribed incompressible velocity field and a Gaussian solute-rejection source; no measured profile is fitted or digitised in this repository. Published centreline C/S profiles and UT maps referenced below remain external literature.

> All reported numbers in this README are computed locally by `python -m src.run_case` and stored as CSV in `benchmarks/`. Numbers attributed to papers are external literature and are not independently reproduced here.

## Tool chain

Python 3.11+, NumPy, pytest. Cell-centred finite volume on a uniform grid: central diffusion, first-order upwind advection, explicit Euler time stepping, zero-flux (Neumann) or Dirichlet boundaries. The prescribed velocity is built from a discrete stream function with zero wall-normal flow and exactly zero cell divergence. See `src/grid.py`, `src/solver.py` and `src/run_case.py`.

## How to run

From a clean checkout, inside this folder (`segregation/`):

```bash
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt
.venv/Scripts/python -m src.run_case    # full grids, ~3 s on a laptop CPU
.venv/Scripts/python -m pytest -q
```

On Linux/macOS use `.venv/bin/python` in place of `.venv/Scripts/python`, or activate the venv and use `python` for every command. The `--smoke` flag (`.venv/Scripts/python -m src.run_case --smoke`) uses smaller grids for CI and writes to `benchmarks/smoke/` so the documented full-grid CSV files are not overwritten. No absolute paths or hidden state are needed; results are deterministic.

## Method and verification

1. **Code verification.** Diffusion on a 1 m × 1 m square, `D = 1 m^2/s`, zero Dirichlet walls, initial field = sin(πx)sin(πy) + 0.5 sin(2πx)sin(πy), integrated to `t = 0.05 s`. Comparison is against the analytical eigenmode decay `exp(-Dπ²[(m/Lx)²+(n/Ly)²]t)`.
2. **Mass conservation.** No-flux boundaries and a divergence-free prescribed velocity. Checked both without a source (total solute must not change) and with a time-decaying Gaussian source (mass increase must equal the integrated source).
3. **Segregation surrogate.** 0.01 m × 0.01 m pool, initial carbon `C0 = 0.50 wt%` (shared with the solidification solver via `common/params.json`), liquid diffusivity `D = 5e-9 m²/s`, peak flow speed `1.0e-5 m/s`, time `600 s`, source peak `2e-4 wt%/s` decaying with `τ = 300 s`. Compared with a diffusion-only baseline under the same source.

## Results (computed locally; see `benchmarks/`)

| Quantity | Value | Baseline / reference | Units |
|---|---|---|---|
| Relative L2 error, diffusion vs analytical, 32² / 64² / 128² | 1.81e-4 / 4.53e-5 / 1.13e-5 | exact analytical solution | dimensionless |
| Observed convergence order (32→64, 64→128) | 2.00, 2.00 | expected 2 (spatial+temporal both O(dx²)) | dimensionless |
| Max cell divergence of prescribed flow | 1.1e-17 | 0 | 1/s |
| Relative mass drift, no source, 64² grid | 0 (machine precision) | 0 | dimensionless |
| Relative source-balance error | 2.0e-15 | 0 | dimensionless |
| Mean carbon after 600 s (both cases) | 0.5127 | initial 0.50 | wt% |
| Centre segregation index, diffusion-only baseline | +0.02622 | 0 = uniform | dimensionless |
| Centre segregation index, with prescribed flow | +0.02543 | baseline +0.02622 | dimensionless |
| Maximum carbon, with flow | 0.5272 | baseline 0.5276 | wt% |

The prescribed circulation **reduces** the centre index by about 3% relative to the diffusion-only baseline because it spreads the centrally injected solute along streamlines. This is a transport effect in the surrogate, not a claim about a real caster.

Full tables: `benchmarks/diffusion_convergence.csv`, `benchmarks/mass_balance.csv`, `benchmarks/segregation_metrics.csv`. V&V detail: `docs/vv_report.md`.

## Journal references

External literature (context only; no numbers from these works are reproduced as local results):

- **R16** ([DOI](https://doi.org/10.1016/0017-9310(87)) — phase-change fixed-grid benchmark.
- **R17** ([DOI](https://doi.org/10.1016/0017-9310(87)) — binary continuum transport formulation.
- **R18** — two-phase macrosegregation model (compound: 2 papers).
- **R20** — FVM/SIMPLE discretisation.
- **R21** — macro-to-microstructure bridge.
- **R31** — V&V, GCI and digitisation reporting.
- **Y2R04** ([DOI](https://doi.org/10.1016/j.powtec.2015.10.025)) — inclusion-cluster motion in a continuous caster.
- **Y2R05** ([DOI](https://doi.org/10.1007/s11837-018-3118-3)) — LES inclusion entrapment; external plant comparison.
- **Y2R06** ([DOI](https://doi.org/10.2355/isijinternational.54.351)) — 231 t ingot measured profiles (external, digitised).
- **Y2R16** ([DOI](https://doi.org/10.3390/met11040654)) — inclusion capture in a slab caster.

## Validation & claims

Verification: analytical diffusion error and observed order are given above; mass balances close to machine precision. **Validation against plant measurements has not been performed.** The positive/negative segregation zones of the 231 t ingot and UT inclusion bands are only quoted as external literature (Y2R06, Y2R05), not reproduced by this solver. No GCI is reported because only an observed order from three uniformly refined grids was computed; see `docs/vv_report.md` for the distinction.

## Limitations

B-level disclaimer: the flow field is prescribed, not solved; the source term is a synthetic surrogate, not a calibrated solidification model; only solute transport is modelled (no energy, momentum, phase change, inclusion capture or 3D effects). The surrogate pool is 1 cm across, not an ingot or caster. Results must not be used for process decisions or as plant validation. A known failure case is any configuration with wall-normal flow or a non-divergence-free prescribed velocity: the no-flux mass-conservation guarantee no longer applies.

## Repository layout

- `README.md` — case summary, data policy, method, results and limitations.
- `CONTRIBUTING.md` — contribution flow and evidence standard.
- `docs/index.md`, `docs/results.md`, `docs/vv_report.md` — documentation and V&V record.
- `docs/model_card.md`, `docs/vv_template.md` — reporting templates.
- `src/` — grid, solver, metrics, analytical solution and reproduction script.
- `tests/` — pytest suite (12 tests).
- `benchmarks/` — CSV results regenerated by `python -m src.run_case`.
- `cases/ingot_2d/case.yml` — machine-readable case parameters.
- the root `.github/workflows/ci.yml` (matrix job `segregation`) — installs requirements, runs pytest and reproduces smoke results.

Only open data and synthetic cases are used. No plant or proprietary data are included. All artefacts are written in English.
