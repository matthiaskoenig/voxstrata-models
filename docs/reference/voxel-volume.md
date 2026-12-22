# Voxel volume and scaling

Every active exported SBML model declares a constant `Vvoxel` compartment in
litres. It supplies the common volume basis. The container and its constituent
phase volumes represent the same space at different levels. Never add the
container to its phases when calculating a volume budget.

For an edge length `h` in µm, the physical voxel volume is `h³ * 1e-15` L.
A 100 µm cube has volume `1e-9` L. Voxel size is an initialization input;
set it before evaluating SBML initial assignments.

## Scaling quantities

With the same composition and local exposure, changing `Vvoxel` by a factor
`a` has the following effect:

| Quantity | Scaling |
| --- | --- |
| Phase volume, solute amount | Multiply by `a` |
| Biochemical reaction rate in mmol/min | Multiply by `a` |
| Phase volume-transfer rate in L/min | Multiply by `a` |
| Flow or extensive boundary rate initialized from its reference input | Multiply by `a` |
| Concentration, volume fraction, rate constant | Unchanged |
| Fraction derivative in 1/min | Unchanged |

Tests compare trajectories at different voxel volumes. These local-model tests
use identical concentration histories. Changing the geometry of a spatial study
can change drug penetration and therefore the exposure history.

## HCC composition

The continuous HCC model sets `Vext = phi_ext * Vvoxel` and
`Vli = (1-phi_ext) * Vvoxel`. The original `f_sensitive`, `f_resistant`,
`f_dead` and `f_liver` states use `Vli` as denominator. The additional
`f_voxel_*` readouts use `Vvoxel` and include extracellular fluid. Their
five disjoint leaves sum to one.

`V_sensitive`, `V_resistant`, `V_dead` and `V_liver` give absolute tissue
phase volumes. `J_growth_sensitive`, `J_growth_resistant`,
`J_regression_resistant`, `J_kill_sensitive` and `J_clear_dead` give volume
transfer rates in L/min. Fraction derivatives retain their per-minute units.

```python
from voxstrata_models.liver.hcc import run_timecourse

small = run_timecourse(4e-6, voxel_liters=1e-9)
large = run_timecourse(4e-6, voxel_liters=8e-9)
```

The runs have identical concentrations and fraction trajectories. The second
has eight times the phase volumes and volume-transfer rates.

In the [exclusive HCC model](exclusive-hcc.md), `Vli` is the capacity of
the patch. A cleared site contains fluid in that space. The actual drug
compartment is `Vext = (f_voxel_ext + f_voxel_vacant) * Vvoxel`. Adding
`Vli` to `Vext` would double-count the replacement fluid in cleared sites.
Use the six material leaves in that model's `composition.json` for the
physical volume budget.

## Legacy biochemical models

The shared factory adds the voxel reference after composition. Its default
value preserves each model's original fluid, cell and optional bile volumes
and default trajectories. This is a reference size, rather than a prescribed
physical voxel. Set `Vvoxel` to the physical volume at initialization.

Initial assignments scale fixed volume compartments and extensive inputs from
this reference. Original flow-input IDs remain writable absolute inputs for
coupling. Their additional `*_ref` parameters hold reference-size values.
Auxiliary inflow and collection compartments scale with the model but do not
count as material occupying the voxel.

The liver of the PBPK library, as the [import](pkdb-import.md) of the liver
models of pkdb_models writes it, has other volumes: plasma `Vpl`,
erythrocytes `Vbc`, interstitium `Vis`, cells `Vic`, merged tissue `Vti`,
flow limited organ `Vor` and bile `Vbile`. Its reference is the sum of those
which are constants. A constant parameter which is a volume scales like a
compartment. A volume or a rate which an initial assignment calculates is
not scaled: it follows what it is calculated from, as the liver volume `Vli`
follows the cells.

`f_voxel_ext`, `f_voxel_tissue` and, where present, `f_voxel_bile` expose
the corresponding ratios of the volumes `Vext`, `Vli` and `Vbi`. Tissue is an aggregate in these legacy models,
rather than an extra leaf beside its resolved constituents.

```python
from voxstrata_models.common.simulation import load_model

model = load_model(path_to_sbml)
model.reset({"Vvoxel": 1e-9, "[S_ext]": 0.1})
```

Reset evaluates size inputs before initial assignments and applies explicit
concentration overrides afterwards. Directly changing `Vvoxel` in an ongoing
trajectory is refused. Changing geometry during a run would need displacement
and solute-conservation laws. The older `point_volumes` helper still returns
absolute fluid and tissue overrides for legacy callers.

Growing lipid in the legacy fat models can increase occupied volume beyond
their fixed reference. Scaling preserves that behavior. A ratio above one
marks departure from a fixed-voxel budget. Those models need displacement or
volume competition before use as saturated, fixed-volume spatial mixtures.
Their ratios are not renormalized.

## Native spatial coupling

The native engine evaluates the local model at normalized voxel volume one
and converts extensive quantities to physical units using the geometric volume.
Dimensionless readouts are invariant under this normalization. The HCC study
binds `cells.volumes.voxel` to `Vvoxel` and keeps `phi_ext` consistent with the
field's porosity. Native output images include the derived whole-voxel fractions.
