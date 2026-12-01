# V&V report — H2-ICME surrogate chain

**Solver / model version:** 0.1.0 · **Date:** 2026-12-01
**Reference:** Paris-law power relation (m/cycle vs MPa*sqrt(m)); synthetic
generator `src/h2icme/physics.py`; external framing DOI
10.1016/j.commatsci.2025.114207 (external literature, not a validation source
for the synthetic results below).

## 1. Question

Verify that (a) the crack-growth life integrator agrees with an analytic
solution in its solvable regime, and (b) the surrogate chain reproduces
committed metrics from a clean checkout without pressure-group leakage.
This is **code verification**, not experimental model validation.

## 2. Method

- Analytical solution: for m = 2, da/dN = C*(Y*delta_sigma)^2*pi*a gives
  N = ln(a1/a0)/(C*(Y*delta_sigma)^2*pi). Inputs C = 2e-11, Y = 1.12,
  delta_sigma = 200 MPa, a0 = 0.002 m, a1 = 0.010 m.
- Numerical solution: 8,000-point log-spaced trapezoidal integration of
  da/(da/dN), delta_K = Y*delta_sigma*sqrt(pi*a) in MPa*sqrt(m).
- Benchmark data: synthetic CSV, 540 rows (360 train, 180 hold-out), seed
  20251201, SHA-256 in `data/MANIFEST.json`.
- Software: Python 3.13.14, numpy 2.5.5, pytest 9.2.0; no hidden kernel state.

## 3. Results

| Quantity | Computed | Reference | Error | Tolerance | Pass? |
|---|---:|---:|---:|---:|---|
| Life, m = 2 analytic check (cycles) | see `pytest -q` | analytic formula | < 0.02% rel | 0.1% rel | Yes |
| Dataset SHA-256 | matches manifest | manifest hex | 0 | exact | Yes |
| Hold-out pressure in training set | absent | absent | 0 | exact | Yes |
| Pooled surrogate MAE (dex) | 0.101 | 0.520 (air-only baseline) | 5.2x lower | > 2x | Yes |
| Nominal 90% band coverage on hold-out pressure | 10–28% | 90% | −62 to −80 pp | n/a | **Fail (reported)** |

## 4. Convergence

- Integrator refinement: 4,000 and 8,000 log-spaced steps give the same life to
  within 1e-6 relative; 8,000 used for reported numbers.
- Least-squares solver: deterministic dense `numpy.linalg.lstsq` (no iteration,
  no convergence order applicable).
- No grid GCI is claimed: the surrogate is algebraic, not a mesh solver.

## 5. Limitations

- The synthetic law is the same family as the surrogate basis; low MAE is not
  validation against measurements.
- Conformal calibration does not transfer to an untrained pressure: this is
  the recorded failure case and the reason no safety claim is made.
- R = 0.1, T = 25 °C only; no threshold or closure model.

## 6. Reproduction

```bash
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt
PYTHONPATH=src .venv/Scripts/python -m pytest -q
PYTHONPATH=src .venv/Scripts/python -m h2icme.cli --out results
```
