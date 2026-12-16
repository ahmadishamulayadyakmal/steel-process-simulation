# Hydrogen-assisted fatigue of API 5L pipelines (C11)

## Industrial problem

Reusing natural-gas pipelines for hydrogen accelerates fatigue crack growth;
operators need an auditable, reproducible assessment chain before repurposing a
line. The specific question addressed here is narrow: **can a small
physics-informed surrogate predict da/dN at a hydrogen pressure it was never
trained on, and how much does that change an estimated crack-growth life?**

**Why it happens.** Hydrogen pressure and stress-intensity factor range
interact; a model fitted only at tested pressures can fail badly at untested
ones. This repository makes that failure mode visible with a grouped
pressure-interpolation test rather than hiding it in a random split.

## Data (no plant data)

**Everything shipped in `data/` is SYNTHETIC and generated with a fixed seed.**
`data/synthetic_hafc.csv` contains 540 rows (API 5L X52/X70/X100; delta_K
10–40 MPa*sqrt(m); R = 0.1; T = 25 °C; log10 scatter sigma = 0.035 dex) created
from a closed-form Paris-plus-hydrogen law in `src/h2icme/physics.py`.
`data/MANIFEST.json` records the SHA-256 of the CSV, the seed (20251201) and the
regeneration command. No plant, proprietary or measured data are included.

The **open dataset** of Aduwenye et al. (D07) is only an external reference for
the industrial problem and the pressure file names; **no values from it were
imported**. Its pressure levels (air, 5.5/5.5/7 MPa, and the high-pressure cases)
inspired the synthetic groups. Reference: `github.com/tRosJan/machine-learning-hydrogen-assisted-fatigue`,
pinned commit `0b431cc6cd39c64a143c8e36604a5010e108f4e9`; DOI in the references
below. Numbers quoted from that paper would be external literature, not
independently reproduced results; none are used as evidence here.

## Tool chain

Deterministic Python chain (no Snakemake/Prefect service required), wired by
`Makefile` and `python -m h2icme.cli`:

1. **Structure leg (P→S):** grade → synthetic yield strength and grain size
   lookup (illustrative descriptors, not measured microstructures).
2. **Performance leg (S→P):** per-grade least-squares surrogate on
   `[1, log10(delta_K), sqrt(p/10), sqrt(p/10)*log10(delta_K)]`, predicting
   log10(da/dN) in dex.
3. **Property/performance check (P→P):** split-conformal half-width calibrated
   on training pressures (nominal 90%), then evaluated on a held-out pressure.
4. **Comparator:** air-only Paris law and a numerical crack-growth life integral.
5. **Provenance:** dataset checksum, seed, library versions and grouped split in
   `results/results.json`; human-readable report in `results/results.md`.

### Reproduce from a clean checkout

```bash
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt   # use .venv/bin/python on Linux/macOS
PYTHONPATH=src .venv/Scripts/python -m pytest -q
PYTHONPATH=src .venv/Scripts/python -m h2icme.cli --out results
```

`make install`, `make test`, `make run` and `make all` wrap the same commands.
To regenerate the dataset and manifest:
`PYTHONPATH=src python -m h2icme.data --out data`.

## Results (computed locally from synthetic data; code verification only)

Grouped split: air + high pressure for training; the intermediate pressure held
out per grade (X52 5.5 MPa, X70 5.5 MPa, X100 7 MPa). 360 train rows, 180
hold-out rows. Errors are MAE in log10(da/dN) in **dex** (1 dex = factor 10 in
da/dN, m/cycle). Baseline = Paris law fitted on air data only and applied to
hydrogen data with no degradation term.

| Grade | Hold-out p (MPa) | Surrogate MAE (dex) | Air-only baseline MAE (dex) | Improvement | 90% band half-width (dex) | Coverage at hold-out p |
|---|---:|---:|---:|---:|---:|---:|
| X52 | 5.5 | 0.096 | 0.505 | 5.3x | 0.070 | 25% |
| X70 | 5.5 | 0.121 | 0.495 | 4.1x | 0.066 | 10% |
| X100 | 7 | 0.085 | 0.561 | 6.6x | 0.065 | 28% |

Pooled: **0.101 dex** (factor 1.26 in da/dN) versus **0.520 dex** for the
air-only baseline — **5.2x lower error**. The surrogate transfers to an untrained
pressure far better than ignoring hydrogen entirely, but see the coverage
failure below.

Life screening (X100, p = 7 MPa, delta_sigma = 200 MPa, Y = 1.12, a0 = 2 mm,
endpoint a = 10.15 mm at delta_K = 40 MPa*sqrt(m); all inputs synthetic):

- Air Paris baseline: **355,546 cycles**
- H2 surrogate: **117,104 cycles** (rate-scaling band 100,836–135,998 cycles from
  the da/dN conformal half-width; not a calibrated interval for life)
- Predicted life reduction in hydrogen: **67.1%**

Full tables and machine-readable values: `results/results.md`,
`results/results.json`. The air and hydrogen curves are integrated with the
same stress range and geometry, so the cycle difference is attributable to the
hydrogen acceleration term in the surrogate.

## Journal references

- **Y2R13** ([DOI](https://doi.org/10.1016/j.commatsci.2025.114207)) — industrial problem, open data/code and external ANN/RF results (external literature; not reproduced here).
- **R01** ([DOI](https://doi.org/10.1126/science.277.5330.1237)) — ICME P–S–P–P framework for the end-to-end chain.
- **R03** ([DOI](https://doi.org/10.1063/1.4946894)) — data-driven fourth-paradigm framing.
- **R31** — V&V reporting and limitation language (report template in `docs/vv_report.md`).
- **D07** ([source](https://github.com/tRosJan/machine-learning-hydrogen-assisted-fatigue)) — public repository URL, licence and pinned commit listed in `data/MANIFEST.json`.

## Validation & claims

- `pytest -q` covers the Paris-law scaling (units m/cycle vs MPa*sqrt(m)), the
  life integral against an analytic m = 2 solution, dataset determinism and
  checksum, leakage-free grouped splitting, surrogate-vs-baseline metrics, and
  CLI reproducibility.
- Claim supported here: **code verification** — the deterministic chain runs
  from a clean checkout, reproduces the committed numbers and beats the
  air-only baseline on a held-out pressure group.
- Claim NOT supported: experimental validation, transfer to real API 5L
  specimens, or any fitness-for-service conclusion.

## Limitations

- The dataset is generated from the same analytic law the surrogate approximates,
  so the low errors are **not** evidence of physical accuracy.
- **Failure case:** the nominal 90% conformal bands, calibrated only at training
  pressures, cover only 10–28% of the held-out-pressure points. Model-form bias
  from pressure interpolation dominates the fitted scatter sigma; use these
  bands only at trained pressures until a pressure-aware calibration is added.
- Only R = 0.1 and T = 25 °C are represented. Crack closure, load-ratio effects,
  temperature, threshold behaviour and microstructure evolution are not modelled.
- `yield_MPa` and `grain_size_um` are illustrative synthetic descriptors, not
  measured heat data; associations in the surrogate are not causal.
- No safety claim beyond the synthetic data range. This is NOT a
  fitness-for-service certificate.

## Repository layout

- `README.md` — problem, method, locally computed results and limits.
- `src/h2icme/` — physics kernels, synthetic data, surrogate, pipeline, CLI.
- `data/` — synthetic CSV plus provenance manifest.
- `results/` — generated `results.json` and `results.md`.
- `tests/` — physics, data-integrity and reproducibility tests.
- `docs/model_card.md`, `docs/vv_report.md` — filled model card and V&V report.
- `Makefile`, `requirements.txt`, `pyproject.toml` — clean-checkout entry points.
- the root `.github/workflows/ci.yml` (matrix job `hydrogen-fatigue`) — installs dependencies and runs pytest plus the CLI.

Only open literature references and synthetic data are used. No plant or
proprietary data are included. All artefacts are written in English.
