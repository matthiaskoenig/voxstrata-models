# TODO tissue and perfusion models

Open issues of the cell models. A fixed item is deleted. The open issues of the whole-body and zonated
models are in `deprecated/TODO.md`, the ones of the fat models also in `fat/TODO.md`.

## Shared

- [ ] libsbml cannot infer the units of `uniform(...)`; the spt liver multiplies it by
  `1 dimensionless` (`1 dimensionless * uniform(...)` still fails). Keep the workaround or fix libsbml.
- [ ] The tpm models are not isolated, unlike the models of `pkdb_models/models` and
  `pkdb_models/misc`: they import `voxstrata_models.common` and `fat` imports `voxstrata_models.iri`.
  A change below `src/voxstrata_models` selects all tpm models (`.github/scripts/changed-models.sh`).

## acetaminophen

- [ ] Check whether the coupling needs tangents of the internal species, only the import has one.

## fat

- [ ] `tgd` is a species and the target of an assignment rule.
- [ ] The capacity term of `TGDSYN_v{k}{k+1}` is commented out.
