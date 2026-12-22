# Voxel identity and neighborhoods

One liver voxel can contain malignant cells, debris, fluid and background
tissue. Keep a single record of **how much space each occupies**. Describe
cell identity, drug response and interactions separately.

The Python package validates composition and interprets HCC results. The
native solver reads neighborhood signals from SBML states when requested
in a study. Image inference, invasion and cell-level mechanics are separate
modeling choices discussed below.

## Count occupied volume once

Start at [`Vvoxel`](voxel-volume.md). Partition each resolved parent into
disjoint children and count only the leaves. An unresolved aggregate can
occupy its own volume. If a later model splits background liver into
hepatocytes, matrix and fluid, those children replace its contribution
to the sum.

| Question | Representation | Example |
| --- | --- | --- |
| Where is it? | Organ, anatomical region or spatial mask | Liver, tumor margin |
| What occupies space? | Local volume owner and [material key](phase-keys.md) where resolved | `hepatocyte`, `interstitial_fluid` |
| Which cells? | Population, cell type and lineage | Malignant hepatocyte population, clone A |
| What is their current state? | Phenotype, viability or activity | Proliferating, injured |
| What responds to treatment? | Response class or parameters tied to a named drug | Lenvatinib-sensitive |
| What remains after death? | Retained material with a source population | Tumor-derived debris |

Anatomical masks can overlap. A lineage can persist across changes in
phenotype. A response to one drug does not determine the response to
another. Split a population into separately counted leaves only when the
parts occupy distinct shares. Multiple attributes on one leaf give
different ways to query the same volume.

### Python composition definitions

`voxstrata_models.identities` uses schema `voxstrata.composition/1` and
the `whole_voxel` basis. Each `VolumePool` has one kind.

* `material` owns one `fraction_symbol` and names a `phase_key`.
* `aggregate` owns a fraction without claiming a material.
* `group` derives its fraction from descendants.

A leaf can reference an `Identity` with organ, population, lineage,
phenotype, viability, drug-specific `responses` and `source_identity`.

`CompositionDefinition.validate_sbml` checks the binding to a positive
constant volume compartment and dimensionless parameters. Declared spatial
dimensions must be three. The check uses equivalent units, so a custom
dimensionless unit is valid. `evaluate` accepts scalars or equally shaped
arrays. It checks bounds and closure at each point without
renormalizing. Use `fraction` for one pool, `select` to sum matching
leaves and `conditional` to divide by an ancestor's volume. An empty
ancestor gives an undefined conditional share (`NaN`).

## Example from the HCC study

In a seeded [HCC voxel](../models/hcc.md), extracellular fluid occupies
20% of the voxel. Viable tumor initially occupies 20% of the remaining
80%. Its resistant share is about 35.32%. The resulting **whole-voxel**
composition is 20% extracellular fluid, 10.348% sensitive tumor, 5.652%
resistant tumor, 0% dead tumor and 64% background liver.

The HCC study generator writes `composition.json` beside the input SBML.
The Python driver checks and copies this file alongside `result.zarr`
after a successful run. Reports include a copy with the analysis outputs.
The HCC reader rejects conflicting definitions. For older stores with no
sidecar it uses the packaged HCC definition. These descriptions add no
solver states.

For a well-mixed run at 4 nM, select a cohort by intersecting attributes.

```python
from voxstrata_models.liver.hcc import COMPOSITION, run_timecourse

trace = run_timecourse(4e-6, days=1, steps=1)  # mM
state = COMPOSITION.evaluate(trace.to_dict("list"))
print(state.fraction("viable_tumor")[0])  # 0.16 of voxel
print(state.conditional("viable_tumor", "tissue")[0])  # 0.20 of tissue
sensitive = state.select(
    phase_key="hepatocyte",
    population="hcc",
    viability="viable",
    response=("lenvatinib", "sensitive"),
)
print(sensitive[0])  # about 0.10348 of voxel
```

Both live cohorts use `hepatocyte`. A filter for sorafenib sensitivity matches
zero volume because that response is unspecified. This does not establish
resistance. Only sensitive killing populates the retained
dead pool, so its `source_identity` is `hcc_sensitive`. Clearance and
resistant regression restore background capacity. The key
`necrotic_material` records debris without specifying a death mechanism.
Reversible injury alone creates no debris. Tracking dry mass or solute
requires separate release and removal balances. See
[Ateshian's reactive mixture formulation](https://pubmed.ncbi.nlm.nih.gov/17206407/).

## Image uncertainty and partial volume

A classifier assigning 70% probability to a tumor label could describe
uncertainty between two pure states. A measured tumor fraction of 70%
describes an occupied share on a specified denominator. Even when their
means agree, the predicted dynamics can differ. For logistic growth
proportional to `f * (1 - f)`, both pure states give zero growth, whereas
the mixed state gives a factor of 0.21.

For an image-derived initialization, retain the label definitions, atlas
or image coordinates, resolution, observation model and uncertainty source.
Normalize label probabilities only across mutually exclusive alternatives.
Keep overlapping findings such as malignancy and necrosis separate.
[Van Leemput et al.](https://doi.org/10.1109/TMI.2002.806587) model partial
volume and spatial context in MRI segmentation.

`LabelPosterior` stores marginal probabilities and their source. Its
`mean_composition` method weights one physical composition per label.
Each template maps every **leaf ID** to its whole-voxel share. This
computes a deterministic expectation. For example, a 70% chance of the
seed composition above and a 30% chance of no tumor give an expected
viable tumor share of `0.7 * 0.16 = 0.112`.

```python
from voxstrata_models.identities import LabelPosterior

labels = LabelPosterior({"lesion": 0.7, "normal": 0.3}, source="illustration")
seed = {p.id: float(state.fraction(p.id)[0]) for p in COMPOSITION.leaves}
normal = {**seed, "sensitive": 0.0, "resistant": 0.0, "background_liver": 0.8}
mean = labels.mean_composition(COMPOSITION, {"lesion": seed, "normal": normal})
print(mean.fraction("viable_tumor"))  # 0.112
```

For uncertainty propagation beyond this API, sample coherent maps from
the joint posterior and run each realization separately. Marginals alone
leave spatial correlation unspecified. Test alternative assumptions and
report distributions of burden and exposure. Correlated image labels
supply no mechanism for migration or drug transport.

## Choose a neighborhood for each process

| Process | Relevant neighbors | Boundary behavior |
| --- | --- | --- |
| Diffusion | Connected fluid spaces sharing an accessible face | An impermeable barrier blocks exchange. A permeable membrane needs an interface law. |
| Directed flow | Upstream and downstream segments of the same network | Adjacent renal tubules can have separate lumens. Exchange with interstitium crosses epithelium. |
| Cell contact | Compatible populations sharing an accessible interface | An intervening matrix or capsule can prevent contact even at short distances. |
| Paracrine signaling | Sources and receptors linked by a mediator field or a specified distance kernel | Specify range in µm and whether barriers interrupt the signal. |

For a conservative face transfer, compute one signed amount rate
`J(i → j)`. Subtract `J * dt` from the donor and add it to the recipient,
then divide each updated inventory by its own accessible volume. Applying
equal concentration increments to unequal volumes would change total
amount. Count bath exchange separately. A local average that modulates
a rate is a signal and does not by itself transfer material.

### Neighborhood signals in a study

The [avascular CPU adapter](https://github.com/matthiaskoenig/voxstrata/blob/2fbd73195ac8278c5b8df4ee88b6cf520d93a4c0/docs/methods/voxel/cells.md#neighborhood-inputs)
reads a dimensionless SBML parameter governed by a rate rule, with values
in `[0, 1]`. It writes a neighbor mean and optional support fraction to
independent dimensionless parameters. The following **study fragment**
requires an extended model. The shipped HCC model has neither target.

```json
{
  "voxel": {
    "neighborhoods": [{
      "occupancy": "f_sensitive",
      "operator": "face_contact",
      "target": "neighbor_sensitive",
      "support_target": "neighbor_support",
      "blocked_faces": [{"voxel": [1, 2, 3], "axis": "x"}]
    }]
  }
}
```

Here `f_sensitive` uses the same tissue denominator everywhere. The adapter
rejects assignment readouts. Authors must verify physical meaning because
even an image probability could pass a numerical bounds check. Targets
cannot participate in initialization or be prescribed by `cells.parameters`.
The example blocks contact between zero-based voxels `[1, 2, 3]` and
`[2, 2, 3]` in both directions. Drug diffusion is unchanged.

* `face_contact` averages over fully open faces. Three available faces
  give support of 3/6. Partial face areas and heterogeneous tissue masks
  are unsupported.
* `radius_mean` equally weights other voxel centers at distances up to
  `radius_um`. The radius must be positive and less than 128 voxel widths.
  Support uses the full neighbor count before clipping at the domain
  boundary. A nonempty `blocked_faces` list is invalid.

Both exclude the receiving voxel. If no neighbors contribute, support and
mean are zero. Positive support with zero mean indicates that neighbors
are present but contain no sensitive cells. Inputs update after initialization
and after synchronized reaction steps. They stay fixed during each local
integration. Check this lag by reducing `cells.split_step` at fixed
output times.

## Model choices and scaling

See [Exclusive HCC states](exclusive-hcc.md) for a model with
one tissue state per site, clonal division and stochastic death.

The [spatial HCC study](../studies/hcc-lenvatinib.md) couples local
fractions through drug transport. It has no tumor invasion term. The
following alternatives are research options beyond this implementation.

| Question | Model to consider |
| --- | --- |
| How does an invasive front move? | A [multispecies diffuse-interface model](https://doi.org/10.1016/j.jtbi.2008.03.027) with explicit interface dynamics. |
| How do individual cells migrate or divide? | [PhysiCell](https://doi.org/10.1371/journal.pcbi.1005991) agents coupled to diffusible fields such as [BioFVM](https://doi.org/10.1093/bioinformatics/btv730). |
| How does adhesion affect sorting? | A [cellular Potts model](https://doi.org/10.1103/PhysRevLett.69.2013) with lattice sites grouped by cell identity. |
| How should image evidence affect nearby labels? | A [conditional random field](https://papers.nips.cc/paper_files/paper/2011/hash/beda24c1e1b46055dff2c39c98fd6fc1-Abstract.html) for inference before simulation. |

Each signal refresh visits up to six faces per voxel or a full radius
stencil. Halving voxel width in three dimensions gives eight times as
many voxels and, for a large fixed radius, about eight times as many
neighbors per voxel. For larger studies, batch voxels sharing equations,
reuse offsets and consider a transported mediator for long-range signals.
Check a sealed barrier, a uniform field and grid refinement at fixed
physical range.
Measure solver time and output costs separately as in the
[grid benchmarks](../studies/hcc-benchmarks.md).
The native adapter has a separate [uniform-state overhead benchmark](https://github.com/matthiaskoenig/voxstrata/blob/2fbd73195ac8278c5b8df4ee88b6cf520d93a4c0/docs/methods/voxel/cells.md#measured-cost-on-a-uniform-grid)
with recorded timings and a reproduction script; it does not estimate HCC cost.

## Architecture for additional tissues

Keep one extracellular inventory shared by all populations using that space.
Assemble their exchange terms in one local SBML system or integrate the
exchanges jointly. Running several independent population models against
copies of the same fluid pool can consume the same substance more than once.
Changing storage volumes will require amount states, explicit cargo transfers,
packing or displacement, and fluid continuity. A neighborhood signal alone
supplies none of these closures.

Use separate anatomical graphs for directed structures. Bile canaliculi,
vascular segments and renal tubules can have different connections even
when they cross the same voxel. Derive interactions from the relevant graph,
accessible interface and orientation. Region identity can select an interface
law, but equal identities do not guarantee connectivity and unequal identities
do not imply a sealed interface.

For performance, keep transport fields dense and batch local kinetics by
equation and state layout. Coefficient maps should supply per-voxel values
without creating a solver batch for each unique parameter value. Sparse active
tiles can hold rare populations if their sparsity pays for the indexing cost.
Allocate allowed phase/population combinations rather than every possible
combination. Future GPU kernels can reuse the same offset stencils and exchange
partition halos once per synchronized input refresh. They do not need a halo
exchange at every adaptive ODE evaluation. These are extensions beyond the
current CPU adapter.

Eight double-precision neighborhood inputs over one million voxels occupy
64 MB per buffer, excluding state, transport, solver scratch and output.
Compute derived groups and identity sums on demand. The Python snapshots
retain one leaf buffer and accumulate requested sums without retaining a
grid field for every possible identity query. The current native viewer can
display stored SBML readouts; it does not yet interpret `composition.json`
or automatically construct its groups. The sidecar stays beside the native
store and analysis for a later semantic viewer adapter.

An additional route is to derive **subvoxel closure functions** from detailed
cell simulations or histology. A small table or fitted function can estimate
accessible contact, connected porosity or a transport tensor from composition
and structure. This could preserve effects of a capsule or aligned matrix
without simulating every cell. Each closure needs its own calibration,
validity domain, uncertainty and limiting-case tests. It cannot infer an
anatomical network from volume fractions alone.
