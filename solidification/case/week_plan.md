# Four-week execution plan — C03

**Sprint window:** W09, W10, W11, W12 · **Case tag:** `c03`

From `WEEKLY_PLAN.md` §3. The planning repository keeps the full 52-week table.

| Week | Sprint | Concrete deliverable | Refs | Evidence |
|---|---|---|---|---|
| W09 | Mesh + diffusion (Fortran) | Structured 1D/2D grid, ghost cells, FVM diffusion, indexing tests | R16, R20 | A |
| W10 | MMS order-of-accuracy | Manufactured solution test, observed order report (target approx. 2) | R31, R20 | A |
| W11 | Stefan verification | Transient implicit stepping; front position vs analytical Stefan solution, error < 1% | R16, R19 | A |
| W12 | 1D enthalpy–porosity | Latent-heat source + Darcy mushy source, energy conservation < 0.5%, GCI table, `c03` tag | R16, R17, R31 | A |

## Weekly Definition of Done

1 merged PR · green tests · 1 new artefact · 1 README paragraph · 1 sprint note `docs/sprints/wNN.md` · tag `wNN`.

Review weeks W13, W26, W39 and W52 are slip buffers, not feature time. Tag `cNN` only after all six README sections are complete.
