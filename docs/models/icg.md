# Indocyanine green

The indocyanine green (ICG) liver model follows clearance of a tracer
from plasma through the liver into bile. It includes inhibition of
hepatic uptake by bilirubin.

## Compartments and assumptions

The model distinguishes plasma, liver, bile and a downstream fecal
compartment. Bilirubin is an external input. Compare with
[Gd-EOB-DTPA](gdeobdtpa.md) if the question concerns storage in a closed
bile compartment. The two models have different downstream boundaries.

## What to check

Hold initial plasma ICG and the exchange settings constant while
increasing bilirubin. Compare early plasma disappearance and the
appearance of ICG in bile. Include the downstream compartment and any
body exchange when accounting for the tracer.

## Reproduce the report

[Open the report and SBML](../reports/icg/index.md) or rebuild from
the [model source](https://github.com/matthiaskoenig/voxstrata-models/tree/main/src/voxstrata_models/liver/icg) after [installation](../installation.md).

```bash
uv run python -m voxstrata_models.liver.icg.models.factory
uv run python -m voxstrata_models.reports --models icg --output-dir build/reports
```

See the [model files and equations](https://github.com/matthiaskoenig/voxstrata-models/tree/main/src/voxstrata_models/liver/icg/models/output),
[documentation license](https://github.com/matthiaskoenig/voxstrata-models/blob/main/src/voxstrata_models/liver/icg/models/output/cc-by-sa-4.0.txt)
and [provenance](../development.md#provenance-and-reuse).
