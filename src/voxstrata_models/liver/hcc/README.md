# HCC tissue fractions under lenvatinib

This example tracks sensitive, resistant and dead tumor tissue alongside
background liver at a single point. **The response parameters come from
differentiated thyroid cancer.** The example illustrates tissue competition
in a hepatocellular carcinoma (HCC) setting. It has no HCC calibration and
cannot predict clinical efficacy, lesion diameter or dose.

- [SBML Level 3 Version 2](models/output/hcc_lenvatinib.xml)
- [Parameters, initial assignments and equations](models/output/hcc_lenvatinib.md)

## Run a point experiment

The benchmark starts with 20% viable tumor and 80% background liver. It
holds the free extracellular concentration constant for 168 days.

```python
from dataclasses import replace

from voxstrata_models.liver.hcc import HCCParameters, run_timecourse

p = HCCParameters()
for multiple in (0, 1, 10, 100):
    frame = run_timecourse(multiple * p.IC50_lvn, p)
    print(multiple, frame[["day", "f_viable", "f_dead", "f_liver"]].iloc[-1])

# Vary resistance at the same concentration.
more_resistant = replace(p, f_res_tumor=0.75)
frame = run_timecourse(p.IC50_lvn, more_resistant)
```

The `time` column is in minutes and `day` in days. Concentrations are in
mM. The four exposures correspond to 0, 4, 40 and 400 nM. They are
illustrative free concentrations with no conversion from oral doses.
Run `python -m voxstrata_models.liver.hcc.models.factory` to rebuild the model
and create the local COMBINE archive `models/output/hcc_model.omex`.

## Kinetics and provenance

The [lenvatinib PD equations](https://github.com/matthiaskoenig/pkdb_models/blob/4995cb23c9b4186f326beb2360496903a2459f4f/pkdb_models/models/lenvatinib/models/model_pd.py)
supply the sensitive kill, resistant growth inhibition and dead tissue
clearance terms. The [adopted SELECT fit](https://github.com/matthiaskoenig/pkdb_models/blob/4995cb23c9b4186f326beb2360496903a2459f4f/pkdb_models/models/lenvatinib/models/output/fits/TUMOR_20261212_054625__c7ce7/parameters.json)
`TUMOR_20261212_054625__c7ce7`, run 0, supplies `kg_tumor`, `kd_tumor`,
`k_clear_tumor` (all per minute), `f_res_tumor` and `Emax_growth_tumor`.
The source fixes `IC50_lvn` at 4 nM from the VEGFR2 assay (Matsui2008).
[HCCParameters](parameters.py) stores these values for independent use.
Changing the potency and effect parameters supports sensitivity studies.
A different drug needs its own exposure, pharmacodynamics and species
annotation.

## Voxel volume and tissue occupancy

`Vvoxel` is the total volume in litres. Its default of 10⁻⁹ L corresponds
to a cube with a 100 µm edge. Set `Vvoxel` and the extracellular volume
fraction `phi_ext` before evaluating the SBML initial assignments.
For a fixed porosity strictly between zero and one, the model partitions
the voxel into two constant compartments.

```text
Vext = phi_ext * Vvoxel
Vli  = (1 - phi_ext) * Vvoxel
```

The four tissue fractions sum to one within `Vli`. The five whole-voxel
fractions sum to one within `Vvoxel`. The table gives both denominators
and the physical volumes in litres.

| Phase | Tissue fraction | Volume | Whole-voxel fraction |
| --- | --- | --- | --- |
| Extracellular fluid | Outside tissue | `Vext` | `f_voxel_ext` |
| Sensitive tumor | `f_sensitive` | `V_sensitive` | `f_voxel_sensitive` |
| Resistant tumor | `f_resistant` | `V_resistant` | `f_voxel_resistant` |
| Dead tumor | `f_dead` | `V_dead` | `f_voxel_dead` |
| Background liver | `f_liver` | `V_liver` | `f_voxel_liver` |

For each tissue phase, multiply its tissue fraction by `Vli` to obtain
the phase volume. Dividing each volume by `Vvoxel` gives the corresponding
whole-voxel fraction. At the default 20% porosity, an initial tumor
occupancy of 20% of tissue therefore fills 16% of the voxel. Background
liver fills 64% and extracellular fluid fills 20%.

The five transfer rates `growth_sensitive`, `growth_resistant`,
`regression_resistant`, `kill_sensitive` and `clear_dead` have units of
inverse minutes. Each corresponding `J_` readout multiplies that rate by
`Vli`, giving litres per minute. For example, `J_kill_sensitive` is the
volume transferred from sensitive to dead tumor per minute. At fixed
porosity and free concentration, doubling `voxel_liters` doubles every
phase volume and volume transfer rate while preserving both sets of
fraction trajectories.

```python
from voxstrata_models.liver.hcc import HCCParameters, run_timecourse

p = HCCParameters(phi_ext=0.2)
frame = run_timecourse(p.IC50_lvn, p, voxel_liters=2e-9)
print(frame[["day", "V_sensitive", "J_kill_sensitive", "f_voxel_sensitive"]])
```

## Local volume balance

Let `S`, `R`, `D` denote `f_sensitive`, `f_resistant`, `f_dead`.
The remaining fraction `L = 1 - S - R - D` is `f_liver`. The two summaries
`f_viable = S + R` and `f_tumor = S + R + D` separate viable tissue loss
from delayed clearance of dead tissue.

```text
I = lvn_ext / (lvn_ext + IC50_lvn)
r = kg_tumor * (1 - Emax_growth_tumor * I)
kill = kd_tumor * I * S

dS/dt = kg_tumor * S * L - kill
dR/dt = max(r, 0) * R * L - max(-r, 0) * R
dD/dt = kill - k_clear_tumor * D
```

The source uses relative tumor volumes. Here positive growth consumes
available liver space, approaching the source kinetics at low occupancy.
The fitted maximum inhibition exceeds one, so resistant tissue can regress
even at full occupancy. As in the source, only sensitive kill feeds the
dead pool. Resistant regression and clearance return space directly to
background liver. This bookkeeping assumes no explicit regeneration time.
At zero background, growth stops and the background derivative is
nonnegative. Each tumor phase also has a nonnegative derivative at zero.
Together these properties preserve the unit volume budget.

## Spatial coupling

Set `f_tumor_initial` and `f_res_tumor` before evaluating the initial
assignments. The latter splits the initial tumor into resistant and
sensitive tissue. Dead tissue starts at zero. An unseeded point stays
healthy. The model has no invasion, deformation or cell migration.

Bind the grid volume to `Vvoxel` and match `phi_ext` to the transport
field porosity. The tissue fractions refer to `Vli`. Only free
lenvatinib (`lvn_ext`) is transported in the separate extracellular
fluid volume `Vext`. Its local concentration replaces the source model's
free venous concentration. The tissue equations neither consume drug
nor change fluid capacity. There is no vascular supply or local
metabolism in this example.
