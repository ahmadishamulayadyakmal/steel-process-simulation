# Changelog

## [0.2.0] — 2026-12-01

- Replaced the placeholder skeleton with a runnable 2D finite-volume solute
  transport solver (central diffusion, first-order upwind advection, explicit
  Euler, no-flux and Dirichlet boundaries) in `src/`.
- Added analytical diffusion verification (observed order 2.00), mass and
  source-balance checks, and a synthetic segregation surrogate with prescribed
  divergence-free flow.
- Added 10 pytest tests, `requirements.txt`, CSV benchmark outputs, completed
  `docs/results.md` and `docs/vv_report.md`, and a CI workflow that installs
  dependencies and runs pytest plus a smoke reproduction.
- Updated `case.yml`, README and CITATION metadata. No plant data used.

## [Unreleased]

Initial import from the workspace restructure.
