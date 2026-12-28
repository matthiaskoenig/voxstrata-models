# HCC growth, displacement and liver volume

**Design proposal.** Use geometry once to initialize the liver and its lesions.
Then let each voxel contain a mixture of healthy hepatocytes, sensitive HCC,
resistant HCC and retained dead material. Local models compute how much material
appears, changes state or disappears. Voxstrata moves that material, its cargo
and displaced fluid, and updates the liver surface.

[Try the three-voxel experiment](examples/hcc/displacement.html) ·
[Material definitions](examples/hcc/hcc.composition.json) ·
[Proposed study inputs](examples/hcc/hcc.remodeling.json)

In the example, 9 pL of new sensitive tumor expels 7 pL of plasma and adds
2 pL to liver volume. Change the process to **Sensitive death**. The viable
tumor shrinks immediately, but the lesion still occupies the same space.
**Debris clearance** permits fluid refill and liver contraction. **Lipid storage**
uses the same displacement calculation without creating tumor cells.

These are deliberately small numerical experiments. The material file uses the
existing `voxstrata.composition/1` contract. The remodeling file describes a
proposed study extension. The browser example evaluates the corresponding
three-volume case in JavaScript. The production study loader, editor and native
solver still need the new extension.

## 1. Initialize once from geometry

For each grid cell keep the immutable baseline labels, lesion ID, partial volumes
and registration transform. Sample labeled geometry by overlap volume. A tumor
mask embedded in the liver subdivides parenchyma. Subtract resolved lumens first.
Each physical point has one owner. A label probability needs a separate sampling
or partial-volume model before it can stand for occupancy.

| Input | Meaning |
| --- | --- |
| `alpha` | Fraction of the grid cell inside the current liver surface, including its resolved lumens |
| `V_lumen` | Physical volume of resolved A/P/V/B segments in this cell, each counted once |
| `T = alpha * V_grid - V_lumen` | Tissue available for unresolved fluid, cells, matrix and canalicular bile |
| `E` | Cellular envelope volume after reserving the other tissue phases |
| `m` | Share of E initially occupied by tumor, including retained tumor debris |
| `d`, `r` | Dead share of tumor and resistant share of **viable** tumor, respectively |

Use separate maps for the nested shares. If only a binary tumor label exists,
set `m = 1` within its cellular portion and zero outside, with partial coverage
at its edge. Record any study-level purity, initial death or resistance
assumptions explicitly. A measured resistant clone mask can replace a uniform
`r`. Do not spread an initial tumor fraction across the liver when the geometry
lacks a lesion. Require a registered mask or a declared healthy control.

```text
H = E (1 - m)             healthy cellular envelope
S = E m (1 - d) (1 - r)   viable sensitive HCC
R = E m (1 - d) r         viable resistant HCC
D = E m d                 retained tumor-derived material
```

Outside the liver and in pure lumens skip cell kinetics. For a partially filled
cell, evaluate fractions on its actual support. Validate all shares, map units,
coordinate axes and alignment. Reject overlapping lesion IDs without an
explicit precedence rule. Verify integrated seeded volumes against the geometry.
A registered geometry can come from a study such as the
[vascular HCC example](https://github.com/matthiaskoenig/voxstrata/tree/ffe9303e176ec9456226eac95a96e60bad84269d/testdata/studies/hcc_tree).
The builder's existing vessel sets alone supply no tumor segmentation.

Keep baseline and current tumor extents separately. Both viable populations
may enter originally healthy tissue. Only physical barriers block motion.
On restart load the evolved material inventories, never replay the seed.

### One volume owner per material

```text
T = plasma + interstitium + bile + matrix + E
E = H + S + R + D
H = healthy_nonlipid + healthy_lipid
```

The example resolves plasma-equivalent sinusoids. A whole-blood study must
also account for the erythrocyte volume and specify how hematocrit affects
plasma storage. The resolved vascular and biliary trees keep their own storage.
Use a similar split to resolve lipid in other cohorts when needed. A droplet
model supplies `Vcell` and `Vfat` separately. Count each volume once.

Use [identity metadata](reference/identity-neighborhoods.md) for drug response.
Each viable cell leaf has the `hepatocyte` material key. Retained dead volume
uses a separately defined material key. Keep dead provenance when healthy
injury or other death pathways are added. The four displayed states can
aggregate more detailed leaves. Do not equate every death with necrosis.

Store absolute volumes and amounts. Derive the requested state fractions.
For any cohort volume V and denominator B,

```text
f = V / B                    df/dt = (dV/dt - f dB/dt) / B
```

Use B = E for cell states, T for tissue composition and the current occupied
control volume for whole-volume fractions. An empty denominator has no
fraction. The example's material contract applies to a fully occupied local
control volume. On a fixed grid with cut cells, export occupancy separately
and either normalize on occupied volume with that basis declared or add an
explicit outside leaf to close the whole-grid-cell budget. Keep the existing
constant SBML `Vvoxel` as a reference. Changing the reference to force closure
would rescale unrelated kinetic parameters.

## 2. Derive local rates from lenvatinib PKPD

Use the [current PD module](https://github.com/matthiaskoenig/pkdb_models/blob/57c420096fc5e2178741f6b6c5ec5cdaf5b0fc52/pkdb_models/models/lenvatinib/models/model_pd.py)
and its [HCC sensitivity scaling](https://github.com/matthiaskoenig/pkdb_models/blob/57c420096fc5e2178741f6b6c5ec5cdaf5b0fc52/pkdb_models/models/lenvatinib/experiments/manuscript/base.py#L673-L698).
The tumor kinetics originated in thyroid cancer. The
[HCC analysis](https://github.com/matthiaskoenig/pkdb_models/blob/57c420096fc5e2178741f6b6c5ec5cdaf5b0fc52/pkdb_models/models/lenvatinib/experiments/manuscript/fig8_hcc.py)
varies sensitivity across patients. Use one positive factor q per patient.
Any within-lesion heterogeneity needs its own parameter map and evidence.

For reference runs use the original free venous concentration `Cve_free_lvn`
in mM. A local free exposure field is a separate experiment. Specify its phase,
binding and units. Do not apply a free fraction twice. Read fitted values from
the pinned flat body model's `PD__` parameters. The imported hepatic PK module
does not supply the tumor PD block.

```text
I_kill   = C / (C + IC50_lvn)
I_arrest = C / (C + IC50_growth_tumor / q)

growth_S = kg_tumor * S
growth_R = kg_tumor * (1 - I_arrest) * R
kill     = q * kd_tumor * I_kill * S
clear    = k_clear_tumor * D

local rates (L/min)
dH = 0       dS = growth_S - kill       dR = growth_R       dD = kill - clear
net new cellular volume = growth_S + growth_R - clear
```

The source `kg_tumor` is net growth. Only the drug kill creates D here.
Resistance slows growth under exposure. There is no drug kill of R or
spontaneous S-to-R conversion in this reference. A future transition must
subtract from S exactly what it adds to R and carry the intracellular cargo.
Healthy regeneration also needs a separate process.

This extends the normalized PD equations by applying the same specific rates
to absolute local volumes. In a uniform, unconstrained reference, sum across
voxels and divide by initial tumor volume to compare to `Vs_tumor`,
`Vr_tumor` and `D_tumor`. Reproduce the original initial conditions for
that test. The browser example deliberately starts with some dead material.
It integrates the three linear equations at constant exposure before one
redistribution step. Its coefficients illustrate the source model, without
claiming a spatial HCC calibration.

Keep the [older spatial model](https://github.com/matthiaskoenig/voxstrata-models/blob/9f6f1c35d8850b26fb96d2f77ca50f86efa3ff3c/docs/models/hcc.md)
as a comparison. It allowed resistant regression and used the residual
healthy fraction to limit growth. That limit would freeze a fully seeded
lesion even if surrounding tissue could move. Here a separate packing solve
determines whether growth fits. Keep the existing `blocks.tumor_state` for
the small SPT injury examples.

## 3. Bind GED metabolism by cohort

Build one joint local system from `pkdb.gdeobdtpa_liver`. Share the plasma,
interstitium and bile inventories. Give H, S and R separate intracellular
GED amounts and distinct parameter overrides. D has no active transport.
This generalizes the [earlier single-identity adapter](https://github.com/matthiaskoenig/voxstrata-models/blob/9f6f1c35d8850b26fb96d2f77ca50f86efa3ff3c/src/voxstrata_models/hcc_ged/models/adaptor_identity_transport.py)
to mixed voxels using the [current imported liver](reference/pkdb-import.md).

| Process | Binding |
| --- | --- |
| `J_is_ged` | One plasma to interstitium exchange, with one vascular surface or reference-volume scaling |
| `J_ic_ged` | Reversible interstitium to cell exchange per viable cohort. Partition any nonzero total permeability-surface product once. |
| `GEDIM_OATP1B1`, `GEDIM_OATP1B3` | Interstitium to each cohort. Scale `f_slco1b1` and `f_slco1b3` independently. |
| `GEDEX2PL`, `GEDEX` | From each intracellular pool to interstitium via MRP3 or shared bile via MRP2. Scale `f_abcc3` and `f_abcc2`. |

For OATP transporter t and cohort k, use the imported rate law with a
per-cohort capacity. Define `b_ref = 1 - f_vas_li - f_int_li` from the
reference liver. Its initial assignment implies
`f_functional * Vli = Vcell / b_ref`. Therefore use

```text
u = (fu_ged / K_int_pls_ged) * Cis_ged
J[t,k] = activity[t,k] * Vmax[t] * (V_active[k] / b_ref) * u / (Km[t,k] + u)
```

Activity includes the source transporter and impairment factors plus the
cohort multiplier. Use the viable nonlipid volume for active capacity in
this first profile. Do not multiply by viability or `f_functional` again.
Preserve the initial assignment deriving the OATP1B3 capacity from OATP1B1.
For different affinities or intracellular concentrations, evaluate each flux
before summing. The illustrative 0.5× and 1.5× uptake values are independently
editable. Lenvatinib resistance alone says nothing about GED uptake.

Resolve parameter defaults, patient overrides, cohort overrides and spatial
modifiers in that order. Distinguish a fixed location field from a carried
clone attribute. Keep units, provenance and the resolved values with each
run. Compile once per kinetic structure. Skip empty compartments. An incoming
cohort brings amounts, and local growth alone creates no GED. During death,
transfer the donor's proportional cargo to a retained pool. Release it to
interstitium on clearance for the first closed-tracer test.

Check the sum of plasma, interstitial, intracellular, debris and bile amounts
plus cumulative outlets against the initial amount and inputs. Count the
biliary outlet once. The browser shows an equal-affinity capacity proxy.
An uptake flux, intracellular concentration and MRI signal are separate outputs.

## 4. Encode movement on shared faces

Use **one record per face, one signed transfer per transported quantity**.
Generate neighbors from grid shape, spacing and the active mask. On a
Cartesian grid store only the positive x, y and z faces. Each cell sees up
to six neighbors. Edge and corner contact has zero area. Store exceptions
and coefficient arrays, never a list of SBML replacements for each voxel.

| Relation | Data and operator |
| --- | --- |
| Local signaling | Existing `voxel.neighborhoods` snapshot, for example mean neighbor injury. No material crosses a face. |
| Solid displacement | Accessible tissue area, centroid distance, normal mobility and barrier mask. An HCC/parenchyma interface is open by default. |
| Fluid and solute movement | Independent connected areas, conductances and boundary pressures for sinusoids and interstitium. Advection carries donor solute. |
| Directed trees | A/P inflow, V outflow and B drainage use their anatomical graphs. Neither geometric proximity nor solid motion creates a new vascular link. |
| Organ boundary | Fixed, sliding or movable capsule, exterior pressure and a permitted expansion region. Solid material cannot leave into a bath. |

In three dimensions derive face conductance from accessible area divided by
distance and the harmonic mean of the two normal mobilities. Respect
anisotropy and sample the shared aperture once. A resolved vessel can obstruct
solids while the vessel wall still exchanges solute. Save face conventions,
physical units and geometry checksums. Dense grids need three regular face
arrays per relation. Use sparse boundary records and one owner for each
cross-tile face.

For example, this fragment blocks solid motion between the lesion at
`[1,0,0]` and its right neighbor. It leaves plasma exchange open. The
positive x face of the last cell can move.

```json
{
  "neighbors": "shared_faces",
  "mobile_group": "cells",
  "blocked_faces": [{"voxel": [1, 0, 0], "axis": "x"}],
  "default_boundary": "fixed",
  "capsule": [{"voxel": [2, 0, 0], "axis": "x", "side": 1, "mobility_pL_per_Pa_step": 2}]
}
```

### A minimal conservative solve

Start with an incremental, overdamped model. Over one step, G is the local
net new volume after internal transfers. Solve for a scalar packing pressure p
relative to the starting equilibrium. This pressure is distinct from blood
pressure. Define the following signed volumes over the step.

```text
Qij = Kij (pi - pj)           solid volume from i to j, Qji = -Qij
Fi  = Di pi                   plasma expelled to a connected reservoir
Bi  = Ci pi                   increase in local boundary volume
Gi  = sum_j Qij + Fi + Bi     one equation per active voxel
```

K is symmetric and zero across blocked faces. D is the reduced response of
a drainable sinusoidal compartment. C is zero except on movable outer faces.
All three coefficients are integrated over the step in volume per pressure.
The example uses a unit pressure scale and relative mobilities. In a time
solver multiply rate mobilities by the step length. Add elastic restoring
stress and a reference configuration before interpreting sustained loading.
A negative F draws fluid from an inlet with its declared composition.
A negative B retracts the surface. The pressure system is a sparse graph
Laplacian plus diagonal responses.

After the local update, partition each outgoing solid transfer among mobile
leaves using the **same donor snapshot**. For a positive Qij, transfer
`Qij * V[k,i] / sum_mobile(V[i])` of leaf k. Subtract this volume at i and
add it at j. Transfer its associated amounts and attributes in the same
proportion. Move attached lipid with its host. The first example assumes
debris moves with the solid mixture. An anchored debris option would exclude
it from both flux and denominator. Passive motion is distinct from active
invasion. A later invasion flux must also enter the packing balance.

Limit the sum of all outgoing faces by available mobile volume. Bound plasma
storage below by the perfusable minimum and above by recruitable space. Bound
surface movement by accessible exterior space. If a bound activates, fix that
transfer at the bound and **solve again** for the unmet volume. Substep if a
donor would empty. A sealed, rigid connected component requires zero net G.
For balanced components fix one pressure gauge. For unbalanced components
reject the step or feed a documented growth limit back into the biological
model. Never erase healthy tissue, silently create new cells or normalize
an overfilled voxel. Reducing the time step cannot resolve a permanently
sealed volume with positive net production.

### Worked three-voxel test

All three control volumes start at 100 pL, each with 20 pL plasma, 10 pL
other material and 70 pL cellular envelopes. The center has 20 healthy,
32 sensitive, 8 resistant and 10 dead. Both neighbors start entirely healthy
within their cell envelopes. Use K = 1 on each face, D = 1 everywhere and
C = 2 only on the right boundary. For G = (0, 9, 0), the pressure solution is
(2, 4, 1) in the example's pressure units.

| pL per step | Inner | Center | Capsule | Sum |
| --- | ---: | ---: | ---: | ---: |
| Local production | 0 | 9 | 0 | 9 |
| Net solid arrival | 2 | -5 | 3 | 0 |
| Plasma change | -2 | -4 | -1 | -7 |
| Control volume change | 0 | 0 | 2 | 2 |

The center sends 2 pL left and 3 pL right. Those 5 pL stay inside the liver.
The final organ volume is 302 pL. The new sensitive volume totals 41 pL,
including the portions that crossed both faces. Closing the right tissue
face isolates the capsule from this load. Closing plasma exchange too
makes the step infeasible. In the fat case the same 9 pL comes from net
lipid deposition. Globally, active nonlipid volume stays unchanged.

## 5. Couple the vascular network and the moving surface

The three-voxel test uses a reservoir at each voxel. Replace it with actual
fluid continuity for a perfused liver. A practical first closure couples
the local change in sinusoidal storage to the change in pressure **across**
the sinusoid wall. The two equations below must agree at the end of the step.

```text
Vplasma_new - Vplasma_old = compliance * change(p_blood - p_packing)
Vplasma_new - Vplasma_old = integrated inflow - integrated outflow + net wall exchange
```

Use a bounded pressure-volume curve once measured. Set F to the negative
storage change. Include each other changing fluid store with the same sign
convention. Retire the independent reservoir term in this mode. Update
conductance from connected porosity, re-solve perfusion and carry expulsion
and refill through the same fluxes used for solute transport. A storage loss
cannot also appear as a second solute sink. Compare reduced perfusion,
unchanged perfusion and measured feedback before selecting a material law.

Represent the organ on a padded grid with fractional boundary occupancy.
The example's 102 pL edge represents a **moving control volume**. On a fixed
100 pL grid, conservatively remap the 2 pL swept across the old surface into
the exterior layer. The surface must move by the corresponding swept volume.
Keep `0 <= alpha <= 1`. Recede in reverse on contraction and transfer all
residual cargo before deactivating a cell. Record the initial mask separately.
A surface movement changes support without removing material. Count the swept
volume once, even during remeshing.

Begin with anchored resolved trunks, zero solid penetration into their lumens
and a freely moving capsule away from attachments. Track face displacement
as swept volume divided by open area. A mechanically predictive shape needs a
vector displacement solve with matrix stiffness, attachment constraints,
vascular embedding and a capsule law. Update the geometry and face areas from
that solve. Do not apply a second expansion law on top of it. A deformable
matrix with separate host, tumor and fluid constituents has a precedent in
[the multiphase tumor model of Sciumè and colleagues](https://pmc.ncbi.nlm.nih.gov/articles/PMC4632987/).
[Measurements during steatosis progression](https://pmc.ncbi.nlm.nih.gov/articles/PMC5788156/)
motivate measuring sinusoidal changes alongside lipid burden. Neither study
sets the example's mobility coefficients.

### Implementation sequence and checks

1. **Local reference in voxstrata-models.** Generate one cohort-aware SBML
   kernel. Expose integrated growth, kill, clearance, lipid increments and
   GED exchanges. Give one component ownership of each state. If SBML
   integrates a provisional volume, the host uses its delta once and writes
   the redistributed result back. Test zero exposure, constant exposure,
   resistant-only and dead-only limits. A healthy-only GED pulse must match
   the imported liver at identical reference volumes.
2. **Conservative CPU step in Voxstrata.** Use the three-cell case, then a
   small 3D geometry with one central lesion, a blocked face and a lumen.
   Reuse the [transient storage correction](https://github.com/matthiaskoenig/voxstrata/blob/ffe9303e176ec9456226eac95a96e60bad84269d/crates/voxel-core/src/exclusive/transport.rs)
   where applicable. Keep this continuous mixture separate from the
   one-identity-per-voxel scheduler. Check conservation for each leaf and
   cargo, mirrored geometry, empty donors, sealed components and restart.
3. **Vascular and long-term studies.** Split fast transport around local
   kinetics. Accumulate the slow increments, solve displacement and flow
   together, update accessible storage, then finish transport. Iterate or
   roll back the entire step on failure. Refine both time and space. Separate
   advected tumor from numerical mixing. Supply explicit biomass sources and
   debris sinks before claiming mass conservation.
4. **Builder and Studio.** In the existing left inspector show the baseline
   lesion map, a table of state-specific parameter overrides, and separate
   overlays for contact, displacement and each fluid network. Mark unsupported
   solver capabilities in readiness. Save baseline geometry, current support,
   per-state volumes and fractions, GED amounts, pressure, signed face
   transfers, capsule movement and balance residuals. Provide separate curves
   for viable tumor, total retained lesion, plasma and whole liver volume.

The global check for the reduced model is `sum(G) = sum(F) + change(liver volume)`.
Also check each component, each voxel and each transported solute. An organ
total alone would miss a transfer applied to the wrong neighbor.
