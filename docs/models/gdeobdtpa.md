# Gd-EOB-DTPA

This liver model follows gadoxetate through plasma, hepatocytes and bile.
The [source liver model](https://github.com/matthiaskoenig/pkdb_models/blob/750fbe733f/pkdb_models/models/gdeobdtpa/models/ged_model_liver.py)
provides the transport kinetics. The voxel variant retains secreted
contrast agent in a finite bile volume.

## Compartments and assumptions

| Phase | Volume | Species | Transfer |
| --- | --- | --- | --- |
| Plasma | `Vext` | `ged_ext` | OATP1B1 and OATP1B3 mediate uptake into hepatocytes. |
| Hepatocytes | `Vli` | `ged` | MRP3 returns gadoxetate to plasma. |
| Bile | `Vbi` | `ged_bi` | MRP2 secretes gadoxetate from hepatocytes into bile. |

All three volumes must be positive. The tracer remains chemically
intact. A spatial host supplies blood and bile flow through separate
fields. A closed point has no intestinal drainage.

## What to check

Run a 30-minute pulse starting at 0.1 mM in plasma.

```bash
uv run python -m voxstrata_models.liver.gdeobdtpa.simulations.pulse
```

Sum the three amounts at each time. The total should stay constant even
as the concentrations diverge. Set `f_MRP2` to zero in the pulse
experiment and check that no new tracer enters bile.

## Reproduce the report

[Open the report and SBML](../reports/gdeobdtpa/index.md) or rebuild from
the [model source](https://github.com/matthiaskoenig/voxstrata-models/tree/main/src/voxstrata_models/liver/gdeobdtpa) after [installation](../installation.md).

```bash
uv run python -m voxstrata_models.liver.gdeobdtpa.models.factory
uv run python -m voxstrata_models.reports --models gdeobdtpa --output-dir build/reports
```

See the [model files and equations](https://github.com/matthiaskoenig/voxstrata-models/tree/main/src/voxstrata_models/liver/gdeobdtpa/models/output),
[documentation license](https://github.com/matthiaskoenig/voxstrata-models/blob/main/src/voxstrata_models/liver/gdeobdtpa/models/output/cc-by-sa-4.0.txt)
and [provenance](../development.md#provenance-and-reuse).
