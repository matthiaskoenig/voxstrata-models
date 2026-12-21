# Liver models of pkdb_models

A PBPK model of pkdb_models
has a liver submodel with the metabolism and the transporters of its
substances, `<model>_liver.xml`. `voxstrata_models.pkdb` imports every liver
submodel as a metabolism model of the tissue. The imported models are tracked
in `src/voxstrata_models/pkdb/models` and are models of the
[composition library](model-composition.md), `pkdb.<model>`: the editor lists
them under metabolism, with their information and equations.

## Translation

A liver submodel is taken as it is, in the units of the package (`min`,
`mmole`, `litre`), with two changes:

- **No feces.** The compartment `Vfeces`, its species and the reactions with
  one of them are removed, and with them what only they use: parameters,
  rules and ports. The bile (`Vbi`) stays a phase of the model, what reaches
  it stays in it.
- **Membrane areas.** A liver submodel leaves the area of its membranes open,
  the PBPK model sets it. A membrane without an area gets 1 m2, as `Vmem` of
  the cell models, so that the model simulates on its own. No rate depends on
  the area.

A model which still depends on the feces after the removal, e.g. a kept
reaction whose rate names a species of the feces, is not imported: the
importer reports it and keeps its last import. The zonated livers are no
models of a single cell and are not imported.

The reactions into the feces of some models take their substrate from the
cell and not from the bile. Their removal takes this elimination out of the
tissue model, the manifest lists them as `clearance`:

| Model | Removed reactions | From the cell |
| --- | --- | --- |
| `aliskiren_liver` | `ALM` | `ALM` |
| `atorvastatin_liver` | `atoBEX`, `Hyd2AtoAcidBEX`, `Hyd4AtoAcidBEX` | all |
| `diazepam_liver` | `OXAZGLUBI` | `OXAZGLUBI` |
| `edoxaban_liver` | `EDOEXBI` | `EDOEXBI` |
| `ee_lng_liver` | `EEMBEX`, `LNGMBEX` | all |
| `icg_liver` | `ICGLI2BI` | none, from the bile |

## Synchronization

pkdb_models is used from a checkout. The importer reads it from `--source`,
from the environment variable `PKDB_MODELS`, or from `../pkdb_models` next to
this repository:

```bash
uv run python -m voxstrata_models.pkdb sync            # write what is new or changed, remove what is gone
uv run python -m voxstrata_models.pkdb sync --check    # report the changes, write nothing; exit code 1 if there are any
uv run python -m voxstrata_models.pkdb sync --models icg_liver,caffeine_liver
uv run python -m voxstrata_models.pkdb list            # the imported models and what they lost
```

A synchronization is repeatable: a second run changes nothing. It writes
`<model>.xml` and `manifest.json`, which holds the commit of pkdb_models and,
for every model, the path and the hash of its source, what the translation
removed and the membranes it sized. Commit the changes of a synchronization.

`tests/pkdb` tests the translation and the synchronization on small models,
and that every imported model composes. If the checkout of pkdb_models is at
the commit of the manifest, it also checks that the tracked models are what
the importer writes.
