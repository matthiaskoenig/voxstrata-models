# Voxel volume and scaling

Every voxel export uses the constant SBML compartment `Vvoxel` for the
total initial voxel volume in litres. All phases share this volume basis. The container and its constituent
phase volumes represent the same space at different levels. Never add the
container to its phases when calculating a volume budget.

For an edge length `h` in µm, the physical voxel volume is `h³ * 1e-15` L.
A 100 µm cube has volume `1e-9` L. Set the volume before evaluating SBML
initial assignments.

In **Models**, open **Top model > Volume scaling** to see the actual SBML
initial assignments and their compartment sizes. Edit `Vvoxel` in litres on the top model.
For example, the channel uses `Vext = 0.2 litre * (Vvoxel / 1 litre)`.
At 1 nL the plasma occupies 0.2 nL, and at 2 nL it occupies 0.4 nL.

The source components retain their native volumes. After the composition
builder resolves joins and applies phase fractions, `add_voxel_reference`
in `common/voxel.py` adds a single shared `Vvoxel` to the flat SBML. A
derived compartment keeps its own equation. Expanding **Volume scaling**
shows direct initial assignments, including absolute transport capacities.
The full reaction equations remain available in **Equations**.

The editor records the volume in the composition, for example `"Vvoxel": 1e-9`.
Clear the field to restore automatic sizing. An unspecified volume defaults to
one litre when phase fractions establish the reference, or to the sum of
independent reference volumes otherwise. For a standalone liver model,
`compose voxel --volume` and `build_voxel(..., volume=...)` use the same input.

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

The library test checks every reaction at 1 L, 1 nL and 3 nL using the same
local concentrations. It activates normally dormant reactions and requires a
finite, nonzero baseline for each rate. Separate trajectory tests check that
concentrations agree across voxel sizes. Changing the geometry of a spatial study
can change drug penetration and therefore the exposure history.

## Biochemical models

The shared factory adds the voxel reference after composition. Its default
value preserves each model's original fluid, cell and optional bile volumes
and default trajectories. This is the reference size. Set `Vvoxel` to the physical volume at initialization.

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

The glucose model defines the `*_Vmax` capacities of its enzymes per litre
of cytosol. The reaction equations already multiply them by
`scale = f_cyto * Vcyto / (1 litre)`.
The exporter keeps these capacities fixed, including after a join renames
them. Multiplying the capacities by the volume again would scale fluxes
quadratically.

`f_voxel_ext`, `f_voxel_tissue` and, where present, `f_voxel_bile` expose
the corresponding volume ratios. Native models report `Vext` and `Vli`.
Imported PBPK models report `Vpl`, `Vic` (or merged `Vti`) and `Vbile`.
When cells and interstitium have separate volumes, the tissue readout
counts the cells only. The aggregate volume adds no extra phase.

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
Dimensionless readouts are invariant under this normalization.
