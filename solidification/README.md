# Shrinkage and hot tearing in a continuously cast strand (C03)

> Workspace folder: `e03-fortran-solver-core` · Suggested GitHub repository: `verified-cast-solidification`
> Epic: E03 · Weeks: W09–W12 · Evidence level: **A**
> Master specification: [`CASES.md`](https://github.com/ahmadishamulayadyakmal/metallurgy-project/blob/main/CASES.md) §4 · Download the papers: [`JOURNALS.md`](https://github.com/ahmadishamulayadyakmal/metallurgy-project/blob/main/JOURNALS.md)

## Industrial problem

As a steel strand solidifies the mushy zone resists feeding; shrinkage porosity and hot tearing appear near the shell. Operators need a fast, verified model of shell growth and front position.

**Why it happens.** Latent-heat release, Darcy drag in the mushy zone and convection interact; a fixed-grid method must handle a moving phase boundary without losing conservation.

## Data (no plant data)

Open/journal benchmark only: the Voller & Prakash (1987) fixed-grid benchmark (R16), fully reproducible from the published paper, plus the analytical Stefan solution. No plant measurements. Evidence level A.

> The author cannot supply factory data. This project uses **only open datasets and
> credible peer-reviewed journals**. If this is a B-level case, the case report
> must contain the exact disclaimer from `CASES.md` §1 and must **never** claim
> plant validation.

## Tool chain

Modern Fortran (`fpm`, gfortran >= 11), `libthermo`, enthalpy–porosity with Darcy source, source-term linearisation, FVM/SIMPLE, HDF5 output, MMS, GCI, Python post-processing.

## Journal references

- **R16** — MAIN BENCHMARK: enthalpy–porosity formulation and benchmark fields.
- **R17** — continuum model for coupled momentum/heat/species transport.
- **R19** — source-based linearisation for iteration stability.
- **R20** — FVM and SIMPLE discretisation.
- **R31** — MMS/GCI reporting standard.

Each reference above is listed with its DOI or stable URL, access status and
manual download route in [`JOURNALS.md`](https://github.com/ahmadishamulayadyakmal/metallurgy-project/blob/main/JOURNALS.md) §4, and in the shared
BibTeX library `papers/references.bib`. Do not cite a paper you have not been
able to obtain; if it is inaccessible, record that in `JOURNALS.md` §8.

## Deliverables

1D/2D solver, `case.yml`, MMS order-of-accuracy report, Stefan verification report, GCI table, `fpm test` suite, module README, HDF5 output.

## Validation & claims

MMS observed order >= 2; Stefan front-position error < 1%; energy conservation < 0.5%; GCI reported with apparent order.

## Limitations

Binary alloy, no turbulence, no stress. Verification against analytical/benchmark solutions is NOT validation against a plant.

## Definition of Done

1 merged PR · green tests · 1 new artefact · 1 README paragraph · 1 sprint note
`docs/sprints/wNN.md` · tag `wNN`. Before the case tag `c03` is created,
this README must contain all six sections: Industrial problem, Data (no plant
data), Tool chain, Journal references, Validation & claims, Limitations.

## Repository skeleton

Shared files: `CONTRIBUTING.md` (sprint contract), `.github/` (issue, PR and
CI templates), `docs/sprints/wNN.md`, `docs/vv_template.md` and
`docs/model_card.md`. `CASES.md`, `JOURNALS.md` and `REPOSITORIES.md` are in a
separate planning repository; their links above remain valid after this folder
is pushed as its own repository.

The real industrial case dossier is in `case/`: `README.md` (full case card),
`evidence.md`, `sources.md` and `week_plan.md`.

## Repository status and GitHub Desktop

This folder is already a Git repository on `main`, pushed to GitHub as
`verified-cast-solidification` with an SSH `origin`. In GitHub Desktop, choose **Add local
repository** and select this folder; do not clone into the same path.

```bash
git status --short --branch
git pull --rebase origin main
git push origin main
```

Weekly work follows `CONTRIBUTING.md`: one PR, green tests, one artefact, one
README paragraph, `docs/sprints/wNN.md`, tag `wNN`. Tag `c03` only after
all six README sections are complete.


## Language

All artefacts in this repository are written in **English**.
