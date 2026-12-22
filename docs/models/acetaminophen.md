# Acetaminophen

The minimal hepatocyte model follows acetaminophen (APAP, paracetamol)
from plasma to the formation and detoxification of its reactive metabolite
NAPQI. Use it to compare cells with different CYP2E1 abundance.

## Compartments and assumptions

APAP exchanges reversibly with plasma. Intracellular APAP and NAPQI use
the nonfat liver volume. CYP2E1 abundance represents a local enzyme level.
A spatial study must specify how that level varies across the lobule.

## What to check

Compare the NAPQI peak and its timing at matched initial plasma APAP
and different CYP2E1 levels. NAPQI exposure alone does not establish
a fraction of dead cells.

The factory writes the equations to
`models/output/apap_liver_minimal_11.md` within the package and includes
them in `acetaminophen_model.omex`.

## Reproduce the report

[Open the report and SBML](../reports/acetaminophen/index.md) or rebuild from
the [model source](https://github.com/matthiaskoenig/voxstrata-models/tree/main/src/voxstrata_models/liver/acetaminophen) after [installation](../installation.md).

```bash
uv run python -m voxstrata_models.liver.acetaminophen.models.factory
uv run python -m voxstrata_models.reports --models acetaminophen --output-dir build/reports
```

See the [model files](https://github.com/matthiaskoenig/voxstrata-models/tree/main/src/voxstrata_models/liver/acetaminophen/models/output),
[documentation license](https://github.com/matthiaskoenig/voxstrata-models/blob/main/src/voxstrata_models/liver/acetaminophen/models/output/cc-by-sa-4.0.txt)
and [provenance](../development.md#provenance-and-reuse).
