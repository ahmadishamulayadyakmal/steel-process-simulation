# Changelog

## [Unreleased]

### Added

- 1D fixed-grid enthalpy solidification solver with cell-averaged front reconstruction and a domain energy audit (`src/enthalpy.py`).
- Analytical one-phase Stefan solution and binary-alloy lever rule (`src/stefan.py`, `src/alloy.py`).
- Front error, MMS order and GCI metrics (`src/verification.py`) plus a reproducible `scripts/run_case.py` that writes `docs/results.md` and `results.json`.
- 26 pytest tests and a CI workflow that installs dependencies, runs pytest and reproduces the case.
- `case.yml` with all inputs and explicit units (K, wt%, m, s, J/kg).

### Changed

- README, CITATION.cff and docs index now describe the implemented Python verification slice rather than the unimplemented Fortran/fpm/HDF5 plan.
