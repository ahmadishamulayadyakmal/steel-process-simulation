# Documentation index

- `README.md` — case overview, data policy, method, computed results and limitations.
- `case.yml` — all solver/alloy inputs with explicit units (K, wt%, m, s, J/kg).
- `CONTRIBUTING.md` — contribution flow and evidence standard.
- `docs/results.md` — generated evidence: benchmark setup, grid study, Stefan comparison, energy audit, MMS order, GCI and alloy freezing range. Regenerate with `python scripts/run_case.py`.
- `docs/model_card.md` — model card template.
- `docs/vv_template.md` — verification and validation report template; the filled numbers are in `docs/results.md`.
- the root `.github/workflows/ci.yml` (matrix job `solidification`) — automated checks (pytest + case reproduction).

Code: `src/stefan.py` (analytical baseline), `src/alloy.py` (lever rule), `src/enthalpy.py` (1D solver), `src/verification.py` (metrics). Tests live in `tests/`.
