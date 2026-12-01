# V&V report — C07 2D solute transport

**Solver / model version:** 0.2.0 · **Date:** 2026-12-01
**Reference:** analytical diffusion eigenmodes derived from
`∂C/∂t = D ∇²C` with zero Dirichlet walls; mass-balance identity
`Δm = ∫∫∫ S dt dA` for no-flux boundaries.

## 1. Question

Code verification: does the finite-volume discretisation reproduce
analytical diffusion decay at second order, and does it conserve solute
exactly when the boundary is impermeable? Model validation against plant
data is **not** claimed.

## 2. Method

- Analytical solution: two sine modes (1,1) and (2,1) on a 1 m square,
  `D = 1 m²/s`, amplitudes 1.0 and 0.5, `t_end = 0.05 s`.
- Grids: 32², 64², 128² uniform cells; `dt = 0.4/(2D/dx² + 2D/dy²)`
  (512, 2048 and 8192 steps respectively).
- Mass test: 64² cells on 0.01 m square, `D = 5e-9 m²/s`,
  `dt = 0.422018 s`, `t_end = 600 s`, prescribed divergence-free
  circulation with peak speed `1.0e-5 m/s`, no-flux walls.
- Python 3.13.14, NumPy 2.5.5, no random numbers.

## 3. Results

| Quantity | Computed | Reference | Error | Tolerance | Pass? |
|---|---|---|---|---|---|
| Rel L2, 32² | 1.8148e-4 | 0 | 1.8148e-4 | < 5e-3 | Yes |
| Rel L2, 64² | 4.5323e-5 | 0 | 4.5323e-5 | < 5e-3 | Yes |
| Rel L2, 128² | 1.1328e-5 | 0 | 1.1328e-5 | < 5e-3 | Yes |
| Mass drift, no source | 0 | 0 | 0 | < 1e-12 rel | Yes |
| Source-balance error | 1.4e-14 rel | 0 | 1.4e-14 | < 1e-10 rel | Yes |
| Max cell divergence | 1.1e-17 1/s | 0 | 1.1e-17 | < 1e-12 1/s | Yes |

## 4. Convergence

- Refinement levels: 32, 64, 128 cells per side.
- Observed order: 2.001 (32→64), 2.000 (64→128). Both spatial error
  (O(dx²)) and temporal error (dt ∝ dx², explicit Euler) scale as O(dx²).
- GCI (fine grid): **not computed** — the customary GCI requires an
  asymptotic-range check with three solutions at a fixed dt ratio; this
  study refines dt together with dx. Only the observed order is reported.
- Asymptotic range: the two observed orders agree to 0.05%, consistent
  with asymptotic behaviour, but this is not a formal GCI claim.

## 5. Limitations

- Comparison is against an analytical diffusion solution only; no
  convection–diffusion benchmark with a known analytical solution was used.
- The prescribed velocity is not obtained from a momentum/energy solve;
  buoyancy, mushy-zone permeability and inclusion capture are absent.
- The rejection source is synthetic and not calibrated against measurements.
- No comparison with plant UT maps or the 231 t ingot profiles was attempted;
  those remain external literature.
- Wall-normal flow or a non-divergence-free prescribed velocity breaks the
  no-flux mass-conservation guarantee.

## 6. Reproduction

```bash
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt
.venv/Scripts/python -m src.run_case
.venv/Scripts/python -m pytest -q        # 12 passed
```

Generated tables: `benchmarks/diffusion_convergence.csv`,
`benchmarks/mass_balance.csv`, `benchmarks/segregation_metrics.csv`.
