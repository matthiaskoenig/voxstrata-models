# Fat and lipid droplets

The fat models track how fatty acid uptake, synthesis, oxidation and
lipoprotein secretion affect hepatic triglyceride storage. Use the
droplet variants to study the distribution of stored lipid.

## Compartments and assumptions

Total liver volume is the sum of nonfat and fat volumes. When composing
droplets with [IRI](iri.md) or [SPT](spt.md), map intracellular solutes to
the nonfat volume. Only the `_fixed` models hold plasma free fatty acids
and insulin at the boundary.

## What to check

Track triglyceride and fat fraction together. Match plasma volume before
comparing coupled and standalone models. For instance, the droplet-SPT
model uses 0.1 L by default and standalone SPT uses 1.5 L. At tissue
point volumes use the [point tolerances](https://github.com/matthiaskoenig/voxstrata-models/blob/main/src/voxstrata_models/liver/fat/README.md#coupling)
to resolve small amounts.

## Reproduce the report

[Open the report and SBML](../reports/fat/index.md) or rebuild from
the [model source](https://github.com/matthiaskoenig/voxstrata-models/tree/main/src/voxstrata_models/liver/fat) after [installation](../installation.md).

```bash
uv run python -m voxstrata_models.liver.fat.models.factory
uv run python -m voxstrata_models.reports --models fat --output-dir build/reports
```

See the [model files and equations](https://github.com/matthiaskoenig/voxstrata-models/tree/main/src/voxstrata_models/liver/fat/models/output),
[documentation license](https://github.com/matthiaskoenig/voxstrata-models/blob/main/src/voxstrata_models/liver/fat/models/output/cc-by-sa-4.0.txt)
and [provenance](../development.md#provenance-and-reuse).
