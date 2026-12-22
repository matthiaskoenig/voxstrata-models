# SPT

The SPT model is a minimal example of enzyme-dependent conversion of
substrate S into product P and toxic product T. It supports experiments
with different local enzyme levels along a liver lobule.

## Compartments and assumptions

S enters the hepatocyte from plasma, P returns to plasma and T is
detoxified inside the cell. The full model uses SBML composition and
distributions. The `spt_liver_cell` variant omits ports and sets
`protein_random` to 0.5. Pattern 7 lets either variant use an external
enzyme level `protein_ext` between 0 and 1.

## What to check

Set the same external protein level in both variants before comparing
conversion rates. Keep body exchange disabled (`f_tpm = 0`) when a
spatial host already supplies transport. Compare substrate depletion,
product export and intracellular T. The
[zonation data](https://github.com/matthiaskoenig/voxstrata-models/tree/main/src/voxstrata_models/liver/spt/data)
describe the measured CYP2E1 profile used for pattern 6.

## Reproduce the report

[Open the report and SBML](../reports/spt/index.md) or rebuild from
the [model source](https://github.com/matthiaskoenig/voxstrata-models/tree/main/src/voxstrata_models/liver/spt) after [installation](../installation.md).

```bash
uv run python -m voxstrata_models.liver.spt.models.factory
uv run python -m voxstrata_models.reports --models spt --output-dir build/reports
```

See the [model files and equations](https://github.com/matthiaskoenig/voxstrata-models/tree/main/src/voxstrata_models/liver/spt/models/output),
[documentation license](https://github.com/matthiaskoenig/voxstrata-models/blob/main/src/voxstrata_models/liver/spt/models/output/cc-by-4.0.txt)
and [provenance](../development.md#provenance-and-reuse).
