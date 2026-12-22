# Exclusive HCC states in a voxel

The `hcc_exclusive` model gives every voxel one tissue state. Local SBML
equations integrate potential transition hazards. The Voxstrata browser
engine selects events, updates patch identities and transports drug in
the resulting fluid space. This is an illustrative spatial model. The
kinetic factors come from a thyroid cancer fit and lack HCC patch-scale
calibration.

The [published HCC model](../models/hcc.md) remains the continuous reference.
Its sensitive, resistant and dead fractions describe distinct material in
one voxel. They can coexist. Picking the largest fraction for a color would
hide minorities and leave the underlying equations unchanged. For example,
the default seeded voxel contains 10.348% sensitive tumor and 5.652%
resistant tumor by volume. Its largest component is background liver.
Assigning the largest component to every voxel would erase the tumor.

## Run the model

The [point report](../reports/hcc_exclusive/index.md) includes the
SBML file, integrated hazards at 4 nM and an independent ensemble of
isolated sensitive patches. The ensemble draws continuous waiting times
from the constant SBML rates. It has no division targets or transport.
The SBML run alone holds the site identity fixed.

Generate spatial inputs from the repository root with the following command.

```bash
uv run python -m voxstrata_models.studies.hcc_exclusive build/exclusive
```

This writes `scene.json`, `4nM.study.json`, `hcc_exclusive.xml` and
`composition.json` into a new directory. Use a Voxstrata browser build
with `exclusive/1` support and its `createVoxelSimulation` API. The native
CLI does not run this variant. The default 3 mm cube has 20 sites per
edge, a 60 Pa pressure drop along x, a 4 nM inlet and a drug-free outlet.
The 28-day study records the initial state, six hours and each day.
Use `--n 60` for 50 µm voxels in the 3 mm box (216,000 sites).
The browser supports up to 60 sites per edge; this resolution requires
larger memory budgets and takes longer than the default 20³ grid.
Use `--pressure-drop-pa 0` for equal reservoir pressures. Fluid can
still move as sites clear and refill.

## What is exclusive?

A site represents a **tissue patch**. At the default spacing it spans
150 µm on each side and can contain many biological cells. All tumor
cells within a patch share a phenotype and fate. This approximation
cannot resolve individual cells, within-patch clonal competition or
gradual loss of cells in one patch.

| Site code | Current occupant | Active lenvatinib response | History |
| --- | --- | --- | --- |
| 0 (H) | Viable background liver | Unspecified | No tumor ancestry |
| 1 (S) | Viable HCC | Sensitive | Clone and parent patch |
| 2 (R) | Viable HCC | Resistant | Clone and parent patch |
| 3 (D) | Retained dead tumor material | None | Source phenotype and clone at death |
| 4 (V) | Cleared site available for occupation | None | Prior events remain in the log |

The host supplies an integer `state_code` per site. SBML derives the
indicators `is_liver`, `is_sensitive`, `is_resistant`, `is_dead` and `is_vacant`.
Their sum is one. An HCC site's lineage, current viability and response to
a particular drug answer different questions. A dead site retains provenance
but cannot divide, switch phenotype or respond to the drug.

Use the [phase catalog](phase-keys.md) for material and the
[identity definitions](identity-neighborhoods.md) for annotations. H, S
and R occupy the `hepatocyte` pool in this simplified model. D occupies
`necrotic_material`, which here denotes retained debris without specifying
a death mechanism. V has no cellular occupant.
Interstitial fluid can coexist with any code.
Matrix is a separate physical material with zero volume in this version.
The [continuous reference](../models/hcc.md) treats background liver as an
aggregate. Here a healthy patch occupies the full replaceable volume.

For a fixed grid, require nonnegative physical volumes in every voxel.

```text
Vfluid + Vmatrix + Vlive + Vdebris = Vvoxel
Vlive   = Vpatch * (1[H] + 1[S] + 1[R])
Vdebris = Vpatch * 1[D]
```

The patch capacity `Vpatch = Vli = (1 - phi_ext) * Vvoxel` stays fixed.
Its contents can change. SBML initializes the drug compartment
`Vext = phi_mobile * Vvoxel`, where
`phi_mobile = f_voxel_ext + f_voxel_vacant`. The host updates `Vext`
when the state changes. The readout `Vfluid` is this same compartment
volume. Count the transported drug amount only once. The linked
species `lvn_ext` reads its free concentration. Clearing D to V
raises this fraction from 0.2 to 1 at the default porosity. Occupation
of V returns it to 0.2. No healthy patch appears spontaneously.

The six disjoint readouts in `composition.json` sum to one. The base
fluid and replacement fluid both use `interstitial_fluid`. Exclude
`phi_mobile` and `f_voxel_tissue` from that sum since they overlap
the leaves. The latter is the patch capacity even at V.

With superficial velocity `u`, the solver balances storage and flow
through `d(phi_mobile)/dt + div(u) = 0`. Pressure reservoirs supply or
accept the displaced fluid. A change in cellular occupancy does not
by itself supply replacement fluid or its drug content. Solute storage
uses the mobile volume times concentration. A vacancy retains no
intracellular drug inventory in this passive model.

## From tissue rates to events

The [reference equations](../models/hcc.md#tissue-volume-budget) use free
extracellular concentration `C` in mM and rates per minute. Set
`I = C / (C + IC50_lvn)` and
`r = kg_tumor * (1 - Emax_growth_tumor * I)`. Use positive `IC50_lvn`.
The table gives hazards per eligible patch. Reusing an algebraic
factor from the reference does not establish a measured patch event rate.

| Source and result | Candidate rate per minute | Interpretation and material transfer |
| --- | --- | --- |
| S → D | `kd_tumor * I` | The reference loss per sensitive volume. Transfer the full patch volume from `hepatocyte` to `necrotic_material`. |
| D → V | `k_clear_tumor` | The reference loss per dead volume. Export debris, account for its solutes and admit replacement fluid. |
| R → D | `max(-r, 0)` | The continuous reference returns resistant regression directly to background. Here the same loss rate produces retained dead material that must clear. This is a new biological assumption. |
| S + H/V → S + S | `kg_tumor * w_ij` per target | A viable parent at i places a daughter at j. Inherit clone and response. Supply daughter biomass and route displaced liver or replacement fluid to a named destination. |
| R + H/V → R + R | `max(r, 0) * w_ij` per target | As above, using the parent's drug exposure. At high inhibition this rate vanishes. |
| S → R | `k_resistance_tumor`, default 0 | This optional switch needs separate calibration. The initial resistant fraction `f_res_tumor` supplies no switching rate. |

For instance, 4 nM equals `4e-6` mM, the reference IC50. At this exposure
`I = 0.5`, so S has a kill hazard of about `1.43e-4` per minute.
With killing alone and constant exposure, the probability of death in
one hour is about 0.856%. The fitted Emax exceeds two, so R can regress
at the same exposure. Resistance here is a relative response.

Use the six face neighbors for division. For equal cubic sites, take
`w_ij = 1/6` for each accessible H or V neighbor and zero for other sites,
ineligible and missing neighbors. Keep the denominator six even where
few neighbors are eligible. This makes the total birth hazard decrease
when space runs out. In a well-mixed interior, the expected accessible
share approximates the background factor in the reference growth law.
At a clonal boundary the two can differ substantially. Multiplying by
the local reference `f_liver` as well would suppress all births from fully
occupied parents.

Healthy patches can become tumor only through successful placement by a
viable neighbor. A V site can be recolonized under the same rule. A
diffusible signal or a radius average alone never places a daughter.
The initial version has no internal barriers. The
[blocked contacts](identity-neighborhoods.md#neighborhood-signals-in-a-study)
option belongs to continuous studies and cannot be combined with `exclusive/1`.

Division adds live volume from an implicit external supply. The host
accounts for new biomass, displaced healthy tissue and exported debris
as volumes. A full metabolic balance for producing biomass and handling
intracellular solutes would need additional equations.

## Initialization and interpretation

The reference seeds tumor in 20% of the tissue in **every** selected
voxel. With one full patch per site, filling the same sphere or ellipsoid
changes the tumor burden. Choose the initialization goal explicitly.
At 100 µm spacing with 20% fluid and no matrix, each patch occupies
0.0008 mm³. For the continuous reference's 552-site sphere the reference tumor volume
is 0.08832 mm³.

| Initialization goal | Sites inside the seed | Initial tumor volume |
| --- | --- | --- |
| Preserve burden | Fill a smaller centered ellipsoid in normalized radial order. Rounding `552 * f_tumor_initial` gives 110 tumor sites and 442 H, retaining the axis proportions and rotation. | 0.088 mm³, about 0.36% below the reference |
| Preserve dense lesion extent | Fill all 552 sites with tumor. | 0.4416 mm³, five times the reference |

For either mode, round `f_res_tumor` times the tumor count to obtain the
resistant count. The burden-matched example gives 39 R and 71 S. Save
the mode, seed geometry, eligible and occupied counts, realized volume
by phenotype and any rare clones lost to rounding.

In the generated 20³ study, the ellipsoid has semi-axes of 600, 400
and 500 µm, centered at (1500, 1500, 1500) µm and rotated 30° about z.
Of 148 eligible sites, 30 start as tumor, with 19 S and 11 R. The
resulting tumor volume is 0.081 mm³. For the dense alternative use
`--parameter f_tumor_initial=1`, which gives 0.3996 mm³.

Growth of the initial region starts at the eligible site nearest the
center in ellipsoidal coordinates and expands through face neighbors
in increasing normalized radial distance. This keeps both spherical and
stretched starts rounded, with exact rounded patch counts. The resistant
subset expands from the same center, forming a core surrounded by sensitive
tumor. Each connected component of a phenotype defines a clone. Geometry
is independent of the random seed, which defaults to 42 and controls
subsequent stochastic events. Record the seed together with grid and
geometry; compare repeated seeds to assess event variability. Curved
boundaries remain voxelized and become smoother under refinement.
A positive tumor fraction that rounds
to zero sites requires a finer grid or a larger seed. Use exactly zero
for a tumor-free control.

A measured mixture is physical partial volume. A label posterior describes
uncertainty about which identity is present. Sample coherent alternative
initial maps for uncertainty analysis and report ensemble probabilities
separately from material fractions. See [image uncertainty](identity-neighborhoods.md#image-uncertainty-and-partial-volume).

## Execution contract

The generator sets `voxel.exclusive.version` to `exclusive/1`.
The other keys are `seed`, `step_s`, `tumor_fraction`, `resistant_fraction`,
`center_um`, `semiaxes_um` and `rotation_deg`. Angles are right-handed
rotations around fixed x, y and z in order. The two fractions come from
`f_tumor_initial` and `f_res_tumor`. The host owns the site map. Omit
`voxel.initial_states` and `voxel.neighborhoods`. The default event
interval and cell split are 3600 s. Each transport half takes 1800 s.
All outputs lie on interval boundaries.

The SBML assignment rules use the prefix `hazard_` with suffixes
`sensitive_divide`, `sensitive_death`, `sensitive_resistance`,
`resistant_divide`, `resistant_death` and `clear_dead`. Each
`integral_hazard_*` starts at zero and integrates the corresponding
potential hazard over model time in minutes. The continuous reference's
population ODEs are absent, so each transition changes volume only once.

1. Advance fluid and drug by half an interval. Hold the resulting
   concentration while advancing the SBML clocks for the full interval.
   The host converts seconds to model minutes once.
2. Take dimensionless clock increments for each site's current state.
   Multiply the division increment by the eligible face count divided by
   six. Let A be the sum of the applicable increments. For constant rates
   the first-event probability is `1 - exp(-A)`. At zero propose nothing.
   Otherwise draw the fractional waiting time `-log(U) / A` for a uniform
   draw strictly between zero and one. For a wait below one, choose the
   cause in proportion to its increment. Choose a division target uniformly
   among eligible faces.
3. Propose at most one event per source from the frozen map. Process
   proposals by arrival time with source index breaking ties. For a
   contested target only the earliest arrival places a daughter. Discard
   losing proposals without consuming material. New daughters first act
   in the next interval.
4. Update patch volumes and advance the second transport half. Account
   for the change in fluid storage and reconcile drug amounts with the
   resulting flows.

The random stream uses the seed, interval, site and draw purpose.
The first-event formula is exact under constant hazards. The synchronous
scheme approximates the full process by suppressing further events
within an interval. Compare results under interval halving. For a small
reference system, [Gillespie's direct method](https://doi.org/10.1021/j100540a008)
can update propensities after each event under fixed external conditions.

Display categorical states with a discrete palette and nearest-neighbor
sampling. Numeric interpolation between state codes can create spurious
identities. At coarser levels, a block can contain several exclusive
sites. Its state proportions are aggregate statistics. Keep physical
phase fractions, concentration and fluxes separate from those statistics.

## Scaling and acceptance tests

A uniform passive channel can reuse trajectories at the same axial
coordinate with identical initial states. Neighbor histories and random
events break that equivalence. Store independent site state, batch equal
equations and evaluate six-face proposals in parallel. Use compact arrays,
tile halos and one deterministic resolution pass per target. Keep the
one-dimensional drug solve only while sources, storage and transport
coefficients remain uniform across each cross-section. When events cause
local changes in porosity, uptake or permeability, solve transport in
three dimensions and update flow where needed. Remap solute amounts using
the event transfers before dividing by the new mobile volume. Keeping the
old concentration when storage changes would silently add or remove drug.

At fixed material shares, one patch event changes occupied volume by an
amount proportional to the cube of the grid width. A division advances
one grid width. Refining the grid therefore changes the size of fluctuations
and can change front speed even with identical hazards. Reusing the tissue
rate factors is a starting hypothesis for calibration at each patch scale.

For cell-scale noise that persists under transport grid refinement, use
multiple exclusive sites or agents per voxel with fixed physical cell
volumes, interaction distances and event laws. Keep their interaction
graph independent of the transport mesh. Aggregate their volumes into
mixed voxel fractions and conserve amounts during transfer between meshes.

The following checks include targets for future barrier and restart support.

| Test | Acceptance criterion |
| --- | --- |
| Identity and topology | Exactly one code per site. No tumor from an empty seed, no births through a blocked face, no death twice and no division by debris. |
| Constant exposure | With only killing enabled, ensemble survival follows `exp(-kd_tumor * I * t)` for t in minutes. Test clearance separately. At zero drug there is no sensitive killing or resistant regression. |
| Competition | Two parents targeting one site produce one daughter with one parent. Symmetric rates give equal winning frequencies within sampling error. |
| Conservation | Volumes close per site. Amount changes equal boundary and event transfers plus modeled production minus removal. Closed-box inert tracer mass stays constant. |
| Reproducibility | Identical initial maps, accepted events and ancestry for the same seed across thread counts, tile orders and checkpoint restarts under the same numerical settings. |
| Resolution | Compare clone survival, front position in µm and viable and retained volumes in mm³ over event intervals, grid widths and realizations. Report uncertainty and recalibrate when patch scale changes. |

[PhysiCell](https://doi.org/10.1371/journal.pcbi.1005991) separates cell
phenotypes, death and volume changes from extracellular transport and
queues divisions and removals during parallel updates. Its
[BioFVM transport solver](https://doi.org/10.1093/bioinformatics/btv730)
handles diffusible substrates with cell and bulk sources and sinks.
[Morpheus](https://pubmed.ncbi.nlm.nih.gov/24443380/) combines cell-based
models with ODEs and reaction-diffusion systems.
[CompuCell3D](https://pythonscriptingmanual.readthedocs.io/en/stable/sbml_solver.html)
can attach SBML solvers to individual cells. These systems illustrate
ways to couple cells and fields. The one-patch-per-voxel representation,
transfer rules and HCC event rates proposed here need independent validation.
