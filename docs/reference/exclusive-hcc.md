# Exclusive HCC states in a voxel

**Design proposal.** For a first spatial experiment, give each voxel one
categorical tissue state. Keep fluid, cells, debris and matrix as physical
volumes. Use local SBML equations for continuous processes and a separate
event scheduler for changes in identity and occupation.

The [published HCC model](../models/hcc.md) remains the continuous reference.
Its sensitive, resistant and dead fractions describe distinct material in
one voxel. They can coexist. Picking the largest fraction for a color would
hide minorities and leave the underlying equations unchanged. For example,
the default seeded voxel contains 10.348% sensitive tumor and 5.652%
resistant tumor by volume. Its largest component is background liver.
Assigning the largest component to every voxel would erase the tumor.

## What is exclusive?

A site on the proposed lattice represents a **tissue patch**. At the
benchmark spacing it spans 100 µm on each side and can contain many
biological cells. All tumor cells in an occupied patch share a phenotype
and fate. This approximation makes death
and replacement discrete at patch scale. It cannot resolve individual cells,
within-patch clonal competition or gradual loss of cells in one patch.

| Site code | Current occupant | Active lenvatinib response | History |
| --- | --- | --- | --- |
| H | Viable background liver | Unspecified | No tumor ancestry |
| S | Viable HCC | Sensitive | Clone and parent patch |
| R | Viable HCC | Resistant | Clone and parent patch |
| D | Retained dead tumor material | None | Source phenotype and clone at death |
| V | Cleared site available for occupation | None | Prior events remain in the log |

Use a single integer code per site and derive five one-hot indicators.
Their sum is one. An HCC site's lineage, current viability and response to
a particular drug answer different questions. A dead site retains provenance
but cannot divide, switch phenotype or respond to the drug.

Use the [phase catalog](phase-keys.md) for material and the
[identity definitions](identity-neighborhoods.md) for annotations. H, S
and R occupy the `cell` pool in this simplified model. D occupies
`necrotic_material`, which here denotes retained debris without specifying
a death mechanism. V has no cellular occupant. Matrix and interstitial
fluid may coexist with any code. The published `liver_background` pool is
an aggregate. Treating its replaceable part as viable liver requires an
explicit new allocation.

For a fixed grid, require nonnegative physical volumes in every voxel.

```text
Vfluid + Vmatrix + Vlive + Vdebris = Vvoxel
Vlive   = Vpatch * (1[H] + 1[S] + 1[R])
Vdebris = Vpatch * 1[D]
```

Here `Vpatch` is the replaceable volume. Start with a uniform patch size
and fixed matrix. One simple closure replaces exported material by an equal
volume of fluid from a named reservoir. V then contains more fluid. Decide
which fluid carries drug. If all fluid is mobile, update porosity, storage
and exchange at each change. A fixed-porosity experiment must instead track
replacement fluid as a separate immobile pool and specify its solute content.
Record the volume and amounts transferred on filling and emptying it.
A cleared site does not acquire viable liver automatically.

For mobile fluid fraction `phi_f` and superficial velocity `u`, require
`d(phi_f)/dt + div(u) = q_f`, with every fluid source `q_f` or boundary
influx explicitly accounted for. A change in cellular occupancy does not
by itself supply replacement fluid or its drug content. Porosity changes
therefore require both fluid-volume and solute-amount balance.

## From tissue rates to events

The [reference equations](../models/hcc.md#tissue-volume-budget) use free
extracellular concentration `C` in mM and rates per minute. Set
`I = C / (C + IC50_lvn)` and
`r = kg_tumor * (1 - Emax_growth_tumor * I)`. Use positive `IC50_lvn`.
The table gives proposed hazards per eligible patch. Reusing an algebraic
factor from the reference does not establish a measured patch event rate.

| Source and result | Candidate rate per minute | Interpretation and material transfer |
| --- | --- | --- |
| S → D | `kd_tumor * I` | The reference loss per sensitive volume. Transfer the full patch volume from `cell` to `necrotic_material`. |
| D → V | `k_clear_tumor` | The reference loss per dead volume. Export debris, account for its solutes and admit replacement fluid. |
| R → V | `max(-r, 0)` | The reference regression term bypasses D. Model direct export and fluid replacement as a first hypothesis. R → D would introduce a new debris source. |
| S + H/V → S + S | `kg_tumor * w_ij` per target | A viable parent at i places a daughter at j. Inherit clone and response. Supply daughter biomass and route displaced liver or replacement fluid to a named destination. |
| R + H/V → R + R | `max(r, 0) * w_ij` per target | As above, using the parent's drug exposure. At high inhibition this rate vanishes. |
| S → R | Disabled by default | A switch needs a separately estimated hazard. A mutation at division instead requires a probability per daughter. Neither quantity follows from `f_res_tumor`. |

For instance, 4 nM equals `4e-6` mM, the reference IC50. At this exposure
`I = 0.5`, so S has a kill hazard of about `1.43e-4` per minute.
With killing alone and constant exposure, the probability of death in
one hour is about 0.856%. The fitted Emax exceeds two, so R can regress
at the same exposure. Resistance here is a relative response.

Use the six face neighbors for division. For equal cubic sites, take
`w_ij = 1/6` for each accessible H or V neighbor and zero for other sites,
blocked faces and missing neighbors. Keep the denominator six even where
few neighbors are eligible. This makes the total birth hazard decrease
when space runs out. In a well-mixed interior, the expected accessible
share approximates the background factor in the reference growth law.
At a clonal boundary the two can differ substantially. Multiplying by
the local reference `f_liver` as well would suppress all births from fully
occupied parents.

Healthy patches can become tumor only through successful placement by a
viable neighbor. A V site can be recolonized under the same rule. A
diffusible signal or a radius average alone never places a daughter.
Use the same face convention as [blocked contacts](identity-neighborhoods.md#neighborhood-signals-in-a-study).
Contact barriers and solute barriers need separate declarations.

Division adds live volume. State where its mass comes from, where displaced
mass goes and how to initialize the daughter. A minimal open system can
record biomass added from an external supply and export displaced liver.
If intracellular amounts are modeled, specify partition at division,
synthesis, release at death and clearance for every conserved species.
Copying all extensive amounts into a second patch creates matter.

## Initialization and interpretation

The reference seeds tumor in 20% of the tissue in **every** selected
voxel. With one full patch per site, filling the same sphere or ellipsoid
changes the tumor burden. Choose the initialization goal explicitly.
At 100 µm spacing with 20% fluid and no matrix, each patch occupies
0.0008 mm³. For the default 552-site sphere the reference tumor volume
is 0.08832 mm³.

| Initialization goal | Sites inside the seed | Initial tumor volume |
| --- | --- | --- |
| Preserve burden | Grow connected clones within the eligible region. Rounding `552 * f_tumor_initial` gives 110 tumor sites and 442 H. The clones may occupy only part of the ellipsoid. | 0.088 mm³, about 0.36% below the reference |
| Preserve dense lesion extent | Fill all 552 sites with tumor. | 0.4416 mm³, five times the reference |

For either mode, round `f_res_tumor` times the tumor count to obtain the
resistant count. The burden-matched example gives 39 R and 71 S. Save
the mode, seed geometry, eligible and occupied counts, realized volume
by phenotype and any rare clones lost to rounding.

Specify founder locations or a seeded sampling law, then grow connected
clones over allowed faces up to the target counts. Record any unmet target
when barriers isolate a region. Save founder identities, spatial scale in
µm, tie-breaking rules, generator version, seed and realized map.
Compare several spatial arrangements with the same counts. Independent
voxel draws impose a different contact structure.

A measured mixture is physical partial volume. A label posterior describes
uncertainty about which identity is present. Sample coherent alternative
initial maps for uncertainty analysis and report ensemble probabilities
separately from material fractions. See [image uncertainty](identity-neighborhoods.md#image-uncertainty-and-partial-volume).

## Proposed execution contract

Keep this model opt-in with a new versioned study definition and its own
SBML file. The following entries describe the proposed interface. They
are not current study options.

| Owner | Required data |
| --- | --- |
| Study | Grid and seed geometry, initial map or founder recipe, state codes, allowed events, neighbor barriers, event interval in seconds, random seed and algorithm version. |
| Local SBML model | Continuous state and initial assignments, driven concentrations, current identity inputs and nonnegative finite hazard outputs with explicit time units. |
| Event scheduler | Stable global site and clone IDs, transition eligibility, competing proposals, accepted events and material transfers. |
| Transport solver | Mobile volumes, amounts, boundary exchanges and changes in storage, diffusivity or permeability. |
| Results and restart | Categorical state, ancestry, physical volumes, continuous state, time, event counters, transfer totals and model versions. Store or reconstruct accepted events. |

For visualization, give the categorical state its own codebook and discrete
palette. Read the finest state map with nearest-neighbor sampling. Do not
interpolate numeric state codes, or add one-hot state indicators to the physical
volume budget. Volume rendering and iso-surfaces can use separate state masks.
Keep the physical phase fractions, drug concentration and fluid/solute fluxes
as separate readouts. At coarser pyramid levels a block can contain several
exclusive sites, so any state proportions there are explicitly aggregate
statistics. Record the displayed resolution. These categorical metadata and
viewer controls are proposed extensions, not capabilities of the current demo.

Initialize the local equations with the selected phenotype and compartment
sizes. Define which continuous states persist, reset or partition at each
event. The existing HCC fraction ODEs already implement growth, killing
and clearance. Running them alongside events for those same processes would
count the changes twice. A new SBML variant can compute inhibition and
hazards by assignment rules and evolve intracellular signaling by ODEs
where such kinetics are available.

For a parallel first implementation, use fixed physical event intervals
independent of rendering and output cadence.

1. For a first-order scheme sample hazards at the start of the interval.
   Freeze the site map, concentrations and neighbor eligibility for the
   proposal pass. Advance transport and continuous state over the interval
   with the old identities. Apply the proposed events at its end.
2. Sum each site's sampled hazards, including each eligible division edge,
   into `L`. Convert per-minute rates to per-second rates once. For constant
   rates the first-event probability in `dt` seconds is
   `1 - exp(-L * dt)`. At zero rate propose nothing. Otherwise draw a wait
   `-log(U) / L` with `0 < U < 1`. If it falls within the interval, choose
   cause k with probability `lambda_k / L`.
3. Give each source at most one proposal. For a contested target accept
   the earliest proposed arrival, breaking exact ties by stable global
   source ID. Discard losing proposals without consuming material. With
   H and V as the only targets, no target is also an active source.
4. Commit accepted events together into a second buffer. Apply transfers
   once, reconcile amounts with new volumes and refresh coefficients before
   the next transport solve. A new daughter first acts next interval.

The first-event formula is exact under frozen hazards. The synchronous
scheme approximates the full process because it suppresses additional
events in the interval. Check convergence under interval halving. For a
small reference system, use [Gillespie's direct method](https://doi.org/10.1021/j100540a008)
with updated propensities after each event under fixed external conditions.
For continuously varying rates, integrate total hazard to the sampled
threshold or control the error from freezing it.

Use a counter-based random generator keyed by experiment seed, realization,
global site ID, event interval, draw purpose and draw index. Derive new
lineage identifiers deterministically from the accepted event. Keep
initialization and simulation draws separate. Thread scheduling, tile
ordering and output frequency must never select the random stream.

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
