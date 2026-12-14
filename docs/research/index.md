# Research basis for tissue voxel models

This targeted literature review connects the voxel model concept to established
mixture theories, multiscale simulators and measurements of tissue properties.
It was conducted on 14 December 2026. Primary papers support the biological and
material claims; official manuals and source examples support software capability
claims. This is a scoping review rather than an exhaustive systematic review or
a cross-simulator benchmark.

| Question | Read |
| --- | --- |
| Which existing concepts and simulators are relevant? | [Tissue phases and multiscale simulators](simulators.md) |
| Which properties need measurements, and what evidence exists? | [Material and transport properties](tissue-properties.md) |
| Which names and units should a model use? | [Standard phase and property keys](../reference/phase-keys.md) |
| How do these choices fit Voxstrata? | [Voxel model concept](../voxel-model-concept.md) |

## Main design implications

**Use a mixture model for occupied material and an ODE model for local processes.**
Liver precedents couple continuum perfusion with cellular metabolism and distinguish
stored fat from dissolved free fatty acids. They provide a close starting point for
the liver models, while leaving the exact voxel coupling and closure laws to be
specified. See [Ricken et al. (2015)](https://doi.org/10.1007/s10237-014-0619-z) and
[Lambers et al. (2024)](https://doi.org/10.1007/s10237-023-01797-0).

**Separate phase identity from cell phenotype and injury.** A tumor population may
carry a necrotic mass fraction without introducing another physical phase, as in
[Sciumè et al. (2013)](https://doi.org/10.1088/1367-2630/15/1/015005). Voxstrata can
represent retained debris separately when its volume, clearance and material
behavior are explicitly resolved. Either choice must account for the original
material once. Similarly, scar can be a matrix state or a disjoint matrix subset.

**Keep transport coefficients distinct.** Intrinsic permeability, hydraulic
mobility, hydraulic conductivity, interface hydraulic permeability, osmotic water
permeability and solute permeability have different definitions. The property
reference records their units and scope. A species-specific accessible pore
fraction and partition coefficient also need their own reference basis; the
[FEBio multiphasic formulation](https://doi.org/10.1115/1.4024823) illustrates why
total fluid content alone cannot determine solute storage.

**Record evidence with each coefficient.** Whole-liver stiffness, single-cell
indentation, plasma viscosity and canalicular transport measurements describe
different scales and experimental conditions. The [property evidence](tissue-properties.md)
records examples with their methods and limitations. The catalog supplies names,
units and accounting conventions, with no universal numerical tissue defaults.

## Applying the vocabulary

The model-local names `blood`, `hepatocyte` and `bile` remain useful instance IDs.
Assign a canonical `phase_key` separately. Plasma-equivalent storage uses `plasma`;
hepatocyte and tumor populations can both use `cell`; a kidney segment can use
`tubular_fluid`. Custom materials use a controlled namespace such as
`org.example.mucin`.

The installed JSON catalog and Python API make these conventions reusable in
model descriptions and tooling. They do not add a material solver, change the
meaning of existing SBML compartments or supply missing constitutive parameters.
