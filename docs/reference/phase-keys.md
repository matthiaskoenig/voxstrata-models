# Phase keys and material properties

Voxstrata uses **`phase_key` for the kind of material** and **`id` for one
local instance**. Several instances can share a key. The key alone selects
neither a constitutive law nor a transport equation. These are Voxstrata
metadata conventions. Existing SBML compartments and simulations are unchanged.

## Using the catalog

The installed package contains `voxstrata_models/data/phase_catalog.json`.
Its top-level fields are `catalog_version`, `phases`, `templates`, `states` and `properties`.
Record the catalog version alongside a model description. The Python mappings
are read-only.

The [source JSON catalog](https://github.com/matthiaskoenig/voxstrata-models/blob/main/src/voxstrata_models/data/phase_catalog.json)
is the machine-readable definition. Record its version and the package revision
used by a model. Version catalog changes, retain the meaning of existing keys,
and use an explicit migration when changing a key's unit, basis or semantics.

```python
from voxstrata_models.phases import (
    CATALOG_VERSION,
    PHASES,
    PROPERTIES,
    PhaseKey,
    is_valid_phase_key,
)

print(CATALOG_VERSION)
print(PHASES[PhaseKey.PLASMA].accounting)
print(PROPERTIES["diffusivity"].scopes)
assert is_valid_phase_key("org.example.mucin")
```

Bare names are reserved for built-ins. For a new material use a namespace
you control, such as `org.example.mucin`. Use two or more dot-separated
components matching `[a-z][a-z0-9_]*` each. Supply its definition, volume
accounting and display color with the model. `is_valid_phase_key` checks
spelling only. It does not register extensions or validate a model.

## Phase instances

In a mapping of phases, the map key supplies the local `id`. The following
illustrates the [voxel model concept](../voxel-model-concept.md) with a
plasma-equivalent pool and two cell populations.

```yaml
catalog_version: 3
phases:
  blood: {phase_key: plasma}
  hepatocyte: {phase_key: hepatocyte, population_id: hepatocyte, phenotype: healthy}
  injured: {phase_key: hepatocyte, population_id: injured_cells, phenotype: injured}
```

Here `blood` names a local pool. Its `phase_key` specifies plasma storage.
Declare how that pool maps to vascular volume and whether each concentration
is per plasma or whole blood volume. A population can have its own phenotype,
injury state, mechanics and display override without introducing a new key.

| Built-in key | What counts toward occupied volume |
| --- | --- |
| `blood` | Whole blood, or a parent whose plasma and formed elements are counted separately. |
| `plasma` | Liquid blood fraction. Exclude it from any remaining vascular leaf. |
| `erythrocyte` | Red blood cells, the hematocrit share of a vascular volume, counted only next to plasma. |
| `interstitial_fluid` | Fluid between the vessels and the cells, in the liver the space of Disse. Exclude plasma and bile. |
| `bile` | Biliary storage excluding separately represented ducts. |
| `hepatocyte` | Inclusive hepatocytes, or the residual cell material after splitting out constituents such as lipid. |
| `lipid` | A distinct intracellular or extracellular lipid pool. Identify its host or location. |
| `matrix` | Extracellular matrix on a stated hydration basis, scar included. Track the maturation of scar on the matrix. |

Count only disjoint leaves on a common denominator. For example, if cells
occupy 40% of tissue and lipid occupies 10% of those cells, the split gives
4% tissue lipid and 36% residual cell material. The inclusive 40% is a
subtotal. This arithmetic example supplies no biological defaults.

Catalog version 3 removes `necrotic_material`. For injury, map the
[`necrotic` state](model-composition.md#states-of-the-cells) of the affected
cell phase to its dead fraction. If an older model tracks a separate physical
pool of debris, use a namespaced material key for that pool.

Catalog version 2 reduces the keys to what the liver models use. It has no
`lymph` and `tubular_fluid`. `cell` is `hepatocyte`, and `extracellular_matrix`
and `scar_matrix` are one `matrix`.

## Typical composition of the liver

The catalog has templates, the typical phases of a tissue with predefined
fractions of the voxel (`TEMPLATES`). The `liver` template is:

| Phase | Key | Voxel fraction |
| --- | --- | --- |
| `plasma` | `plasma` | 0.058 |
| `erythrocyte` | `erythrocyte` | 0.048 |
| `interstitial_fluid` | `interstitial_fluid` | 0.049 |
| `hepatocyte` | `hepatocyte` | 0.78 |
| `bile` | `bile` | 0.004 |

The fractions are the volume fractions of rat liver parenchyma of Blouin,
Bolender and Weibel (J Cell Biol 1977, 72(2):441-455,
[doi:10.1083/jcb.72.2.441](https://doi.org/10.1083/jcb.72.2.441)): hepatocytes
0.78, sinusoidal lumen 0.106, space of Disse 0.049, bile canaliculi 0.004 and
the cells which are no hepatocytes (endothelial, Kupffer and stellate cells)
0.063, which have no phase. The lumen of the sinusoids is split into plasma and
erythrocytes by a hematocrit of 0.45, the value of large vessels and an upper
bound for the sinusoids. The fractions are defaults to start from, not
measurements of a specific liver. A further phase such as `lipid` is a part of
the hepatocytes: it takes its volume from them and does not add to the voxel.
A model without an interstitial compartment maps its extracellular compartment
onto the plasma.

## Matching compartments

A phase key has names and ontology terms by which a compartment of a model is
matched (`match_phase_keys`): `names` and `annotations` are specific, the
`related_names` and `related_annotations` are broader, e.g. the liver for the
hepatocytes and the blood for the plasma. An ontology term of what the
compartment is (`bqbiol:is`, `bqbiol:isVersionOf`) counts most, a word of its
name next, a broader term least. The [model composition](model-composition.md)
editor applies unique ontology matches to newly added models and phases.
Name matching is available as a suggestion. The automatic mapping uses
the same rules as standalone liver export.

A liver intracellular compartment (`PBPKO:02011`) maps to hepatocytes.
For an anatomical tissue, a liver parent supplies the missing context.
Cytosol (`GO:0005829`) and mitochondria (`GO:0005739`) with a hepatocyte
or a liver parent map to hepatocytes, as in the glucose liver. Parentage
alone does not give an identity. A lipid droplet stays lipid inside a hepatocyte.

The editor resolves SBO and PBPKO titles with pymetadata. Other short
display names come from `data/annotation_titles.json`, keyed by the
identifiers used in the model annotations and phase catalog. These labels
include common names and protein symbols. Unknown terms retain their
identifiers. The original annotation resources and qualifiers remain intact.

## Property keys

Each entry gives a reference SI unit, permitted scopes, shape and description.
Unit strings are metadata. No unit conversion, coefficient assignment or solver
coupling happens on lookup. A `phase` scope identifies an instance, `network`
identifies a connected transport domain, and `interface` identifies a pair of
sides. A `_species` suffix also requires the transported or bound species.
Specify the order of the sides for ratios and fluxes.

| Keys | Reference unit | Scope |
| --- | --- | --- |
| `mass_density` | `kg/m^3` | phase |
| `dynamic_viscosity` | `Pa*s` | phase |
| `compressibility` | `1/Pa` | phase |
| `young_modulus`, `shear_modulus`, `bulk_modulus`, `storage_modulus`, `loss_modulus` | `Pa` | phase |
| `poisson_ratio`, `water_volume_fraction` | `1` | phase |
| `relaxation_time` | `s` | phase |
| `fiber_direction`, `fiber_orientation_tensor` | `1` | phase |
| `interfacial_tension` | `N/m` | interface |
| `connected_porosity` | `1` | network |
| `accessible_porosity` | `1` | phase_species or network_species |
| `intrinsic_permeability` | `m^2` | network |
| `hydraulic_mobility` | `m^2/(Pa*s)` | network |
| `hydraulic_conductivity` | `m/s` | network |
| `diffusivity` | `m^2/s` | phase_species or network_species |
| `interface_hydraulic_permeability` | `m/(Pa*s)` | interface |
| `osmotic_water_permeability` | `m/s` | interface |
| `solute_permeability` | `m/s` | interface_species |
| `partition_coefficient`, `reflection_coefficient` | `1` | interface_species |
| `unbound_fraction` | `1` | phase_species |
| `binding_capacity`, `dissociation_constant` | `mol/m^3` | phase_species |

For single-fluid saturated Darcy flow, divide intrinsic permeability by
dynamic viscosity to obtain mobility. Multiply mobility by fluid density
and gravitational acceleration to obtain hydraulic conductivity for a head
gradient. Across an interface, distinguish effective pressure driving volume
flux (`Lp`), an osmotic gradient driving water flux (`Pf`) and a concentration
difference driving solute flux (`P`). Equal units do not imply equal coefficients.

Specify the reference volume and connectivity criterion for connected porosity,
and probe and time scale for accessible porosity. Accessibility can refer to a
phase-associated pore space or a transport network. Neither follows from volume
fraction alone. For directional flow and diffusion, supply the tensor frame
and configuration. Passive symmetric tensors must be positive semidefinite.
A fiber direction is a unit vector. Define weighting and normalization for a
fiber orientation tensor.

## Recording evidence

A proposed property record with an unresolved coefficient might look like this.

```yaml
property_key: dynamic_viscosity
scope: phase
id: blood
value: null
unit: Pa*s
basis: plasma
conditions:
  temperature: {value: null, unit: K}
  shear_rate: {value: null, unit: 1/s}
provenance: null
status: unknown
```

Missing or null values mean unknown. Zero requires evidence like any other
value. For measurements, calibrations, assumptions or SBML-derived quantities,
record status, source, applicable conditions and uncertainty or range where
available. Identify the experiment, fit, rationale or model revision and symbol.
Report test mode, frequency, strain, temperature, shear rate and length scale
as applicable. Check bounds such as those for Poisson's ratio against the
chosen law. Keep organ-scale effective measurements at their measured scale
unless a documented inference relates them to individual constituents.

The [tissue-property evidence](../research/tissue-properties.md) gives measured
examples and their transfer limits. The [literature comparison](../research/simulators.md)
explains how the conventions relate to existing tissue models and simulators.
