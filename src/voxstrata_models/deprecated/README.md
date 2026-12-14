# Deprecated models of the tissue and perfusion models

`src/voxstrata_models` holds cell models. What is here is not migrated, not built and
not tested; it keeps passing ty (ruff excludes every folder `deprecated`).

- **Whole-body models** (`icg/model_body.py`, `spt/spt_body.py` with the kidney and
  the intestine): the whole-body models will come from the respective latest models
  of `pkdb_models/models`.
- **Zonated models** (`spt/spt_liver_zonated.py`): they come back on the zonated liver
  engine of pkpdsim (`pkpdsim.zonation`), see
  [pkpdsim #168](https://github.com/matthiaskoenig/pkpdsim/issues/168).

The folder `output` of every package holds the SBML of the state in which the models
were moved here.
