# HCC tissue fractions under lenvatinib

This voxel model evolves sensitive tumor, resistant tumor and dead tumor fractions
under extracellular lenvatinib. Healthy liver occupies the remaining tissue volume.
The model is an illustrative HCC example using the existing lenvatinib thyroid-cancer
fit. It has not been calibrated to HCC. All kinetic and initial-composition parameters
can be replaced for later sensitivity analysis and other treatments.

Use the [individual report](../reports/hcc/index.md) for a well-mixed reference run,
or the [30 × 30 × 30 spatial study](../studies/hcc-lenvatinib.md) for diffusive
drug delivery from a constant bath. The
[model source](https://github.com/matthiaskoenig/voxstrata-models/tree/main/src/voxstrata_models/liver/hcc)
documents the fitted parameters, provenance and SBML equations.

The second [pressure-driven convection study](../studies/hcc-convection.md)
compares bulk-fluid delivery with a matched diffusion control between supply
and washout reservoirs. It uses the same SBML model and exports fluid and
total-drug-flux vectors for the viewer.

## Tissue-volume budget

Write the sensitive, resistant and dead fractions as `S`, `R` and `D`, and
the healthy-liver remainder as `L = 1-S-R-D`. These fractions describe the
non-extracellular tissue volume, so `S+R+D+L=1`. The extracellular porosity is
separate. With porosity `phi`, a voxel's physical composition is extracellular
fluid `phi` plus the four tissue fractions multiplied by `1-phi`.

`Vvoxel` is an explicit constant SBML compartment in litres. Its default
`1e-9` L describes a cube with an edge of 100 µm. Initial assignments set
`Vext = phi_ext * Vvoxel` and `Vli = (1-phi_ext) * Vvoxel`.

| Whole-voxel readout | Definition |
| --- | --- |
| `f_voxel_ext` | `Vext / Vvoxel` |
| `f_voxel_sensitive` | `V_sensitive / Vvoxel` |
| `f_voxel_resistant` | `V_resistant / Vvoxel` |
| `f_voxel_dead` | `V_dead / Vvoxel` |
| `f_voxel_liver` | `V_liver / Vvoxel` |

For each tissue phase, `V_phase = Vli * f_phase`. These five whole-voxel
fractions sum to one. The container `Vvoxel` is the denominator and is not
an additional material pool. The [spatial composition plots](../studies/hcc-lenvatinib.md)
include fluid and use these whole-voxel readouts.

For free extracellular drug concentration `C`, define

```text
I = C / (IC50 + C)
r = kg * (1 - Emax * I)
r_positive = max(r, 0)
r_negative = max(-r, 0)
```

The tissue equations are

```text
dS/dt = kg * S * L - kd * I * S
dR/dt = r_positive * R * L - r_negative * R
dD/dt = kd * I * S - k_clear * D
```

Growth consumes the healthy-liver remainder. Dead-tissue clearance and resistant
regression return occupancy to that remainder. This is a fixed-volume competition
closure added to the source equations, rather than a measured liver-regeneration
mechanism. The fitted `Emax` exceeds one, so sufficiently high drug exposure
also causes resistant-tumor regression. Only positive growth is space limited.

The SBML state parameters are `f_sensitive`, `f_resistant` and `f_dead`.
`f_liver`, `f_viable` and `f_tumor` are derived readouts. Viable tumor is `S+R`;
total tumor occupancy includes dead tissue, `S+R+D`. Reports distinguish them.
Fractions change within the seeded voxels. This first study has no cell invasion,
moving boundary, deformation, angiogenesis or drug metabolism.

The [standard phase keys](../reference/phase-keys.md) describe this composition
as follows. These are semantic mappings; the study uses native SBML states and
field links rather than a separate phase-manifest parser.

| Local component | Standard phase key | Distinguishing metadata |
| --- | --- | --- |
| Extracellular fluid | `interstitial_fluid` | Free extracellular lenvatinib storage |
| Sensitive tumor | `hepatocyte` | HCC population, lenvatinib-sensitive response |
| Resistant tumor | `hepatocyte` | HCC population, lenvatinib-resistant response |
| Dead tumor | `necrotic_material` | Retained tumor debris |
| Background-liver remainder | Unresolved aggregate | Background occupancy without a resolved material breakdown |

The packaged `hcc/composition.json` records these bindings and the derived
`tissue`, `tumor_derived` and `viable_tumor` groups. Groups add no volume.
The healthy-liver remainder is an aggregate because the current equations do
not resolve its hepatocytes, matrix or other constituents. It is not a measured
hepatocyte volume. The `necrotic_material` key classifies retained dead material
without asserting that the equations model a specific death mechanism.
See [identity and neighborhoods](../reference/identity-neighborhoods.md) for the
Python API, uncertainty handling and spatial coupling contract.

## Configuring a point simulation

```python
from voxstrata_models.liver.hcc import HCCParameters, run_timecourse

parameters = HCCParameters(f_tumor_initial=0.2)
frame = run_timecourse(4e-6, parameters, voxel_liters=1e-9, days=168, steps=168)
```

Doubling `voxel_liters` doubles all phase volumes and the five `J_*`
volume-transfer readouts in L/min. Drug concentration, the fractions and
their derivatives per minute remain unchanged for the same local exposure.
Increasing a voxel's edge from 100 to 200 µm multiplies its volume by eight.
See the [shared scaling convention](../reference/voxel-volume.md) for the
other model families.

Concentrations are in mM and the model's native time unit is minutes. Here,
`4e-6` mM equals 4 nM. The plotting layer displays days. The native Voxstrata
coupling sets the extracellular and tissue volumes and maps the transported
`lenvatinib` field to the model's `lvn_ext` species. The study guide records its
geometry, time-step verification, fraction checks and reproducible commands.
