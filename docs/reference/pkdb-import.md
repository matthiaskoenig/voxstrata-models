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
`mmole`, `litre`), with one change: what is outside of the liver is no part
of the tissue. The compartments of the feces (`Vfeces`) and of the intestinal
lumen (`Vlumen`, `Vduodenum`), their species and the reactions with one of
them are removed, and with them what only they use: parameters, rules and
ports. The bile (`Vbi`) stays a phase of the model: what the cell exports
into the bile stays in it, and there is no enterohepatic circulation.

The translation relies on two conventions of the liver models of
pkdb_models, checks them, and does not import a model which breaks one:

- **Through the bile.** The cell exports into the bile, and only the bile
  into the feces or the lumen (`<x>` to `<x>_bi`, then `<x>_bi` to
  `<x>_feces` or `<x>_lumen`). A reaction from the cell straight out of the
  liver would take its elimination out of the cell when it is removed, so
  the importer refuses it: route it through the bile in pkdb_models.
- **Membranes.** Every liver model has the basolateral membrane `Vbaso` and
  the apical membrane `Vapical`, each with an area of 1 m2. No rate depends
  on the area.

A model which still depends on a removed element, e.g. a kept reaction whose
rate names a species of the feces, is not imported either. The importer
reports such a model and keeps its last import. The zonated livers are no
models of a single cell and are not imported.

The importer reads, translates, validates and writes a model with the comp
API of [sbmlsim-core](https://github.com/matthiaskoenig/sbmlsim-core)
(`sbmlsim_core.sbml.CompDocument`), libsbml is not used:
`remove_with_dependents` removes the compartments with what depends on them
and refuses a removal on which a kept element depends. A model is written as
it is read, with its math as the source states it, and in SBML Level 3
Version 2, to which a model of Version 1 is converted.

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
removed. Commit the changes of a synchronization.

`tests/pkdb` tests the translation and the synchronization on small models,
and that every imported model composes. If the checkout of pkdb_models is at
the commit of the manifest, it also checks that the tracked models are what
the importer writes.
