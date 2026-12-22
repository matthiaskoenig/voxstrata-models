# src/voxstrata_models - tissue and perfusion models

Loaded when working under `src/voxstrata_models/`. The conventions of the cell
models are in `src/voxstrata_models/README.md`, the setup and verification commands are in the root `README.md`.

`acetaminophen`, `icg`,
`fat`, `iri`, `spt` and `tumor_growth` are cell models (of the liver) which are
coupled to perfusion and tissue mechanics (FEBio), not PBPK models with studies:
a package has `models/` with a `models/factory.py` (`create_<model>_models`),
which creates the models and a COMBINE archive, and `simulations/` with scripts
which run the models on the engine core of sbmlsim, but no experiments or fits.
What the cell models share is `src/voxstrata_models/common/` (factory, units and
annotations, the cell scaffold, the perfusion and the simulations of a point); combined models are compositions
of `src/voxstrata_models/compose/` (`*.composition.json`, SBML comp assembled and
read and flattened by the `CompDocument` of sbmlsim-core, without libsbml). A point is a `CellModel` of `common/simulation.py`, which
holds a state: a simulation of a point is one continuous integration of the
core from that state (`simulate`), a step of a point which a tissue simulation
couples is one advance of the stepper of sbmlsim-core (`step`, the integrator
starts again, at `POINT_RELATIVE_TOLERANCE`, 1e-10), and the rates of change `S'` and
the elasticities `uec(R, S)` are read at the state of a row; a draw of `distrib`
(the random zonation pattern of spt) is drawn on the host when the model is
reset, since the core draws none. The cell models are consistent with each other so that they
can be consolidated into one model later, the conventions are in
`src/voxstrata_models/README.md` and `tests/models/test_tpm_consistency.py` checks them,
`tests/compose` composes the models; `tests/models/test_tpm_sbml_quality.py` holds the SBML to
the best practices, and the tracked SBML of a tpm model is what its factory
creates (`test_the_tracked_output_is_what_the_factory_writes` of
`tests/models/test_factory.py`, which checks every package). `pkdb/` holds the livers of the PBPK models of pkdb_models as metabolism
models of the composition library (the liver of the PBPK library of pkpdsim out of
the flat body model, `pkdb/body.py`, or the liver submodel of a hand-written model),
imported and kept in line by
`python -m voxstrata_models.pkdb sync` (`docs/reference/pkdb-import.md`): its SBML and
manifest are written by the importer and not edited by hand. The whole-body and zonated models
are in `src/voxstrata_models/deprecated/`, not built and not tested: the whole-body
models will come from `pkdb_models/models`, the zonated ones from the zonated liver
engine of pkpdsim (`pkpdsim.zonation`, pkpdsim #168), on which the one zonated liver
the package still carries, `deprecated/spt`, moves in a later plan; no live model
of the package is a zonated liver. The package is held to the full ruff rule set, ruff
format and ty.
