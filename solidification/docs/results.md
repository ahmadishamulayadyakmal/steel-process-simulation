# C03 computed results

All numbers below were **computed locally** by `python scripts/run_case.py` from `case.yml`. Temperature is in kelvin (K), composition in weight percent (wt%), length in metres (m), time in seconds (s). No plant data and no external numeric tables are used.

## Benchmark setup

| Quantity | Value | Unit |
|---|---:|---|
| Melting temperature T_m | 1811.0 | K |
| Cold-face temperature T_s | 1700.0 | K |
| Density rho | 7000 | kg/m^3 |
| Specific heat cp | 700 | J/(kg K) |
| Conductivity k | 30.0 | W/(m K) |
| Latent heat L | 270000 | J/kg |
| Numerical mushy width | 0.10 | K |
| Diffusivity alpha = k/(rho cp) | 6.122449e-06 | m^2/s |
| Stefan number Ste = cp(T_m-T_s)/L | 0.287778 | - |
| Stefan root lambda | 0.36289669 | - |
| Domain length | 0.500 | m |
| Final time | 1200 | s |
| Analytical front s(t_end) | 0.062211 | m |

## Grid results and front-position verification

| Cells | dx (m) | dt (s) | Steps | Front (m) | Error vs Stefan (%) | Conservation error (-) |
|---:|---:|---:|---:|---:|---:|---:|
| 50 | 0.010000 | 4.08163 | 294 | 0.061898 | 0.503 | 4.450e-16 |
| 100 | 0.005000 | 1.02041 | 1176 | 0.062115 | 0.155 | 4.113e-15 |
| 200 | 0.002500 | 0.25516 | 4703 | 0.062238 | 0.043 | 2.689e-14 |
| 400 | 0.001250 | 0.06380 | 18809 | 0.062213 | 0.003 | 1.504e-13 |

Baseline: the analytical Stefan front s(t) = 2*lambda*sqrt(alpha*t) = 0.062211 m at t = 1200 s.

## Energy conservation

For the finest grid the domain enthalpy loss is 134123204.450419 J/m^2; boundary heat removed is 134123204.450049 J/m^2 and heat added is -0.000389 J/m^2. The residual is -2.018e-05 J/m^2, i.e. a relative error of 1.504e-13 against an exact-conservation baseline of 0.

## Grid convergence (GCI)

Quantity: cumulative heat removed at the cold face (J/m^2) on the three finest grids (100, 200, 400 cells). This global integral is smooth under grid refinement, unlike the quantised front estimate.

Apparent order p = 1.550 (-); fine-grid GCI = 0.0078 %; Richardson-extrapolated value = 134131581.182 J/m^2.

## Manufactured-solution check of the diffusion operator

u(x) = sin(pi*x/L), u'' = -(pi/L)^2*u. L2 residuals on grids [40, 80, 160] are [0.00363238, 0.00090247, 0.00022492]; observed orders [2.009, 2.004], mean 2.007 (target >= 2).

## Binary-alloy freezing range (synthetic inputs)

Alloy: synthetic Fe-C-like binary alloy (illustrative, not plant data). C0 = 0.500 wt%, m_L = -80.0 K/wt%, k = 0.170, T_m = 1811.0 K.

T_liquidus = 1771.000 K, T_solidus = 1575.706 K, freezing range = 195.294 K. These are algebraic lever-rule results from synthetic inputs, not measured alloy data.

## Headline metrics vs baseline

| Metric | Computed | Baseline | Error / status |
|---|---:|---:|---|
| Front at 1200 s (finest grid) | 0.062213 m | 0.062211 m (Stefan) | 0.003 % |
| Energy conservation | 1.504e-13 - | 0 (exact) | pass |
| MMS observed order | 2.007 - | >= 2 - | pass |
| GCI fine grid | 0.008 % | reported | apparent order 1.550 |
| Freezing range | 195.294 K | lever rule | synthetic inputs |
