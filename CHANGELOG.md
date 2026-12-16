# Changelog

Per-solver changelogs are in each folder.

## [0.2.0] - 2026-12-16

### Changed

- Repository renamed from `verified-cast-solidification` to `steel-process-simulation`.
- Imported `casting-segregation-cfd` (`segregation/`), `phase-field-grain-growth` (`grain-growth/`), `quench-distortion-optimizer` (`quench/`) and `hydrogen-fatigue-icme` (`hydrogen-fatigue/`) with full history. The former base solver now lives in `solidification/`.
- One root CI workflow with a matrix over the five folders replaces the per-folder workflows.
- D7: carbon content (0.5 wt%) and melting temperature (1811 K) are read from `common/params.json` by `solidification/` and `segregation/`. `segregation/` previously used 0.60 wt%; its benchmark CSVs and README numbers were regenerated with 0.50 wt%.
- D8: `solidification/` title and README state that shrinkage and hot tearing are not modelled.
