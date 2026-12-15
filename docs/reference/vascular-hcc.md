# HCC with fixed vessel-tree perfusion

The `hcc_vascular` model couples the [exclusive HCC patch](exclusive-hcc.md)
to free lenvatinib in porous blood. The local response assumes immediate
exposure at that concentration. There is no uptake, metabolism, protein
binding or exchange delay. Tumor growth and clearance leave blood flow and
drug storage capacity unchanged.

## Volumes and patch states

For a cubic voxel of width `h` in µm, the physical volume in litres is
`Vvoxel = h³ × 10⁻¹⁵`. At 1000 µm this gives 1 µL. Let `t` denote the
fraction outside resolved vessel lumen and `p` the local blood porosity
(`phi_ext`, default 0.2). All readouts use the whole voxel as denominator.

| Material | Fraction | Readout |
| --- | --- | --- |
| Resolved vessel lumen | 1 - t | `f_voxel_lumen` |
| Porous blood | t p | `f_voxel_blood` |
| One patch, selected by state | t (1 - p) | `f_voxel_liver`, `f_voxel_sensitive`, `f_voxel_resistant`, `f_voxel_dead` or `f_voxel_vacant` |

The host supplies `Vblood = t p Vvoxel`, `Vli = t (1 - p) Vvoxel` and
`Vvoxel` in a common volume scale. The phase ratios also work with volumes
normalized to one voxel. In a standalone point simulation, set
`tissue_fraction` to initialize `t` (default 1). Pure lumen requires no
patch simulation. The vessel graph carries its own blood.

The host supplies `state_code` (0 to 4 in table order within the patch).
When debris clears, interstitial fluid fills the vacant volume. The
model tracks this material in `Vinterstitial`. It does not simulate the
source, displacement or transport of that fluid. Clearance cannot dilute
`lvn_ext`, which is a concentration in `Vblood`.

The [point report](../reports/hcc_vascular/index.md) integrates six
potential hazards at 4 nM. The spatial scheduler selects transitions by
state and neighboring contacts. The differentiated thyroid cancer fit
`TUMOR_20261212_054625__c7ce7` (run 0) is illustrative for HCC.

## Generate the chronic and loading studies

Use a fresh destination and the Voxstrata set 10 graph directory.

```bash
uv run python -m voxstrata_models.studies.hcc_vascular build/tree-hcc \
  --vessels ../voxstrata/testdata/studies/vessels/Rectangle_quad_10
```

The two chronic inputs `0nM.study.json` and `4nM.study.json` share the scene,
graphs, SBML, composition and random seed. Both arterial and portal roots
supply the same concentration in each study (4 nM equals 0.000004 mM).
The venous root drains blood at 540.4 Pa. The outer walls are sealed.
Drug starts at zero and moves by advection and diffusion (100 µm²/s).

The 100 × 100 × 20 mm domain uses 1 mm voxels by default. A dense tumor
fills eligible sites in an ellipsoid with semiaxes 10, 8 and 6 mm.
The resistant fraction selects a central core. Adjust placement with
`--center-um` and `--semiaxes-um`. Both runs span 28 days, with half-hour
transport steps and hourly events. Snapshots include baseline, one hour,
six hours and each day. CUDA runs use the native exclusive state and
lineage files. Reconstruct physical fractions from the state and geometry
using the table above.

### Inspect the transport front

Run `4nM-loading.study.json` independently to follow drug arrival from
the arterial and portal trees into the tumor. It starts with zero drug
and holds both inlets at 4 nM for 300 seconds. Compare concentration
maps at 0.5, 1, 2, 5, 10, 30, 60, 120 and 300 seconds against baseline.
Transport advances every 0.25 seconds and patch events every 0.5 seconds.
The chronic studies start from their own zero-drug initial conditions.

## Drive the inlets with daily oral lenvatinib

Supply the flattened whole-body PBPK/PD model to add `pk-daily.study.json`
alongside the constant-inlet studies. The XML is the only input needed
from `pkdb_models`.

```bash
uv run python -m voxstrata_models.studies.hcc_vascular build/tree-pk \
  --vessels ../voxstrata/testdata/studies/vessels/Rectangle_quad_10 \
  --pk-driver ../pkdb_models/pkdb_models/models/lenvatinib/models/output/models/lenvatinib_body_flat.xml \
  --dose-mg 12 --weight-kg 75 --cp-severity 1
```

The example follows the male point simulation in
[Finn2024 used by Fig8Hcc](https://github.com/matthiaskoenig/pkdb_models/blob/606c9f1494a5859bdfe7a4d7717e6603edfd0b25/pkdb_models/models/lenvatinib/experiments/studies/finn2024.py).
It uses the fasted state, advanced cancer (`CA_severity = 1`) and mild
cirrhosis (Child-Pugh A). To select the female body model, pass
`lenvatinib_body_female_flat.xml`. Set weight, dose and cirrhosis
severity independently. This is a simulation scenario.

The initial plasma concentration is zero. At time zero the solver sets
`PODOSE_lvn` to 12 mg, then adds 12 mg every 24 hours through day 27.
The complete ODE state carries forward, including residual drug. The final
day 28 sample precedes any further dosing. The generator verifies the oral
pool increments and continuity of arterial and portal concentrations at
the repeated dose times before keeping one sample per minute.

| Inlet | Unbound driver in mM | Total plasma in mM for comparison |
| --- | --- | --- |
| Arterial `A_root` | `Car_free_lvn` | `[Car_lvn]` |
| Portal `P_root` | `Cpo_free_lvn` | `[Cpo_lvn]` |

Each inlet uses the corresponding unbound plasma output directly.
The SBML already accounts for binding. The transport solver averages
the linearly interpolated input over each 60-second step. The tumor
scheduler retains hourly events and the same illustrative HCC hazard
model. The spatial outlet sends no drug back to the whole-body model.
The whole-body tumor variables do not set voxel identities or hazards.

The `pk/` directory contains the original SBML, `profile.csv` with time
in seconds and all four concentrations, and `driver.json` with the SBML
SHA-256, fit identifiers, solver versions, covariates and oral pool before
and after each dose. The generator records how many negative samples it
sets to zero for solver roundoff within 10⁻¹⁴ mM. It rejects larger
negative concentrations.

### Vary the vessel set and snapshot schedule

`--vessels` selects the graph directory. The generator copies its name
and graphs into the study bundle. For a set covering the same 100 × 100 ×
20 mm box, use `--voxel-um` to change the resolution. At 50 µm the full
grid has 2000 × 2000 × 400 sites. Input generation only writes the scene
description and model files. Check simulation memory and storage capacity
before running a grid of this size.

Add `--output-every-hours 6` to the oral study command for 116 snapshots
over 28 days. This records baseline, 1, 2 and 4 hours and each six-hour
interval through the final time. All snapshot times must coincide with
the patch event clock. Constant-inlet and loading schedules stay unchanged.
