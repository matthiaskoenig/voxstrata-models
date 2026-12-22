# Tumor growth

The liver tumor model gives a simple reference trajectory for growth
from a seed. Use it to check a coupling or compare a numerical solution
with the expected logistic behavior.

## Compartments and assumptions

The state `cft` represents a concentration in the fluid compartment.
It grows logistically toward `cft_max`. Converting this concentration
to a tumor volume fraction or a tissue displacement requires a
separate mapping.

## What to check

A zero seed should remain zero. For positive growth and a seed below
the limit, `cft` should increase toward `cft_max` without overshooting.
A run initialized at that limit should stay there.

## Reproduce the report

[Open the report and SBML](../reports/tumor_growth/index.md) or rebuild from
the [model source](https://github.com/matthiaskoenig/voxstrata-models/tree/main/src/voxstrata_models/liver/tumor_growth) after [installation](../installation.md).

```bash
uv run python -m voxstrata_models.liver.tumor_growth.models.factory
uv run python -m voxstrata_models.reports --models tumor_growth --output-dir build/reports
```

See the [model files and equations](https://github.com/matthiaskoenig/voxstrata-models/tree/main/src/voxstrata_models/liver/tumor_growth/models/output),
[documentation license](https://github.com/matthiaskoenig/voxstrata-models/blob/main/src/voxstrata_models/liver/tumor_growth/models/output/cc-by-sa-4.0.txt)
and [provenance](../development.md#provenance-and-reuse).
