# Ischemia-reperfusion injury

The SIMLIVA ischemia-reperfusion injury (IRI) models connect glucose
and oxygen supply to ATP turnover, lactate production, oxidative stress
and cell damage. Use the perfusion variant to interrupt and restore
supply.

## Compartments and assumptions

The liver exchanges substrates and lactate with the extracellular fluid.
Temperature modifies reaction rates. Under necrosis the cell releases
ALT and AST into the fluid, where perfusion can carry them away.
Lactate accumulation alone does not provide a pH calculation.

## What to check

Compare interrupted and continuous perfusion at the same temperature.
Record the ATP minimum, lactate export and reactive oxygen species
during recovery. Check necrosis separately from ATP recovery.

## Reproduce the report

[Open the report and SBML](../reports/iri/index.md) or rebuild from
the [model source](https://github.com/matthiaskoenig/voxstrata-models/tree/main/src/voxstrata_models/liver/iri) after [installation](../installation.md).

```bash
uv run python -m voxstrata_models.liver.iri.models.factory
uv run python -m voxstrata_models.reports --models iri --output-dir build/reports
```

See the [model files and equations](https://github.com/matthiaskoenig/voxstrata-models/tree/main/src/voxstrata_models/liver/iri/models/output),
[documentation license](https://github.com/matthiaskoenig/voxstrata-models/blob/main/src/voxstrata_models/liver/iri/models/output/cc-by-sa-4.0.txt)
and [provenance](../development.md#provenance-and-reuse).
