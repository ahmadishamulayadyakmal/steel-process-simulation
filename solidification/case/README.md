# C03 · Shrinkage and hot tearing in a continuously cast strand — W09–W12

> **Real industrial case dossier.** Copied from the authoritative case card in
> `CASES.md` §4 so this repository stays self-contained after it is pushed to
> GitHub. Planning links: [`CASES.md`](https://github.com/ahmadishamulayadyakmal/metallurgy-project/blob/main/CASES.md) ·
> [`JOURNALS.md`](https://github.com/ahmadishamulayadyakmal/metallurgy-project/blob/main/JOURNALS.md) ·
> [`WEEKLY_PLAN.md`](https://github.com/ahmadishamulayadyakmal/metallurgy-project/blob/main/WEEKLY_PLAN.md).
> **Evidence level: A** · No plant data is held in this repository.

**Repository:** `e03-fortran-solver-core` · **Evidence: A** ·
**References:** R16, R17, R19, R20, R31.

**Industrial problem.** As a steel strand solidifies, the mushy zone resists
feeding; shrinkage porosity and hot tearing appear near the shell. Operators need
a fast, verified model of shell growth and front position, not a black box.

**Why it happens.** Latent-heat release, Darcy drag in the mushy zone, and
convection interact; a fixed-grid method must handle a moving phase boundary.

**Data (open, no plant data).** The Voller & Prakash (1987) fixed-grid
benchmark (R16) — a published numerical benchmark, fully reproducible from the
paper — plus the analytical Stefan solution for a 1D phase-change front. No plant
measurements are needed.

**Tool chain.** Modern Fortran (`fpm`, gfortran) → `libthermo` → enthalpy–porosity
with Darcy source → source-term linearisation (R19) → FVM/SIMPLE discretisation
(R20) → HDF5 output → MMS order-of-accuracy → GCI → Stefan front check.

**What each reference validates.**
- R16 — **main benchmark**: enthalpy–porosity formulation and benchmark fields.
- R17 — continuum model for coupled momentum/heat/species transport.
- R19 — source-based linearisation for iteration stability.
- R20 — FVM and SIMPLE discretisation.
- R31 — MMS/GCI reporting standard.

**Deliverables.** 1D/2D solver, `case.yml`, MMS report, Stefan verification
report, GCI table, `fpm test` suite, module README.

**Validation.** MMS observed order ≥ 2; Stefan front-position error < 1%; energy
conservation < 0.5%; GCI reported with apparent order.

**Acceptance.** All three verification tests pass from one command; solver
limitations (binary alloy, no turbulence, no stress) stated in the README.

## Claim boundary

See [`evidence.md`](evidence.md) for the evidence level and the exact wording
that must be used when quoting literature numbers. All datasets and references
are listed in [`sources.md`](sources.md); the four-week execution plan is in
[`week_plan.md`](week_plan.md).
