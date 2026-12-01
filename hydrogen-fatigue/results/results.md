# Results — H2-ICME surrogate chain

**Evidence level:** synthetic demonstration; code verification only, NOT experimental validation  
**Dataset:** `data/synthetic_hafc.csv` (sha256 `572739dddc871a9b...`), 540 synthetic rows, seed 20251201  
**Split:** group split by hydrogen pressure; intermediate pressure held out per grade — 360 train / 180 hold-out rows.  
**Domain:** delta_K 10–40 MPa*sqrt(m), R = 0.1, T = 25 C, log10 scatter sigma = 0.035 dex.

## Pressure interpolation stress test

Baseline = Paris law fitted on air data only and applied to hydrogen data with no degradation term. Errors are on log10(da/dN) in dex (1 dex = factor 10 in da/dN, m/cycle).

| Grade | Hold-out p (MPa) | Surrogate MAE (dex) | Air-only baseline MAE (dex) | Improvement (x) | 90% band half-width (dex) | Coverage at hold-out p |
|---|---:|---:|---:|---:|---:|---:|
| X52 | 5.5 | 0.096 | 0.505 | 5.3 | 0.070 | 25% |
| X70 | 5.5 | 0.121 | 0.495 | 4.1 | 0.066 | 10% |
| X100 | 7 | 0.085 | 0.561 | 6.6 | 0.065 | 28% |

Pooled: surrogate 0.101 dex vs baseline 0.520 dex (5.2x lower error).

## Life scenario (screening calculation, not fitness-for-service)

- Grade X100, hydrogen pressure 7 MPa, stress range 200 MPa, Y = 1.12, a0 = 2 mm, endpoint a = 10.15 mm (delta_K = 40 MPa*sqrt(m)).
- Air Paris baseline: **355,546 cycles**.
- H2 surrogate: **117,104 cycles** (rate-scaling band 100,836–135,998 cycles obtained by scaling da/dN by 10^(+/- conformal half-width); not a calibrated interval for life).
- Predicted life reduction in hydrogen: **67.1%**.

## Limits

- Synthetic data generated from the same closed-form law used to build the surrogate: these numbers verify the code chain, not physical validity.
- Coverage bands are calibrated at training pressures; coverage at an untrained pressure is reported but not guaranteed.
- No crack-closure, load-ratio, temperature, microstructure-evolution or threshold-stress effect is modelled; no safety claim is made.
