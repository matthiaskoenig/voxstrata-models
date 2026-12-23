# Tissue phases and multiscale simulators

**When does a biological quantity need its own share of a voxel?** The closest
precedent for the [voxel model](../voxel-model-concept.md) comes from liver
models that couple continuum perfusion to cellular metabolism. Ricken et al.
used [two bulk phases and three metabolites](https://doi.org/10.1007/s10237-014-0619-z).
Lambers et al. later represented [accumulating fat as a third phase](https://doi.org/10.1007/s10237-023-01797-0).
The difference matters when a model uses fat accumulation to change the space
available for perfusion. Tracking a fatty acid concentration alone does not
specify how much space lipid droplets occupy.

For Voxstrata, assign a [standard phase key](../reference/phase-keys.md) to
each material whose volume the model accounts for. Identify its local instance,
its chemistry and its mechanical behavior separately. Two populations can use
the same material key. One material can carry many dissolved substances. A
phase can occupy space without supporting through-flow.

**Scope and method.** This targeted review was conducted on 14 December 2026.
We searched PubMed, PubMed Central and journal sites for biphasic tissue
mechanics, reactive mixtures, multiphase tumor growth, porous liver perfusion,
fat zonation and nephron transport. We selected primary papers that identify
what occupies space, what moves or what is conserved. For software, we checked
project manuals, release notes and source examples for the coupling mechanism.
The tables distinguish published models from reusable solver features.
This is a qualitative comparison. We did not run cross-simulator benchmarks,
audit every supported file format or assess clinical predictive accuracy.

## How tissue models partition space

The linked titles resolve through their DOIs. Years refer to journal issues.
The last column draws implications for voxel models. It does not prescribe
parameters for an organ.

| Primary study | Representation in the study | Implication for a voxel |
| --- | --- | --- |
| Mow et al. (1980), [Biphasic creep and stress relaxation of articular cartilage in compression: Theory and experiments](https://doi.org/10.1115/1.3138202) | A porous solid and interstitial fluid interact during compression. Creep and relaxation experiments constrain the response. | A time-dependent bulk response can arise from fluid redistribution. Fitting a solid relaxation law to that response alone could count the same mechanism twice. |
| Ateshian (2007), [On the theory of reactive mixtures for modeling biological growth](https://doi.org/10.1007/s10237-006-0070-x) | Chemical production and removal of constituents enter the mechanics of a growing mixture. | Record the source of deposited matrix and the fate of removed material. A prescribed change in volume fraction leaves those transfers undetermined. |
| Ateshian, Maas and Weiss (2013), [Multiphasic finite element framework for modeling hydrated mixtures with multiple neutral and charged solutes](https://doi.org/10.1115/1.4024823) | A porous charged solid, solvent and multiple solutes share space. Steric exclusion and electrostatic interactions affect partitioning. | Two tracers can access different fractions of the same pore fluid. Put accessibility on the solute and material pair. |
| Ateshian et al. (2014), [Computational modeling of chemical reactions and interstitial growth and remodeling involving charged solutes and solid-bound molecules](https://doi.org/10.1007/s10237-014-0560-1) | FEBio reactions involve mobile solutes and molecules attached to the solid. The latter can contribute to growth. | Distinguish a bound inventory from a mobile one. Specify which reaction changes solid mass and how that mass affects volume. |
| Sciumè et al. (2013), [A multiphase model for three-dimensional tumor growth](https://doi.org/10.1088/1367-2630/15/1/015005) | The examples use rigid extracellular matrix (ECM), host cells, tumor cells and interstitial fluid. Necrosis is a [mass fraction within the tumor phase](https://pmc.ncbi.nlm.nih.gov/articles/PMC3926362/), with nutrient exchange assigned to living cells. | A dead fraction need not create another volume. Converting its mass fraction to a volume fraction requires density assumptions. |
| Sciumè et al. (2014), [A tumor growth model with deformable ECM](https://doi.org/10.1088/1478-3975/11/6/065004) | The authors allow large deformation of the porous matrix and compare elastic and elasto-visco-plastic behavior with the rigid case. | A matrix key can stay unchanged while the constitutive law, deformation state and force balance change. |
| Ricken et al. (2015), [Modeling function-perfusion behavior in liver lobules](https://doi.org/10.1007/s10237-014-0619-z) | A continuum model of blood flow and transport exchanges information with cellular ordinary differential equations (ODEs). Tissue contains glycogen. Blood carries glucose and lactate. | Five named components require only two bulk phases here. Declare which phase supplies a concentration denominator for each metabolite. |
| Lambers et al. (2024), [Quantifying fat zonation in liver lobules](https://doi.org/10.1007/s10237-023-01797-0) | Tissue, fat and blood are the main phases. Glycogen, glucose, lactate, free fatty acids and oxygen are substances. Fat accumulation and microperfusion influence one another. | If stored lipid occupies part of an existing cell envelope, split that envelope into lipid and residual material before adding volumes. A separate lipid balance does not imply a flowing oil network. |
| Layton and Layton (2019), [A computational model of epithelial solute and water transport along a human nephron](https://doi.org/10.1371/journal.pcbi.1006108) | Steady axial luminal balances couple to cellular and paracellular routes. The model uses a common blood/interstitium side for exchange. | Preserve the direction of transepithelial transport. Resolving interstitial and vascular storage separately requires an additional exchange law. |

### Three denominators to keep distinct

Consider a saturated tissue region of volume `Vt` in which all pores are
connected. Several fluids share pore volume `Vp`. Porosity is `Vp / Vt`. A fluid
occupying volume `Vi` within those pores has saturation `Vi / Vp`. Its tissue
fraction is the product of those two ratios. The distinction follows the
[DuMux definitions of saturation and porosity](https://dumux.org/docs/doxygen/master/group___porousmediumflow_models.html).
Where `Vp = 0`, the saturation ratio is undefined. For distinct vascular and
biliary networks each pore volume needs its own definition. Treating the two
fluids as competing for one shared pore space would change the physics.

The third denominator is the volume on which a **concentration** is reported.
If an assay measures amount per litre of plasma, multiplying by whole-blood
volume overestimates the plasma inventory whenever cells occupy part of that
volume. For a plasma fraction `p` of blood, plasma amount is
`c_plasma * p * V_blood`. Include a separate blood-cell inventory if the solute
enters those cells. Neither the plasma fraction nor solute partitioning can be
inferred from a phase name.

## What the simulation software supplies

A continuum solver can advance pressure and displacement fields. A cell-based
solver can assign a biochemical model to each cell. The same word *cell* can
also mean a numerical control volume. The comparisons below identify the unit
of state and the work left to a model author.

| Framework and evidence | Spatial state, mechanics and transport | Local kinetics, changes to tissue and limits |
| --- | --- | --- |
| [FEBio multiphasic module](https://febiosoftware.github.io/febio-docs/features/features/multiphasic_globaldata_solid_bound/) and [solver source](https://github.com/febiosoftware/FEBio) | A finite element material couples solid deformation, solvent flow and neutral or charged solute transport. The [2013 formulation](https://doi.org/10.1115/1.4024823) includes osmotic and electrical effects. | [Chemical reactions](https://doi.org/10.1007/s10237-014-0560-1) can change solid-bound content. A useful reference for swelling and deposition tests. The cited mixture has one solvent, so it does not establish a blood and bile network model. |
| [MOOSE PorousFlow](https://mooseframework.inl.gov/modules/porous_flow/) | Users combine fluid phases, components, heat and geomechanics in a finite element problem. | A [reactive tracer tutorial](https://mooseframework.inl.gov/modules/porous_flow/tutorial_07.html) connects precipitation to porosity and permeability. The coupling pattern is relevant to fibrosis. The rate law and permeability relation require independent tissue evidence. |
| [DuMux porous medium models](https://dumux.org/docs/doxygen/master/group___porousmediumflow_models.html) | Darcy models distinguish components moving through fluids from the fluids occupying pores. [Model choices](https://dumux.org/index) include immiscible and compositional flow and coupling to free flow. | Useful for testing multicomponent transport and selecting constitutive laws. An equilibrium partition assumption would need reconsideration for active membrane transport. A mineralization model supplies no cellular death kinetics. |
| PhysiCell with BioFVM, Ghaffarizadeh et al. [2018](https://doi.org/10.1371/journal.pcbi.1005991) and [2016](https://doi.org/10.1093/bioinformatics/btv730) | Individual agents interact mechanically and undergo volume changes, cycling and death. BioFVM solves diffusion and decay with sources and sinks on a spatial grid. | An [optional intracellular solver](https://zenodo.org/records/5092065) uses libRoadRunner for a subset of SBML, with [ODE sample projects](https://github.com/MathCancer/PhysiCell/blob/master/Makefile). A cell death event still needs a rule for retained debris and released solute when averaging over a voxel. |
| CompuCell3D, [Swat et al. (2012)](https://doi.org/10.1016/B978-0-12-388403-9.00013-8) | A lattice cell spans sites. Contact and shape energies govern changes in occupancy. Diffusing fields can interact with the cells. | The [SBML Solver manual](https://compucell3dreferencemanual.readthedocs.io/en/latest/sbml_solver.html) shows libRoadRunner instances attached to cells or running independently. Python code exchanges values and advances the models. The author defines how a field change balances intracellular uptake. |
| Morpheus, [Starruß et al. (2014)](https://doi.org/10.1093/bioinformatics/btt772) | Cellular Potts dynamics, differential equations and spatial fields can be combined in a [declarative model](https://morpheus.gitlab.io/). | [SBML import](https://morpheus.gitlab.io/post/2018/10/24/morpheus-v2-release-notes/) can place ODEs in a global or cell-type scope. Verify supported constructs and scaling. A cell-type definition alone does not specify how much of a continuum element that population occupies. |

The Systems Biology Markup Language (SBML) entries describe documented
integration paths. The continuum entries
describe the native formulations reviewed here. We have not established SBML
compatibility for those formulations or automatic conservation across a
simulator boundary for any of the tools.

## Editing tissue models

A second review on 22 December 2026 looked at how modeling tools expose
relationships between reusable models, geometry and data. The following
patterns informed the [composition board](../reference/model-composition.md#editor).

| Precedent | How it helps build a tissue model |
| --- | --- |
| [Morpheus symbol graph and scopes](https://morpheus.gitlab.io/post/2018/10/24/morpheus-v2-release-notes/) distinguish local definitions from symbols in an enclosing scope. | Resolve joins first. Place the phase assignment on the top compartment. Keep the contributing instance ports visible so a user can trace the definition. |
| [PhysiCell Studio](https://pmc.ncbi.nlm.nih.gov/articles/PMC10634793/) updates available substrates and cell types as objects change. Existing rules follow renames. | Build selectors from the current inventory. When a phase ID changes, update the local mappings and explicit domain selections together. |
| [ParaView's Multiblock Inspector](https://docs.paraview.org/en/v5.12.1/ReferenceManual/multiblockInspector.html) pairs selection with inherited and explicit settings for individual blocks. | Separate inclusion of a region from its phase set. Show the effective values and provide a reset for just that row. Here the checkboxes edit the model, so exclusions survive export. |
| [CompuCell3D secretion](https://compucell3dreferencemanual.readthedocs.io/en/latest/secretion.html) names both a field and the cell type interacting with it. | Record the source field and the receiving variable explicitly. Field initialization, ongoing secretion and transport need different mathematical contracts. The editor currently binds initial values. |
| [SBML Spatial compartment mappings](https://sbml.org/software/libsbml/5.20.0/cpp-api/class_compartment_mapping.html) connect a model compartment to a domain type in reusable geometry. | Keep geometry labels separate from biochemical identifiers. Voxstrata adds an intermediate material phase so several labels can share the same local material. A many-domain phase assignment would need an explicit translation to SBML Spatial. |

### Worked example

Suppose two liver models share plasma. Join their plasma volumes, then assign
the resulting top compartment to the local plasma phase once. Select the
arterial, portal and venous trees. All three can reference plasma while the
geometry still supplies three different flows. Adding an erythrocyte phase
updates all three automatic rows. An explicitly edited portal row keeps its
chosen phase set. The export can therefore distinguish a deliberate exclusion
from a default that has yet to find a matching phase.

For a tumor region, start with the tissue inventory and inspect which
materials should remain. A different list alone supplies neither a new
reaction law nor a tumor-specific volume budget. When a region needs
different kinetics, the next modeling decision is whether it needs a separate
local composition or a measured input field on a shared composition.

## Implications for Voxstrata

### Fixed storage and local chemistry

The [Voxstrata cell coupling at eb161a3b](https://github.com/matthiaskoenig/voxstrata/blob/eb161a3b/docs/methods/voxel/cells.md)
links a local model to blood and optionally bile. Its natural unit of chemistry
is the aggregate population in the tissue share of a voxel. Rates fitted per
cell, per litre of plasma and per gram of tissue therefore require different
scaling. Record the basis alongside each imported rate and test the conversion
on two different voxel volumes at identical concentrations.

[SBML Level 3 Core](https://sbml.org/documents/specifications/level-3/version-2/core/)
provides compartment sizes, species and reaction semantics. Inspect the
species units and `hasOnlySubstanceUnits` before reading a symbol as an amount
or concentration. The [Level 3 packages](https://sbml.org/documents/specifications/level-3/)
include model composition (`comp`) and spatial processes (`spatial`). A model
that uses either package needs a compatible importer. For a local ODE, keep
a separate mapping from each linked species to its host field, volume basis,
time unit and owner of exchange. Successful import cannot check these
study-specific choices.

Three proposed tests make these distinctions observable.

1. **Liver contrast agent.** In the [gadoxetate example](../voxel-model-concept.md#contrast-agents-and-the-bile-phase),
   close the vascular and biliary boundaries and pulse the plasma pool. Track
   the sum of plasma, hepatocyte and bile amounts. Reopen the bile outlet.
   The decrease in total amount must equal integrated export if all other
   boundaries remain closed. Applying local washout as well would lose tracer
   twice.
2. **Liver fat.** Hold the cell envelope fixed and vary its lipid share.
   Check that lipid plus residual cell volume still equals the envelope.
   In a separate experiment, allow the envelope to grow. Report which fluid
   leaves and what solute it carries. The second experiment requires a
   displacement mechanism before it can predict a perfusion change.
3. **Kidney tubule.** For a proposed segment model, impose a luminal inflow
   and integrate net epithelial transfer over the segment. At steady state,
   inflow minus outflow must match net transfer for a nonreacting tracer.
   If a bath concentration is prescribed, record exchange with that reservoir.
   Where geometry resolves a lumen, keep its storage outside the tissue sum.

### What requires a coupled solver

A population can change activity at fixed volume. To resolve death and
clearance separately, transfer material into retained debris, released
species and any explicit exports. An injury fraction already used to reduce
activity must not also reduce a rate scaled to surviving cell volume. Test
this first with clearance disabled so the fate of the original cohort can be
checked directly.

For growing matrix, lipid deposition or edema, a solver needs a balance for
the displaced fluid, a relationship between composition and hydraulic
properties, and a mechanical boundary condition if the tissue deforms.
A fixed-volume calculation with prescribed flow can test local reactions.
It cannot determine the pressure response to swelling. A useful next test
would compare a sealed sample against one with a drained boundary under the
same deposition history. Report residuals for material mass, solute amount
and occupied volume separately.

The studies above leave open how to estimate connected vascular volume from
histology, how scar architecture changes directional permeability and when
a lumped interstitial reservoir is adequate. Those questions require
measurements at the intended spatial scale and independent validation of the
chosen laws. A standard material vocabulary makes the assumptions comparable
across studies without supplying the missing evidence.
