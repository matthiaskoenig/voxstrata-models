# Avascular HCC under lenvatinib

A spherical tumor seed occupies part of the liver tissue in a 3 mm cube.
Free lenvatinib diffuses inward from all six faces. In each voxel the
sensitive, resistant, dead and background liver fractions evolve over
168 days. There are no vessels, perfusion, advection, drug sinks or
systemic pharmacokinetics.

!!! warning "Illustrative tumor kinetics"

    The lenvatinib response parameters come from a differentiated thyroid
    cancer fit (SELECT). The HCC setting, initial occupancy, diffusivity
    and boundary concentrations are benchmark choices. The results describe
    tissue occupancy, with no calibration to HCC, lesion diameters or oral doses.

## Tumor burden and phases

[![Viable and total tumor volume and four phase fractions over 168 days](hcc-lenvatinib/burden.svg)](hcc-lenvatinib/burden.svg)

[Open the full-size burden and phase plots](hcc-lenvatinib/burden.svg).

The top panels integrate viable and total tumor tissue across the whole
cube. The four lower panels show mean fractions **within the original
seed**. Each seeded voxel starts with 20% viable tumor and 80% background
liver. The sensitive pool loses tissue to the dead pool under exposure.
Clearance takes time, so total burden initially changes more slowly than
viable burden. The resistant pool still responds to growth inhibition.
The fitted maximum inhibition exceeds one, allowing net regression at
higher concentrations.

| Free bath concentration | Viable volume at day 168 | Total volume at day 168 |
| ---: | ---: | ---: |
| 0 nM | 0.12733 mm³ | 0.12733 mm³ |
| 0.4 nM | 0.04198 mm³ | 0.04322 mm³ |
| 4 nM | 0.02258 mm³ | 0.02287 mm³ |
| 40 nM | 0.01167 mm³ | 0.01194 mm³ |

At 0.4 nM the resistant fraction grows as the sensitive fraction
declines. This produces the shallow upturn in viable volume late in
the simulation. At 4 and 40 nM both viable fractions decline.

## Penetration and local occupancy

[![Free lenvatinib and tumor fractions across the central plane](hcc-lenvatinib/slices.svg)](hcc-lenvatinib/slices.svg)

[Open the full-size spatial slices](hcc-lenvatinib/slices.svg).

The 4 nM bath case is shown at the voxel plane centered at z = 1.55 mm.
The drug concentration is in nM. The other images show dimensionless
fractions, each with its own color scale. The boundary stays fixed while
the interior fills by diffusion. With no local uptake or metabolism, the
interior tends toward the bath concentration. In the 4 nM case the
central voxel reaches 3.992 nM after six hours.

Cells compete locally for space. Positive growth consumes background
liver occupancy. Dead tissue clearance and resistant regression return
space to that background by volume balance. This assumption does not
model hepatocyte regeneration. An initially healthy voxel remains
tumor-free. Changes in burden occur without migration, invasion, a moving
interface or mesh deformation.

## Geometry and units

| Setting | Value |
| --- | --- |
| Grid | 30 × 30 × 30 voxels, each 100 µm on a side |
| Seed | Radius 500 µm, center (1500, 1500, 1500) µm, 552 voxel centers |
| Extracellular fluid | Fixed 20% of each voxel, initially drug-free |
| Tissue | Fixed 80% of each voxel, 21.6 mm³ in total |
| Free drug diffusion coefficient | 100 µm²/s |
| Bath concentrations | 0, 0.4, 4 and 40 nM |
| SBML concentration and time | mM and minutes, with 1 nM = 10⁻⁶ mM |
| Transport and coupling | Native Voxstrata CPU voxel engine, double precision |

The tissue budget per voxel is 0.8 × (0.1 mm)³ = 0.0008 mm³. For each
phase the volume is the sum of its fractions multiplied by this budget.
The initial viable burden is therefore 552 × 0.2 × 0.0008 = 0.08832 mm³.
The volume link called `blood` in the input schema binds `Vext` to the
extracellular fluid. It adds no vessels. `Vli` holds the tissue budget.

Each split step consists of half a transport step, a local SBML update
over the full interval and the other transport half. Requested outputs
end split steps. The first six hours use 225-second split intervals
with 112.5-second transport halves to resolve the incoming drug front.
The rest of the first day uses 15-minute intervals. Thereafter the
maximum interval is six hours and images are saved daily. Each run has
836 split steps and 336 output times. The driver reads the full
resolution images from each native `result/5` store and sums them in
double precision.

### Numerical checks

The cube has a known diffusion solution because all faces have the
same fixed concentration and the drug has no local sinks. At the sampled
voxel center (1550, 1550, 1550) µm the normalized concentration is
`1 - u³`. Here `u` is the one-dimensional concentration deficit at
1550 µm in a 3000 µm interval with zero deficit at both ends. The test
evaluates its first 20 odd sine modes at every positive output time for
all three nonzero baths. The largest absolute difference at this voxel
was **1.186% of the bath concentration**, reached after 26.25 minutes.
For the 4 nM bath this is 0.04743 nM. The test requires the difference
to stay below 1.5% of the bath concentration.

At every output the reader checks the initial seed geometry or its
continued confinement, bounds the drug concentration against the bath
and checks that all four fractions stay in [0, 1] within float32 storage
tolerance. The tests verify conservation of the 21.6 mm³ tissue budget
and agreement of untreated burden with the logistic solution to within
a relative tolerance of 10⁻⁶.

## Reproduce the study

The reference runs use [Voxstrata commit 99f8bb7a](https://github.com/matthiaskoenig/voxstrata/commit/99f8bb7a8d53fb204e3562eaf8fd54a203344ad2) with the `avascular` mesh and `voxel.initial_states`
support. The executable must be on the path or supplied with `--binary`.
Run the following from the model repository, choosing a fresh directory
for each experiment.

```bash
study=voxstrata_models.studies.hcc_lenvatinib
out=build/hcc
uv run --extra spatial python -m "$study" generate "$out"
uv run --extra spatial python -m "$study" run "$out" --threads 4
uv run --extra spatial python -m "$study" summarize "$out"
```

The `inputs/` directory contains the scene, SBML model and one study per
concentration. Each case produces `runs/<concentration>/result.zarr` and
`summary.json`. The `report/` directory contains the figures, the
[time courses](hcc-lenvatinib/timecourses.csv) and
[run provenance and input hashes](hcc-lenvatinib/provenance.json).
In the CSV, `center_nM` samples the central voxel at (1.55, 1.55, 1.55) mm,
`seed_nM` averages over the seed and columns ending in `_mm3` give
whole-domain volumes.

For a sensitivity study use `generate` with `--parameter f_res_tumor=0.75`,
`--diffusivity 50` or `--baths 0 1 4 16`. Parameter IDs and units follow
the [SBML model](hcc-lenvatinib/inputs/hcc_lenvatinib.xml). Repeat
`--parameter` to change several values in one experiment. The initial
occupancy and resistant share are set before seeding, so changing either
updates the initial states as well as the SBML parameters.

### Native inputs

Keep the SBML file, [scene](hcc-lenvatinib/inputs/scene.json) and selected
study in one directory. The four cases are
[0 nM](hcc-lenvatinib/inputs/0nM.study.json),
[0.4 nM](hcc-lenvatinib/inputs/0.4nM.study.json),
[4 nM](hcc-lenvatinib/inputs/4nM.study.json) and
[40 nM](hcc-lenvatinib/inputs/40nM.study.json).
