# HCC with pressure-driven convection

This second example transports lenvatinib through extracellular fluid moving
across a 30 × 30 × 30 liver-tissue grid. It uses the same fixed-volume
[HCC model](../models/hcc.md) and central tumor seed as the
[diffusion-only bath example](hcc-lenvatinib.md).

Convection carries solute with bulk fluid. The pressure difference drives
that flow; there are no resolved vessels or transporter-mediated uptake
processes in this example. The drug-response fit is still illustrative for
HCC and comes from the existing thyroid-cancer model.

## A matched transport comparison

The cube is 3 mm on each side, with 100 µm voxels, 20% extracellular fluid
and a central 500 µm-radius seed. Each seeded voxel initially contains 16%
viable tumor by whole-voxel volume. The total initial viable tumor volume
is 0.08832 mm³. Neither tumor cells nor background tissue move with the fluid;
their local fractions change through the existing growth and death equations.

The `x_min` reservoir supplies free lenvatinib at 0, 0.4, 4 or 40 nM.
The `x_max` reservoir is held at zero drug concentration, representing
an ideal drug-free washout reservoir. The four lateral faces are sealed
to fluid and solute. Both study arms use these same concentration conditions.

| Setting | Diffusion control | Diffusion + convection |
| --- | ---: | ---: |
| Pressure at `x_min` | 0 Pa | 60 Pa |
| Pressure at `x_max` | 0 Pa | 0 Pa |
| Isotropic permeability | 0.001 µm² | 0.001 µm² |
| Dynamic viscosity | 0.001 Pa s | 0.001 Pa s |
| Extracellular diffusivity | 100 µm²/s | 100 µm²/s |
| Superficial Darcy velocity | 0 µm/s | 0.02 µm/s |
| Pore velocity | 0 µm/s | 0.1 µm/s |
| Fluid through-flow | 0 µL/min | 0.0108 µL/min |
| Domain Péclet number | 0 | 3 |

These coefficients select an illustrative transport regime. They are
configurable and have not been fitted to liver interstitial measurements.
The pressure drop is the only difference between the paired arms. The
first example instead supplies drug on all six faces and has no washout
reservoir, so its exposure is a different boundary-value problem.

For porosity `phi`, permeability `K`, viscosity `mu` and cube length `L`,
the superficial fluid velocity is `u = K * delta_p / (mu * L)`. The pore
velocity is `v = u / phi`, and `Pe = v * L / D`. With constant coefficients,
the extracellular concentration satisfies

```text
phi * dc/dt = phi * D * d²c/dx² - u * dc/dx
J = u * c - phi * D * dc/dx
```

`J` is the total solute flux density per geometric face area. Advective
outflow uses the concentration in the upstream tissue cell. The zero
concentration at the downstream reservoir also permits diffusive loss;
it does not force the last voxel's concentration to zero. A natural
outflow with no diffusive loss is a different boundary condition.

## Delivery and tumor response

![Early drug penetration and continuum steady profiles](hcc-convection/delivery.svg)

The panels compare 4 nM supply with and without flow. Fluid motion changes
the concentration profile inside the tumor, even though its SBML equations
are identical in both arms. With sustained supply and washout, diffusion
alone approaches a linear concentration profile. Forward convection
maintains a higher concentration deeper into the tissue.

![Paired viable tumor time courses](hcc-convection/burden.svg)

The [time courses](hcc-convection/timecourses.csv) contain all four supply
concentrations in both arms. The [final values](hcc-convection/final.csv)
include viable and total tumor-derived volumes. Resistant growth can
continue at weak exposure; the existing fitted maximum inhibition also
allows regression of that pool at sufficiently high exposure.

| Inlet concentration | Viable volume at day 168, diffusion | Viable volume at day 168, convection |
| ---: | ---: | ---: |
| 0 nM | 0.12733 mm³ | 0.12733 mm³ |
| 0.4 nM | 0.04761 mm³ | 0.04327 mm³ |
| 4 nM | 0.02965 mm³ | 0.02472 mm³ |
| 40 nM | 0.01326 mm³ | 0.01207 mm³ |

At 4 nM supply the final central concentration is 1.933 nM without flow
and 3.179 nM with convection. The viable volume is about 16.6% lower
in the convection arm of this matched comparison. These differences
reflect delivery in the stated reservoir setup and the illustrative fit.

![Relative whole-voxel composition at 4 nM supply](hcc-convection/composition.svg)

These are relative volumes in the central voxel at (1.55, 1.55, 1.55) mm.
They include the fixed extracellular-fluid share and sum to 100%. Sensitive
and resistant cohorts share the `hepatocyte` material phase. Retained dead
material and unresolved background liver own separate volume shares.
Returning capacity to background is the model's occupancy closure; it
does not represent a measured regeneration process.

## Fluid and substance flows

![Pressure, fluid velocity and total drug flux](hcc-convection/flow.svg)

The report uses the native pressure, velocity and total-flux readouts.
The diffusion control has zero fluid velocity and a nonzero solute flux
under sustained supply and washout. The convection arm has equal fluid
inflow and outflow. Its advective and diffusive solute fluxes are combined
in the exported vectors. The [profile data](hcc-convection/profiles.csv)
include the early concentration curves and final flow readouts.

Each case produces a native `result/5` Zarr store. In the
[Voxstrata viewer](https://matthiaskoenig.github.io/voxstrata/viewer/app/index.html?open=1),
open `convection/runs/4nM/result.zarr`. Select `pressure` as the scalar
property and **Fluid velocity** under **Vectors** to inspect fluid motion.
Select `lenvatinib` and **lenvatinib flux** for substance transport, or
`cells.f_voxel_sensitive` for tumor occupancy. The `diffusion` store has
zero fluid velocity but still has diffusive drug transport. Keep each
Zarr directory intact when copying or importing it.

![Native 4 nM result at six hours, with pressure and downstream fluid-velocity arrows](hcc-convection/viewer-fluid.png)

The native viewer shows pressure in Pa and fluid velocity in µm/s at six
hours. A separate [substance-flux view](hcc-convection/viewer-flux.png)
shows the lenvatinib concentration with its total-flux arrows. Extracellular
amounts are labeled from the native field metadata.

The stored superficial velocity is in µm/s. Drug flux is in mM µm/s;
the report multiplies it by `1e6` for nM µm/s. Snapshot vectors describe
the instantaneous face rates at that state. Cumulative balance totals
integrate the rates used by the numerical substeps. `composition.json`
is retained beside each store and the report.

## Numerical checks

The pressure is the exact affine Darcy solution for a homogeneous box
with opposite fixed-pressure faces. The transport solver couples axial
upwind convection and diffusion in one backward-Euler tridiagonal solve.
Sealed transverse diffusion uses independent implicit directional solves.
With transversely uniform concentration, this reduces to the combined
one-dimensional implicit transport step. It continues to support
heterogeneous local concentrations without averaging their planes.

This avoids the axial steady-state bias of splitting advection and
diffusion at the six-hour late transport step. General transverse splitting
and upwind space discretization remain first order. Early output times
resolve penetration: every 225 s for six hours, then every 900 s until
one day, then daily over the 168-day run. Output times also cut the
cell/transport split intervals.

For positive `Pe`, the continuous steady profile is

```text
c(x) / c_in = [1 - exp(-Pe * (1 - x/L))] / [1 - exp(-Pe)]
```

Its zero-flow limit is `1 - x/L`. The report independently solves the
30-cell finite-volume stationary system with half-cell reservoir
distances. It checks final concentrations and constant total flux against
that discrete solution. An 80-mode continuous transient solution supplies
an additional reference at the saved profile times.

The reducer checks pressure, superficial velocity, equal fluid inflow and
outflow, transverse invariance, cumulative solute balance, drug bounds,
the initial seed, its continued confinement and every voxel's volume
budget. It refuses sampled concentration errors above 4% of inlet
concentration. The [provenance and validation record](hcc-convection/provenance.json)
gives per-case errors, sampled profile times, input hashes and engine revision.

The eight reference runs use clean
[simulator revision 0a0729f5](https://github.com/matthiaskoenig/voxstrata/commit/0a0729f5084b2618dfcebe5105fdb8273253659c).
Their largest sampled transient profile discrepancy is 2.072% of the inlet
concentration; the largest cumulative relative solute balance residual
is `9.42e-15`. The reducer also requires identical geometry, SBML, engine,
kinetic parameters, schedules and drug boundaries within each pair, with
only the pressure drop changed.

Native tests cover both flow signs, axis permutations, zero-flow and
pure-upwind limits, spatial refinement, temporal convergence, positivity,
conservation and multiple simultaneous fields. A smaller reaction split
can be selected with `--split-s` for an application-specific convergence
study. No blood supply, vascular remodeling, drug metabolism, cell
invasion or mechanics feedback is added to the HCC equations.

## Reproduce the comparison

Use the channel-enabled native simulator and the spatial dependencies.
Choose a fresh output directory for each experiment.

```bash
study=voxstrata_models.studies.hcc_convection
out=build/hcc-convection
uv run --extra spatial python -m "$study" generate "$out"
uv run --extra spatial python -m "$study" run "$out" --binary /path/to/voxstrata --threads 4
uv run --extra spatial python -m "$study" summarize "$out"
```

The generator writes `diffusion/inputs/` and `convection/inputs/`, each
with four study files, the scene, the existing SBML artifact and its
composition mapping. Results remain under each arm's `runs/` directory.
The combined plots, CSV files and provenance are under `report/`.
Runs preserve a log and executable digest and stop their own solver
process group if interrupted.

For another transport regime use `--pressure-drop 30`, `--permeability 0.002`,
`--viscosity 0.0015` or `--diffusivity 50`. Use `--porosity` once to update
both the transport storage and SBML fluid share. All HCC kinetic parameters
can be replaced with repeated `--parameter SBML_ID=VALUE` arguments, for
example `--parameter f_res_tumor=0.75`. A different treatment requires
the corresponding drug-response model and parameters.
