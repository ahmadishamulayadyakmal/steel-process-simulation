# Shrinkage and hot tearing in a continuously cast strand (C03)

## Industrial problem

As a steel strand solidifies the mushy zone resists feeding; shrinkage porosity and hot tearing appear near the shell. Operators need a fast, verified model of shell growth and front position.

**Why it happens.** Latent-heat release, Darcy drag in the mushy zone and convection interact; a fixed-grid method must handle a moving phase boundary without losing conservation.

## Data (no plant data)

Open/journal benchmark only: the Voller & Prakash (1987) fixed-grid benchmark (R16), fully reproducible from the published paper, plus the analytical Stefan solution. No plant measurements.

> Only open datasets and published literature are used. No plant or proprietary data are held here; plant numbers quoted from papers are external literature, not independently reproduced results.

## Tool chain

Modern Fortran (`fpm`, gfortran >= 11), `libthermo`, enthalpy–porosity with Darcy source, source-term linearisation, FVM/SIMPLE, HDF5 output, MMS, GCI, Python post-processing.

## Journal references

- **R16** ([DOI](https://doi.org/10.1016/0017-9310(87)) — MAIN BENCHMARK: enthalpy–porosity formulation and benchmark fields.
- **R17** ([DOI](https://doi.org/10.1016/0017-9310(87)) — continuum model for coupled momentum/heat/species transport.
- **R19** — source-based linearisation for iteration stability.
- **R20** — FVM and SIMPLE discretisation.
- **R31** — MMS/GCI reporting standard.

## Deliverables

1D/2D solver, `case.yml`, MMS order-of-accuracy report, Stefan verification report, GCI table, `fpm test` suite, module README, HDF5 output.

## Validation & claims

MMS observed order >= 2; Stefan front-position error < 1%; energy conservation < 0.5%; GCI reported with apparent order.

## Limitations

Binary alloy, no turbulence, no stress. Verification against analytical/benchmark solutions is NOT validation against a plant.

## Repository layout

- `README.md` — case summary, data policy, method, results and limitations.
- `CONTRIBUTING.md` — how to propose changes.
- `docs/index.md` — documentation map.
- `docs/model_card.md` and `docs/vv_template.md` — reporting templates.
- `.github/workflows/ci.yml` — automated checks.

Only open data and published literature are used. No plant or proprietary data
are included. All artefacts are written in English.
