# Avascular HCC under lenvatinib

By default, a spherical tumor seed occupies part of the liver tissue in a 3 mm cube.
Free lenvatinib diffuses inward from all six faces. In each voxel the
sensitive, resistant, dead and background liver fractions evolve over
168 days. There are no vessels, perfusion, advection, drug sinks or
systemic pharmacokinetics.

!!! warning "Illustrative tumor kinetics"

    The lenvatinib response parameters come from a differentiated thyroid
    cancer fit (SELECT). The HCC setting, initial occupancy, diffusivity
    and boundary concentrations are benchmark choices. The results describe
    tissue occupancy, with no calibration to HCC, lesion diameters or oral doses.

## What occupies one tumor voxel?

For pressure-driven drug delivery through the tissue, see the second
[HCC convection example](hcc-convection.md). It includes a diffusion control
with the same supply and washout concentration boundaries.

[![Five volume components as percentages of one central tumor voxel at four bath concentrations](hcc-lenvatinib/composition.svg)](hcc-lenvatinib/composition.svg)

[Open the full-size composition plots](hcc-lenvatinib/composition.svg).

Each panel follows one tumor voxel centered at (1550, 1550, 1550) µm,
one of the eight nearest the center of the cube. The five bands
divide its entire volume, including extracellular fluid. They sum to 100% at each time. The fluid share stays at 20%
because this example fixes porosity. The other four tissue pools compete
for the remaining 80%.

| Component | Initial share of the whole voxel | SBML readout |
| --- | ---: | --- |
| Sensitive tumor | 10.35% | `f_voxel_sensitive` |
| Resistant tumor | 5.65% | `f_voxel_resistant` |
| Dead tumor | 0% | `f_voxel_dead` |
| Background liver | 64% | `f_voxel_liver` |
| Extracellular fluid | 20% | `f_voxel_ext` |

The initial tumor occupies 20% of the **tissue** in each seeded voxel.
It therefore occupies 0.20 × 0.80 = 16% of the **whole voxel**.
As sensitive cells die, the dead tumor band widens. Clearance then
returns space to background liver. At 0 nM, viable tumor instead grows
into the available background.

The [composition registry](../reference/identity-neighborhoods.md) maps both
live tumor cohorts to the `hepatocyte` material phase, with different lenvatinib
responses. Background liver is an unresolved aggregate, rather than a resolved
hepatocyte phase. These components own distinct shares of the voxel; their
identity attributes create no additional volume.

## Tumor burden and composition

[![Viable and total tumor volume and four component fractions over 168 days](hcc-lenvatinib/burden.svg)](hcc-lenvatinib/burden.svg)

[Open the full-size burden and composition plots](hcc-lenvatinib/burden.svg).

The top panels integrate viable and total tumor tissue across the whole
cube. The four lower panels show mean whole-voxel fractions within
the original seed, each on its own scale. The fixed fluid share appears
in the composition plots above. Clearance takes time, so total burden
initially changes more slowly than viable burden. The resistant pool still responds to growth inhibition.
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
The drug concentration is in nM. The other images show whole-voxel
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

## Drug transport and fluid velocity

[![Free drug concentration, signed drug flux and fluid velocity through the center of the cube](hcc-lenvatinib/transport.svg)](hcc-lenvatinib/transport.svg)

[Open the profiles](hcc-lenvatinib/transport.svg) or
[download all four bath profiles](hcc-lenvatinib/transport.csv).

The 4 nM bath drives drug into the cube by diffusion. After 15 minutes,
concentration is highest near the two faces. The signed x component of
drug flux is positive on the left and negative on the right, so both
sides transport drug inward. At the two outer voxel centers the flux is
+0.156 and -0.156 nM µm/s, respectively. **Fluid velocity is zero everywhere** in
this avascular geometry. The profiles run along x at y = z = 1.55 mm.

The native solver averages the two signed face flux densities for each
cell and axis. In this example the flux follows `-phi_ext × D × ∇C`.
The viewer uses mM µm/s. The profile plot and CSV use nM µm/s,
multiplying each native component by 10⁶. The CSV includes all three
components of drug flux and fluid velocity.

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

The native engine sets the SBML compartment `Vvoxel` from the voxel
edge length. A 100 µm cube has volume 10⁻⁹ L or 0.001 mm³. The parameter
`phi_ext` determines both the transport porosity and the fraction
assigned to `Vext`. The volume link called `blood` in the input schema
binds `Vext` to the extracellular fluid. It adds no vessels.

The tissue compartment `Vli` occupies 0.8 × 0.001 = 0.0008 mm³.
Each local tissue volume is its tissue fraction times `Vli`. Dividing
by `Vvoxel` yields its whole-voxel fraction. Summing over the seed gives
an initial viable burden of 552 × 0.16 × 0.001 = 0.08832 mm³. At a fixed
free concentration and porosity, doubling the voxel volume doubles the
physical volumes and volume transfer rates. The fraction trajectories
remain unchanged.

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
and checks the four tissue fractions against the unit interval. The
five whole-voxel fractions are native SBML assignment readouts. The
reader checks each against the tissue states and transport porosity,
and checks their sum against one in every voxel within float32 storage
tolerance. The tests verify conservation of the 27 mm³ voxel budget
(21.6 mm³ tissue and 5.4 mm³ extracellular fluid)
and agreement of untreated burden with the logistic solution to within
a relative tolerance of 10⁻⁶.

On 2026-12-15 all four 168-day cases were rerun with the clean
[simulator revision 2fbd7319](https://github.com/matthiaskoenig/voxstrata/commit/2fbd73195ac8278c5b8df4ee88b6cf520d93a4c0).
All 1,344 saved time-course rows matched this reference within relative
tolerance `1e-10` and absolute tolerance `1e-11`. The
[verification record](hcc-lenvatinib/verification-2fbd7319.json) identifies the
executable's compiled revision. The reruns used the same equations, geometry,
schedules and constant boundary concentrations. The optional neighborhood
signals remain disabled in this reference study.

## Reproduce the study

The reference runs use [Voxstrata commit 02a9fed7](https://github.com/matthiaskoenig/voxstrata/commit/02a9fed7a66951db14d94fb6d25caa827cbe315b) with the `avascular` mesh, `cells.volumes.voxel` link,
`voxel.initial_states`, `voxel.cell_outputs` and `voxel.fluxes` support. The executable must be on the path or supplied with `--binary`.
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
whole-domain volumes. The `center_f_voxel_*` columns give the five component
fractions in the selected voxel. Columns beginning with `f_voxel_` give the
average whole-voxel fractions over the original seed. The four columns
`f_sensitive`, `f_resistant`, `f_dead` and `f_liver` use the tissue volume
as their denominator. `voxel_liters` is the volume of one voxel.

For a sensitivity study use `generate` with `--parameter f_res_tumor=0.75`,
`--diffusivity 50` or `--baths 0 1 4 16`. Parameter IDs and units follow
the [SBML model](hcc-lenvatinib/inputs/hcc_lenvatinib.xml). Repeat
`--parameter` to change several values in one experiment. The initial
occupancy and resistant share are set before seeding, so changing either
updates the initial states as well as the SBML parameters. Set porosity
once using either `--porosity 0.3` or `--parameter phi_ext=0.3`. Both
forms update the fluid share in the transport and SBML models together.

Both the bath and channel generators accept `--radius-um 500` for a sphere
or `--semiaxes-um 1000 500 250 --rotation-deg 0 0 30` for an ellipsoid.
The three lengths are radii along local x, y and z. Rotations follow the
right-hand rule around the fixed x, y and z axes in that order. Omit
`--rotation-deg` to align the axes with the grid. The example preserves
the default geometric volume because the product of the radii is 500³ µm³.
The number of occupied voxels can change with orientation because the
solver tests voxel centres. Tumor fractions can change within the seed.
This model has no invasion into neighbouring voxels.

### Open the native results in Voxstrata

Each `result.zarr` is a complete native `result/5` store. Keep the
directory intact, including `zarr.json`, `fields/`, `properties/`
and all nested chunks.

1. In Chrome or Edge, open the [Voxstrata viewer](https://matthiaskoenig.github.io/voxstrata/viewer/app/index.html?open=1).
2. Choose **Open folder** and select `build/hcc/runs/4nM/result.zarr`,
   the directory containing the root `zarr.json`.
3. In **Variables**, select `cells.f_voxel_sensitive`. Set the time to
   **225 s** and choose **lenvatinib flux** under **Vectors**. Inspect the
   inward arrows in a 2D slice or the instantaneous lines in 3D.
4. Switch to **Fluid velocity**. The zero field has no flow lines.
   Select later times to inspect the five `cells.f_voxel_*` images.

[![Native sensitive-tumor fraction with inward lenvatinib flux in the Voxstrata viewer](hcc-lenvatinib/viewer-flux.png)](hcc-lenvatinib/viewer-flux.png)

This is the native 4 nM result at 225 seconds. The scalar field is the
sensitive-tumor volume divided by the whole voxel volume. Arrow direction
and color show the signed substance flux and its magnitude.

To run the viewer locally, run `npm ci` and then `npm exec vite` from
the Voxstrata repository's `viewer/` directory. Open the local URL
printed by Vite.

To serve the results locally, run the following from the Voxstrata
source repository, substituting the absolute path to the study runs.

```bash
python3 scripts/serve_zarr.py /path/to/build/hcc/runs 8765
```

Paste `http://127.0.0.1:8765/4nM/result.zarr` into **Result URL**
and choose **Open**. Alternatively, append this query to the viewer URL
to select the sensitive fraction and drug flux directly.

```text
?result=http://127.0.0.1:8765/4nM/result.zarr&vars=cells.f_voxel_sensitive&time=225&vectors=flux.lenvatinib
```

The server supports cross-origin requests and byte ranges, including
suffix ranges for the Zarr shard index. A range request must return
HTTP 206 and a `Content-Range` header. The standard `python -m http.server`
does not support this workflow. Stop the local server with Ctrl+C.

### Native inputs

Keep the SBML file, [scene](hcc-lenvatinib/inputs/scene.json) and selected
study in one directory. The four cases are
[0 nM](hcc-lenvatinib/inputs/0nM.study.json),
[0.4 nM](hcc-lenvatinib/inputs/0.4nM.study.json),
[4 nM](hcc-lenvatinib/inputs/4nM.study.json) and
[40 nM](hcc-lenvatinib/inputs/40nM.study.json).
