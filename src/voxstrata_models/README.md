# Tissue and perfusion models (TPM)

The cell models which are coupled to perfusion and tissue mechanics. Whole-body and
zonated models are in `deprecated`, what the cell models share is in `common`.

## Simulating a point

A point of a tissue simulation is a `CellModel` of `common.simulation` on the engine
core of sbmlsim (sbmlsim-core): a model which holds a state, set value by value after
a reset as before (a compartment keeps the amounts of its species).

- `CellModel.simulate` is one continuous integration of the core from the state over
  a grid of times, a point which runs on its own.
- `CellModel.step` (and `simulate_steps`) advances the state by one step with the
  stepper of sbmlsim-core and **starts the integrator again at every step**, from the
  state the step before ended in. This is what a coupling (FEBio, Fenics) which
  changes the state between the steps needs; the old path on roadrunner,
  `oneStep(reset=False)`, continued one integration over the steps instead, and a
  coupling which relied on that now gets the restart semantics. A chain of steps
  agrees with one simulation within the tolerance of the integrator times the number
  of restarts, so a coupling runs at the tolerances of a point,
  `POINT_ABSOLUTE_TOLERANCE` (1e-22) and `POINT_RELATIVE_TOLERANCE` (1e-10): at 1e-8
  the error of the exchange rates grows with every restart, at 1e-10 they are 30 to
  60 times more accurate for 10 to 15 % more time (the coupling chain of
  `iri_perfusion`).
- The rates of change `S'` and the elasticities `uec(R, S)` which a coupling exchanges
  are read at the state of a row; at the default relative tolerance of a cell model,
  1e-10, the exchange rates are within about 1e-5 of their scale.

## Conventions of a cell model

The cell models are consistent with each other, so that they compose into a single
model (`voxstrata_models.compose`, see the
[model composition](../../docs/reference/model-composition.md)). An id which occurs in
two models means the same thing, and a composition joins it once.

- Units: time in `min`, substance in `mmole`, volume in `litre`
  (`common.templates`).
- Voxel volume: every active export has `Vvoxel` in litres. Set it before
  initialization to scale phase volumes, solute amounts and extensive rates.
  Concentrations, fractions and rate constants stay intensive. See the
  [voxel-volume convention](../../docs/reference/voxel-volume.md).
- Volumes: `Vext` the plasma or fluid phase, `Vli` the liver or solid phase, `Vmem`
  the plasma membrane. A model with fat calculates
  `Vli := Vli_nofat + Vli_fat` and `f_fat`, its species are in `Vli_nofat`.
- Species: `<x>_ext` in the plasma, `<x>` in the cell, one annotation per substance
  in `common.annotations`.
- Parameters: `{REACTION}_Vmax`, `{REACTION}_Km_<x>`, `{REACTION}_Ki_<x>`,
  `{REACTION}_Ka_<x>`.
- `f_temperature` is the factor of the temperature.
- `necrosis` is a read-only state with a rate rule, the dead fraction of the cells at
  a point, in [0, 1]: smooth and irreversible, it rises with the trigger within
  minutes and stays when the trigger is gone. A trigger which lasts reaches 1, a
  transient trigger leaves a stable value between 0 and 1 (an ischemia of 107 min at
  37 degrees followed by reperfusion leaves `iri_perfusion` at 0.19). The cause
  `necrosis_cause_<package>` is the threshold of the model (`common.cell.above`,
  `common.cell.below`), exactly 0 before the threshold, so that a living cell
  accumulates no necrosis; the trigger `necrosis_trigger` drives the necrosis and is
  the cause in a single model. The rates carry `(1 - necrosis)`, with one exception:
  the `ATPU` of IRI has no factor, so that its ATP drains to 0 after the necrosis.
  A composition joins `necrosis_trigger` onto the combination of the causes of its
  models (`compose.blocks.necrosis_combine`), the cell dies from any of them.
- Coupling with the fat model: compose the model with `fat.droplets_liver` and join
  its `Vli` onto `Vli_nofat` of the droplets, so that its species move onto
  `Vli_nofat` and their concentrations do not depend on the liver fat, see
  `fat/README.md` (`droplets_iri_liver.composition.json`,
  `droplets_spt_liver.composition.json`).
- Adaptors and blocks: a flux or rule between two specific composed models is an
  adaptor of the package, whose placeholders the composition joins with the elements
  of the other models (`fat.models.adaptor_beta_oxidation`,
  `hcc_ged.models.adaptor_identity_transport`); a generic coupling is a block of
  `compose.blocks`, parametrized by the ids it joins.
