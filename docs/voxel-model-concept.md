# A model for one tissue voxel

**Design proposal for review.** Start with a liver voxel that can run in isolation or inside Voxstrata. Give the same local equations, initial state and field history to both and compare their trajectories. This makes individual behavior testable before introducing a vessel tree, a grid or a patient-specific geometry.

A **voxel model** describes a representative mixture and its local processes. Many voxels can share one compiled model while carrying different amounts, parameters and histories. A **study** assigns models to regions, supplies spatial data, boundary conditions and a protocol, and chooses which outputs to store. The simulator owns geometry, movement between voxels and the global pressure or displacement solve. The model package supplies SBML, definitions of phases and material laws, field bindings, reference experiments and display metadata.

```mermaid
flowchart LR
    F[Fields and forcing] --> B[Typed field bindings]
    I[Initial composition maps] --> V[Local voxel state and SBML processes]
    P[Phase definitions and material laws] --> V
    B --> V
    V --> E[Conservative exchange and material feedback]
    E --> S[Spatial transport and mechanics]
    S --> F
    V --> R[Composition, process views and evaluation]
```

## Starting point and proposed boundary

The following baseline refers to Voxstrata at `eb161a3b` and this repository at `3e3827e`. Everything after this section proposes a contract. The descriptor below is illustrative and cannot be loaded as a study today.

The subsequent [HCC lenvatinib study](studies/hcc-lenvatinib.md) implements a
first subset: native avascular diffusion, spherical initialization of SBML
fraction states, and changing sensitive, resistant, dead and background tissue
occupancy within a fixed storage volume. Its explicit `Vvoxel` compartment and
whole-voxel fraction readouts follow the implemented
[voxel-volume convention](reference/voxel-volume.md). The study records the exact
native engine revision with its input hashes.
The [composition contract](reference/identity-neighborhoods.md) now records
material leaves, unresolved aggregates and biological identity for HCC.
The native engine adds opt-in frozen neighborhood inputs on avascular CPU
grids. Changing fluid storage, automatic material feedback and the general
organ manifest proposed below remain future work.

Shared factories now scale all active exports from a voxel reference. Composition
rejects conflicting fixed-volume initialization and growing-volume laws before
export. Combining the fixed-volume HCC profile with a growing lipid geometry
requires a common allocation law.

| Available today | What to keep or add |
| --- | --- |
| [Voxel geometry](https://github.com/matthiaskoenig/voxstrata/blob/eb161a3b/docs/methods/voxel/geometry.md) separates tissue from resolved lumina. [Perfusion](https://github.com/matthiaskoenig/voxstrata/blob/eb161a3b/docs/methods/voxel/perfusion.md) uses permeability and viscosity. | Subdivide only the tissue share. Add material feedback separately from the existing flow calculation. |
| [Voxel cells](https://github.com/matthiaskoenig/voxstrata/blob/eb161a3b/docs/methods/voxel/cells.md) link blood and optionally bile species to transported fields. CPU and CUDA integrate a closed local ODE between transport half-steps. Study parameters can use lobular zonation. | Preserve this fast path for fixed volumes. New fluid networks, arbitrary field feedback and changing storage require explicit backend support. |
| [Observation](https://github.com/matthiaskoenig/voxstrata/blob/eb161a3b/docs/methods/voxel/observation.md) already distinguishes lumen and tissue contributions to imaging signals and region curves. | Add direct material and process views with their own denominators. Keep simulated MRI and CT as separate observation models. |
| The migrated TPM models primarily describe biochemistry. [Cell helpers](https://github.com/matthiaskoenig/voxstrata-models/blob/main/src/voxstrata_models/common/cell.py) define shared compartments and injury. [Composition](reference/model-composition.md) joins the models through SBML comp, checks shared definitions, combines necrosis causes and maps compartments onto phases. [Simulation](https://github.com/matthiaskoenig/voxstrata-models/blob/main/src/voxstrata_models/common/simulation.py) supports restarted steps and a two-space volume split. | Reuse the builders and step tests. Make space allocation, transfer ownership and compatibility explicit before composing more models. |

## What occupies the voxel?

Let `H` be the geometric voxel volume in litres and `theta` its tissue fraction. The available tissue volume is `Vt = theta * H`. For each disjoint material or fluid occupying tissue, store or derive a volume `Vi`. In the first saturated profile, `sum(Vi) = Vt`, `Vi >= 0`. The tissue fraction of phase i is `fi = Vi / Vt`. Its whole-voxel share is `theta * fi`. A resolved vessel outside this budget retains its own storage. Skip the tissue ODE where `Vt = 0` and mark tissue fractions undefined.

Use the [standard phase keys](reference/phase-keys.md) for material identity. Local instance names such as `blood` and `hepatocyte` remain model-specific: the `phase_key` is `plasma` for plasma-equivalent blood storage and `cell` for a hepatocyte population. These keys classify material; they do not activate a new simulator law or field.

Use a hierarchy with **only leaves contributing to the sum**. A phase is a material with a volume budget. A population identifies a biological cohort. Phenotype and drug-specific response describe that cohort separately. A process defines a rate. An SBML compartment gives the space in which a species is measured. These concepts can be related without requiring one compartment per phase. The implemented [identity and neighborhood contract](reference/identity-neighborhoods.md) binds HCC readouts to this hierarchy and keeps image uncertainty separate from physical composition.

| Proposed leaf or group | Accounting and behavior | Default display |
| --- | --- | --- |
| Microvascular blood | Mobile tissue fluid. Declare whether concentrations refer to whole blood or plasma. A plasma-only storage fraction needs a specified mapping to blood volume. | Red `#C7474B` |
| Interstitial fluid | Extracellular fluid outside the microvasculature, with independent storage and solute exchange. | Light blue `#75B9E6` |
| Lymph | Optional separate drainage space with its own flow. In a lumped model use one shared fluid pool and an outlet, with no second volume for lymph. | Teal `#008B82` |
| Bile | Explicit third fluid/storage phase in the GD-EOB-DTPA liver model, with a distinct outflow network. | Olive `#879A34` |
| Viable cell material | Partition by population, e.g. hepatocytes and malignant cells. Track reversible injury or activity within each population. | Blue `#3766AC`, malignant purple `#913A97` |
| Fat | Intracellular lipid can be a child of a population alongside its non-lipid material. An independently deposited extracellular pool would need its own leaf. | Gold `#E9B634` |
| Necrotic material | Debris retained after death, with separate release and clearance kinetics. | Charcoal `#494949` |
| Extracellular matrix | Represent collagen as a constituent of matrix, or partition matrix into distinct materials. Scar can be a matrix maturation state or an exclusive mature matrix leaf. | Matrix tan `#C69D79`, scar brown `#864820` |

For example, a cell envelope containing lipid occupies `Vnonlipid + Vlipid`. Use the envelope for crowding, the appropriate aqueous volume for cytosolic concentrations and `Vlipid / Venvelope` for intracellular fat fraction. Adding the envelope to both children would count it twice. Similarly, a histological scar label may cover many materials and must stay outside the volume sum.

### Remodeling and closure

Use one directed transfer per process. For a volume-preserving conversion with rate `q >= 0` in L/s, subtract `q` from the donor derivative and add it to the recipient. In a fixed tissue volume this gives `dfi/dt = dVi/dt / Vt`. For different material densities, track mass transfer in g/s, convert using phase densities and account for the resulting volume mismatch. A volume balance alone cannot demonstrate mass conservation.

* **Death.** In a fixed cohort with baseline volume `V0`, the existing irreversible `necrosis` fraction can give `Vdead = V0 * necrosis` and `Vlive = V0 - Vdead` before clearance. Use the existing activity factor once. With turnover, use death incidence to transfer current live material to debris. Allocate lipid and each intracellular solute to retained, released or explicitly degraded pools. Derive viable capacity from surviving material. Never apply the old death factor again to that capacity.
* **Clearance and replacement.** Remove debris into declared products or an outlet. Fluid can fill the vacated volume. Regeneration, tumor expansion and matrix deposition each need a source of material and space. Model compression, displacement or limitation as an explicit choice. Scar maturation transfers existing matrix unless there is also new synthesis.
* **Saturation.** Initially assume incompressible constituents and a fixed tissue volume. Permit one designated balancing fluid with `Vfluid = Vt - sum(other Vi)` only when a matching fluid flux and its solute cargo are accounted for. A sealed voxel must close internally. If space runs out, limit the responsible rate by a declared law or reject the step. Renormalizing fractions would hide a missing flux.
* **Later deformation.** A mechanics profile may supply updated `Vt` and pressure. Then `dfi/dt = (dVi/dt - fi * dVt/dt) / Vt`. Declare connected porosity for each network separately from total fluid content. Compressible storage requires a pressure-volume law and a consistent fluid balance.

## Package and execution contract

Publish a versioned manifest alongside the generated SBML artifact. Define reusable phase records (material, volume source, allowed networks), population records (phenotype, subvolumes, pools) and process records (participants, rates, units, conserved quantities, outputs). An organ profile selects compatible records and binds their stable semantic IDs to local SBML identifiers. New combinations can reuse existing material laws and field adapters. A new law or network requires a simulator capability with a matching version.

This sketch uses the [SPT cell variant](https://github.com/matthiaskoenig/voxstrata-models/blob/main/src/voxstrata_models/liver/spt/models/spt_liver.py) as a minimal two-space package. Here the blood field uses a plasma-equivalent convention. The study must use the same convention.

```yaml
schema: voxel-model/1
id: liver.spt.fixed
version: 0.1.0
profile: closed-fixed/1
sbml: {file: spt_liver_cell.xml, model: spt_liver_cell, time: min, amount: mmol, volume: L}
phases:
  blood: {phase_key: plasma, fraction: phi, compartment: Vext, material: fluid.plasma}
  hepatocyte: {phase_key: hepatocyte, population_id: hepatocyte, fraction: "1 - phi", compartment: Vli, material: cell.liver}
bindings:
  - {mode: parameter, field: lobule.position, target: position, unit: "1", when: start}
  - {mode: linked, field: S, target: S_ext, phase: blood, unit: mmol/L}
  - {mode: linked, field: P, target: P_ext, phase: blood, unit: mmol/L}
processes:
  uptake: {reaction: SIM, positive: blood_to_cell}
  conversion: {reaction: S2PT, positive: substrate_consumed}
  export: {reaction: PEX, positive: cell_to_blood}
outputs:
  injury: {symbol: necrosis, unit: "1", basis: original_cell_cohort}
views: [composition, exchange, injury, balance]
scenarios: [baseline, substrate_pulse, recovery]
domain: liver.spt.reference/1
```

In this profile the hepatocyte phase includes the original cohort throughout. Injury changes activity while its space stays fixed. The formula for the cell fraction is shorthand for a validated allocation rule. A release must resolve all references, including the study source of `phi`. Include the artifact digest, builder revision, component versions, parameter sources, license, validity domain and evidence for each scenario. Version the display, evaluation and domain definitions independently. A change to units, phase basis, meaning of a state or exchange sign is a breaking contract change. Restart only with an identical resolved state layout and semantics or a tested migration.

Resolve shared species by identity, compartment and unit. Reject incompatible definitions, duplicate writers, unsatisfied dependencies, cyclic assignments and unrecognized capabilities at load. For example, two injury modules may each contribute a trigger to one death law. Their combination must be named and tested. The current merge helper uses `1 - product(1 - trigger)` for distinct triggers. Adding two separate death rates would describe a different model.

### SBML and physical units

Use [SBML Level 3 Version 2 Core](https://sbml.org/documents/specifications/level-3/version-2/core/) as the target for new portable ODE artifacts. Follow the [species semantics](https://sbml.org/software/libsbml/5.18.0/docs/formatted/cpp-api/class_species.html) for amount versus concentration, including `hasOnlySubstanceUnits`. The two profiles below are Voxstrata proposals with narrower requirements than the standard.

1. **Closed, fixed volumes.** Target the [current model loader](https://github.com/matthiaskoenig/voxstrata/blob/eb161a3b/crates/voxel/src/cells/model.rs). For blood, liver and optional bile, supply normalized volumes `theta * phi`, `theta * (1 - phi - beta)` and `theta * beta`. Multiply normalized amounts by `H` in litres to recover mmol. Scaling volumes and amounts together must scale reaction rates by the same factor. Respect loader checks on initial assignments, constant compartment sizes, conservation laws and parameter overrides. Keep SPT's manual body exchange disabled (`f_tpm` fixed at zero). Validate every candidate artifact with the actual loader.
2. **Remodeling.** First build an isolated reference in physical units. Use SBML reactions for biochemical transformations, rate rules for independent material quantities or injury variables, and assignment rules for derived volumes, fractions and diagnostic rates. For instance, a debris volume variable in L can have a rate rule `q_death - q_clear` in L per model time. A compartment size can then follow an assignment if supported by that backend. Avoid a second independent ODE for the same size. Export a dependency-ordered model without implicit algebraic loops. Require a new simulator capability before using changing storage in a coupled study.

At the proposed physical interface use seconds, litres, mmol and mmol/L. Convert a source model in minutes using `dt_model = dt_seconds / 60` and `J_per_second = J_per_minute / 60`. Declare all conversions in one adapter. Store solute amount `n` across volume changes. For an accessible volume `V > 0`, `c = n / V` gives `dc/dt = (dn/dt - c * dV/dt) / V`. Apply dilution exactly once. A vanishing phase must transfer its remaining cargo before deactivation. An absent, empty phase has zero amount and undefined concentration. Define how it acquires material upon recruitment.

### Mapping between the study and a voxel

| Direction and timing | Example | Ownership |
| --- | --- | --- |
| Field to initial condition, once | Initial lipid map to intracellular triglyceride using the specified fraction basis and volume law | Convert to amount after resolving volumes. A restart restores state without replaying initialization. |
| Field to parameter, once or sampled | Lobular position to `position`, temperature history to a kinetic modifier | Bind only writable inputs. Declare range, units, interpolation, sampling time and missing-value policy. |
| Transport to local model and back | Blood S to `S_ext` and P to `P_ext` | Transfer custody of the same amounts during the local step. |
| External reservoir to model | Prescribed oxygen concentration in an isolated challenge | Clamp only in reservoir mode and record supplied or removed amount as boundary exchange. |
| Local model to study | Viable fraction, oxygen consumption, lipid load or a permeability modifier | Observations have no side effects. Feedback needs a declared consumer and update time. |

Initialize by resolving geometry, masks, study overrides and static maps, then phase volumes, species inventories and derived observables. Validate units, nonnegativity, saturation and required fields before the first step. An initial measured fat fraction and a prescribed lipid amount must be mutually consistent. Refuse ambiguous inputs. Preserve heterogeneity by storing the map revision and sampling method.

Define positive exchange `J` as **into the receiving transport field**, in mmol/s per voxel. For a closed linked species, report `delta_n = n_after_local - n_before_local` and mean `J = delta_n / dt`. Uptake gives negative blood exchange. Return the updated amount once. Do not also apply `J` as a source. A future flux-only adapter could instead integrate a source and apply its increment once to the owning transport pool, with equal opposite transfer from the donor. Require exactly one mode per link. A volumetric source uses the receiving solver's declared reference volume, which may differ from the accessible fluid volume.

### Mechanics, transport and scheduling

Each phase references a versioned material law. Declare its inputs, units, admissible ranges, evolving internal state, initial values and outputs. A supported rigid, immobile or impermeable limit must be explicit. Missing coefficients are unknown.

| Scope | Constitutive inputs and state | Output or check |
| --- | --- | --- |
| Fluid phase | Reference density (g/L), viscosity (Pa s), compressibility (1/Pa) or incompressible constraint, pressure (Pa) | Density and storage response to pressure. Reconcile displaced volume with the flow balance. |
| Solid phase | Elastic moduli (Pa), viscoelastic relaxation times (s), strain, fiber orientation and stored viscous strain | Stress (Pa) and stiffness for the mechanics solve. Check relaxation under fixed strain and response along and across fibers. |
| Connected fluid network | Connected porosity, geometry, orientation, damage and intrinsic permeability tensor (µm²) | Hydraulic mobility (µm²/(Pa s)) from permeability and viscosity. A disconnected region may store solute with no through-flow. |
| Solute in a phase | Diffusivity (µm²/s), partition ratio with named reference phase, binding capacity (mmol/L) and dissociation constant (mmol/L) | Accessible storage, free concentration and effective diffusion. Account for bound inventory separately and define which species can move. |

A mixture law maps these properties and phase volumes to effective coefficients. Connectivity and orientation can give nonlinear behavior even at identical fractions. Require admissible tensors, correct pure-material limits and measured or explicitly hypothetical mixing rules. A weighted average needs its own justification. Keep constitutive history and spatial force balance in the simulator, including checkpoint and rollback of internal strain. SBML can evolve collagen content or respond to a sampled pressure. If it also models binding kinetics, disable equilibrium binding of the same pool in transport.

For a coupled step:

1. Sample prescribed inputs at their declared times and advance transport by half a step. Stop at discontinuities in the forcing.
2. Load linked amounts, integrate the local ODE over the whole interval with a stiff-capable solver and return the resulting amounts. Check physical bounds and conservation residuals, including explicit inputs and outputs.
3. For remodeling, reconcile fluid displacement, solute cargo and updated storage together. Recompute affected material coefficients and flow before advancing transport through its remaining half-step. Commit state and diagnostics together.
4. If the coupled balance fails, restore the pre-step state, shorten the interval or iterate pressure and volume to convergence. Report voxel, process, time and residual on failure. Do not mask negative states by unconditional clipping.

The fixed profile follows the existing split. Lagged mechanics or changing storage can reduce accuracy. Verify convergence under refinement of both the coupling interval and internal ODE tolerances. Slow remodeling may update less often only after comparing against a synchronized reference. Accumulate transferred amounts across fast steps and bound the allowed change in storage before refreshing flow.

Share the compiled kernel and immutable tables by resolved model, backend and precision. Batch voxels with the same state layout. Store varying parameters and state in arrays, with sparse masks for inactive regions. Python point simulations provide reference traces. A simulator run should never require a Python object per voxel. Save selected outputs and regional reductions by default, with detailed traces for requested probes.

## Liver experiments

**First reference experiment.** Choose an active liver voxel with `0 < phi < 1`, no bile and a declared lobular position. Initialize the SPT cell model with a substrate pulse of concentration `C0` in the blood. Its physical substrate inventory there is `C0 * phi * Vt`. Start the remaining substrate and product pools empty. Close the voxel after the pulse. Follow `SIM`, `S2PT` and `PEX`, their signed exchanges and the injury state. For this reaction chain the sum of amounts `S_ext + S + P + P_ext` should stay constant. The byproduct T is tracked separately. Repeat with metabolism disabled to isolate reversible exchange, then with the same concentrations at a different voxel volume to test scaling. Compare the isolated trace to one active voxel with no transport flux.

Extend this baseline with distinct experiments. Each row describes a hypothesis to check against reference data before using it for prediction.

| Experiment | Change to the voxel or protocol | Check |
| --- | --- | --- |
| Healthy liver | Establish a specified steady supply and removal protocol or a closed resting state. Compare periportal and pericentral parameter maps. | Stable pools where equilibrium is expected, bounded activity, exchange consistent with the boundary balance. |
| Steatosis | Use the [fat model](https://github.com/matthiaskoenig/voxstrata-models/blob/main/src/voxstrata_models/liver/fat/models/model_fat.py), where `Vli = Vcell + Vfat`. Change lipid supply, then withdraw it. | Compare TG, intracellular fat fraction and occupied tissue volume. In fixed geometry require explicit displacement or a volume constraint before coupling this growing compartment. |
| Ischemia and reperfusion | Reduce oxygen delivery, then restore it with the [IRI model](https://github.com/matthiaskoenig/voxstrata-models/blob/main/src/voxstrata_models/liver/iri/models/iri_liver.py). Compare against an unperturbed control. | Measure ATP minimum, lactate export, ROS trajectory and irreversible injury. Distinguish recovery of surviving cells from removal of debris. |
| Fibrosis and scar | Add a proposed matrix synthesis, degradation and maturation module. Vary deposition with and without material feedback. | Track precursor consumption, matrix volume, displaced fluid and pressure-flow response. Compare to independent material measurements. |
| Cancer | Introduce a malignant population with its own capacity, growth, substrate demand and death. Keep the [existing logistic cft model](https://github.com/matthiaskoenig/voxstrata-models/blob/main/src/voxstrata_models/liver/tumor_growth/models/tumor_growth_liver.py) as a scalar benchmark. | Test absence of spontaneous growth from zero seed, competition for space and supply, and viable versus necrotic tumor burden. `cft` is a fluid concentration and needs a calibrated mapping before it can indicate occupied volume. |

### Gadolinium contrast agent and the bile phase

The [GD-EOB-DTPA liver model](https://github.com/matthiaskoenig/voxstrata-models/blob/main/src/voxstrata_models/liver/gdeobdtpa/README.md) provides the concrete three-phase reference: plasma (`Vext`, `ged_ext`), hepatocytes (`Vli`, `ged`) and bile (`Vbi`, `ged_bi`). The intact gadoxetate chelate enters cells through OATP1B1 and OATP1B3, returns to plasma through MRP3 and is secreted into bile through MRP2. This model describes the contrast agent, rather than free gadolinium ions. It starts from the [GD-EOB-DTPA liver model in pkdb_models](https://github.com/matthiaskoenig/pkdb_models/blob/750fbe733f/pkdb_models/models/gdeobdtpa/models/ged_model_liver.py) and retains its adopted transport capacities and Michaelis constants.

The local model removes the intestinal pass-through `GEDBIEX`, `ged_lumen` and `Vlumen`. Secreted agent remains in finite bile storage until the simulator transports it. This follows the simulator's existing [bile variant](https://github.com/matthiaskoenig/voxstrata/blob/eb161a3b/scripts/models/bile_variant.py), with the newer source calibration. There is no local bile washout to apply a second time alongside the host's bile flow.

For tissue volume `Vt`, require `phi > 0`, `beta > 0` and `phi + beta < 1`. Assign `Vext = phi * Vt`, `Vbi = beta * Vt` and `Vli = (1 - phi - beta) * Vt`. In a closed pulse, conserve `Vext * c_ged_ext + Vli * c_ged + Vbi * c_ged_bi`. A coupled run closes that balance with blood and bile boundary exchange.

The following illustrative contract extends the two-phase example; it is not a new implemented manifest parser:

```yaml
schema: voxel-model/1
id: liver.gdeobdtpa.fixed
version: 0.1.0
profile: closed-fixed/1
sbml: {file: gdeobdtpa_liver.xml, model: gdeobdtpa_liver, time: min, amount: mmol, volume: L}
phases:
  blood: {phase_key: plasma, fraction: phi, compartment: Vext, material: fluid.plasma}
  hepatocyte: {phase_key: hepatocyte, population_id: hepatocyte, fraction: "1 - phi - beta", compartment: Vli, material: cell.liver}
  bile: {phase_key: bile, fraction: beta, compartment: Vbi, material: fluid.bile}
bindings:
  - {mode: linked, field: ged, target: ged_ext, phase: blood, unit: mmol/L}
  - {mode: linked, field: ged_bile, target: ged_bi, phase: bile, unit: mmol/L}
processes:
  uptake_1B1: {reaction: GEDIM_OATP1B1, positive: blood_to_cell}
  uptake_1B3: {reaction: GEDIM_OATP1B3, positive: blood_to_cell}
  return_to_plasma: {reaction: GEDEX2PL, positive: cell_to_blood}
  biliary_secretion: {reaction: GEDEX, positive: cell_to_bile}
views: [composition, exchange, bile_accumulation, balance]
scenarios: [plasma_pulse, uptake_disabled, biliary_export_disabled]
domain: liver.gdeobdtpa.reference/1
```

The reference report shows the three compartment amounts and concentrations and the four process rates. The baseline check is a closed plasma pulse: uptake reduces the plasma pool and biliary secretion increases the bile pool while total chelate amount stays constant. Disabling uptake or MRP2 isolates those mechanisms. Changing bile volume at fixed amount changes its concentration, without creating or removing agent. Whole-domain tests add bile drainage through its dedicated field and outlet.

## Standard views and evaluation

Every package should define a default report usable for a single point, a selected voxel in a run and a scan. These are proposed result conventions.

* **Composition.** Show a stacked volume bar and a time stack using the phase palette above. Offer tissue and whole-voxel denominators, label them and show lumen or excluded volume separately. Expand nested groups in place. Provide numeric labels and patterns in addition to color. For a region compute `sum(Vi) / sum(Vt)` over valid voxels.
* **Processes.** Draw labeled arrows between pools for instantaneous rates and show cumulative transfer separately. Use a zero-centered scale for signed fluxes and a sequential scale for amounts or injury. Keep units, orientation, range and reference time consistent across comparisons. For concentrations aggregate amounts and accessible volumes before dividing.
* **Diagnostics.** Pair time traces with spatial slices, a selected voxel and the reference envelope. Distinguish missing, inactive, outside-domain and solver-failed samples from zero. Show closure error, conserved-pool residuals, minimum state and step rejections. Provide the same quantities in machine-readable tables keyed by model, scenario, voxel and time.

A versioned **application domain** specifies organ and region, phenotype, model assumptions, admissible inputs and joint constraints, evidence-supported ranges, protocol duration and output-specific limitations. Separate physically invalid combinations from admissible extrapolation. Unknown evidence bounds remain unknown. Record exact initial state, forcing schedule, parameter values and provenance, random seed, solver and tolerances, backend, precision, output grid and comparison criteria for each evaluation.

1. **Baseline and transients.** Check steady-state derivatives and drift under a stationary protocol. For pulses, steps and recovery report peaks, time to peak, integrated exchange, final inventories and time to recovery where defined. Record failures to recover explicitly.
2. **Domain scans.** Sweep one input at a time and pairs such as oxygen delivery and lipid supply. Include endpoints, near-empty phases and missing-population limits. On the composition simplex move a fraction `d` from one named donor to a recipient, keeping the sum fixed. Respect nested totals and declare whether concentrations or inventories stay fixed. For many inputs sample within the feasible joint domain. Publish response maps with invalid and failed points retained as distinct categories.
3. **Sensitivity and uncertainty.** Estimate local slopes by paired perturbations and check stability upon halving the perturbation. Use one-sided differences at bounds and absolute slopes near zero. For global screening, sample parameter sets from documented joint distributions and compare the spread of outputs with each input group varied or conditioned on. Keep dependent fractions together. Report uncertainty intervals, sample-size convergence and interaction effects where estimable. Run this offline per model and scenario, optionally on representative voxel histories.
4. **Scientific comparison.** Separate calibration cases from independent checks. Compare trajectories and endpoints in the measurement's units and sampling windows. Report bias, error relative to measurement uncertainty and coverage of prediction intervals. A numerically reproducible trace remains a regression reference until supported by independent evidence.

### Test gates and delivery sequence

| Scale | Required checks before advancing |
| --- | --- |
| Phase and process | Validate units, IDs, rule ownership and compatibility. Exercise zero donors, pure phases, reversible transfer, saturation, death with cargo, clearance and matrix maturation. |
| Individual voxel | Run the reference protocols from fixed inputs. Compare against versioned golden trajectories with per-output absolute and relative tolerances. Verify physical bounds, stoichiometric balances, restart equivalence and volume scaling where applicable. |
| Coupling | Match the isolated and zero-flow voxel. Test a known boundary pulse, two voxels exchanging one solute, no duplicate perfusion, changing storage with constant amount, and failed-step rollback. Refine the time step and compare CPU and CUDA where supported. |
| Tissue | Test a homogeneous region and a zonated lobule. Close the whole-domain balance including vessels, inlet, outlet and reaction sources. Refine the grid and compare regional observables and flow with and without feedback. |

**Delivery order.** First package SPT and its fixed-volume reference, then add the three-phase GD-EOB-DTPA reference with explicit bile storage and blood/bile exchange; retain ICG as a complementary tracer after checking its compatibility. Next evaluate fat and IRI independently and together in isolated physical volumes. Introduce a conservative remodeling adapter only after selecting the fluid closure and validating its balance. Add matrix and tumor modules with feedback disabled and enabled in paired studies. Keep short deterministic cases in routine tests and publish larger domain scans with model releases.

**Kidney specialization.** Retain the same state, exchange and report contracts. Define separate region profiles and replace hepatic populations and bile bindings with appropriate epithelial populations, interstitium, vascular and tubular fluid spaces. Represent tubular luminal flow as a distinct network. Give filtration and reabsorption explicit donors, recipients, water and solute transfers. Verify a closed balance over vascular inflow, venous return, tubular outflow and tissue storage before adding pathology. Kidney-specific kinetics, transport geometry and validation data need their own domain definitions.

**Decisions before the first coupled remodeling study.** Which fluid can leave or enter when hepatic lipid or matrix grows, and through which boundary? Which measurements distinguish plasma-equivalent storage from blood volume and interstitial space? Which datasets constrain the conversion from injury to retained debris and from matrix structure to permeability or stiffness? Until those choices are supported, keep the corresponding processes as isolated hypotheses and label their predictions accordingly.
