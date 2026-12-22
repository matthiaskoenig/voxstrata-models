# Liver models of pkdb_models

A PBPK model of pkdb_models has a liver with the metabolism and the
transporters of its substances. `voxstrata_models.pkdb` imports every liver
as a metabolism model of the tissue. The imported models are tracked in
`src/voxstrata_models/liver/pbpkpd` and are models of the
[composition library](model-composition.md), `pkdb.<model>_liver`: the editor
lists them under metabolism, with their information and equations.

The liver comes in two layouts, which the manifest states for a model
(`layout`):

| Layout | Source | Models |
| --- | --- | --- |
| `body` | The liver of the PBPK library of pkpdsim in the flat body model, `<model>_body_flat.xml`. | The models built with the library. |
| `liver` | A liver submodel of its own, `<model>_liver.xml`. | The hand-written models: `glucose_liver`, `limax_liver`. |

A package whose body has the liver of the library is imported from the body,
also when it still has a liver submodel (`gdeobdtpa`). The body of another
sex (`<model>_body_female_flat.xml`) has the same liver with other values
and is not imported. The zonated livers are no models of a single cell and
are not imported.

Both layouts follow one rule: what is outside of the liver is no part of the
tissue. The feces, the intestinal lumen and the enterohepatic circulation are
removed. The bile stays a phase of the model.

## Export one model for a voxel

Use the same export command for a native factory and an imported model.
The `--volume` argument sets `Vvoxel` in litres. Its default is one litre.

```bash
uv run python -m voxstrata_models.compose voxel pkdb.acetaminophen_liver --volume 1e-9 -o build/voxels
uv run python -m voxstrata_models.compose voxel pkdb.icg_liver --volume 1e-9 -o build/voxels
uv run python -m voxstrata_models.compose voxel pkdb.gdeobdtpa_liver --volume 1e-9 -o build/voxels
uv run python -m voxstrata_models.compose voxel fat.droplets_liver --volume 1e-9 -o build/voxels
```

The exporter writes `<model>_voxel.xml` and leaves the imported SBML and
factory defaults intact. The native entries are `iri.iri_liver`, `fat.fat_liver`,
`fat.droplets_liver` and `spt.spt_liver`. In Python, use
`voxstrata_models.liver.adaptation.build_voxel(model, volume=1e-9).flat`.
For a custom phase distribution, edit the composition returned by
`voxel_composition(model)` before calling `voxstrata_models.compose.build`.

The adaptation uses the [liver template](model-composition.md#phases-of-the-liver)
and the composition builder. Phase fractions set independent volumes.
The shared [voxel rules](voxel-volume.md) scale absolute exchange rates and
reference volumes at initialization. Concentrations, rate constants and
kinetic parameters per litre retain their units and values. The equations
determine lipid volume from stored triglycerides, so the template reserves
no fixed lipid fraction. Glucose cytosol and mitochondria share hepatocyte
space. The LiMAx bicarbonate reservoir has no tissue phase.

## Upstream issues to track

The [pinned pkdb_models revision](https://github.com/matthiaskoenig/pkdb_models/tree/4aa59b463effe7288532ff3cde7b614837d6545f/pkdb_models/models)
supplies all three drug models through flat body files. These are the
interface differences to check when updating that revision.

| Model | Input and readout | Upstream follow-up |
| --- | --- | --- |
| Acetaminophen | `[Cpl_apap]`, `[Cti_apap]`, `C_napqi_adducts` | The liver has merged tissue and no necrosis trigger or uptake derivative. Confirm the injury and tangent interface before using either in a coupling. |
| ICG | `[Cpl_icg]`, `[Cic_icg]`, `[Cbile_icg]` | Bilirubin inhibition uses the parameter `C_bilirubin`. Confirm how a time-varying plasma bilirubin field should drive this parameter. |
| Gadoxetate | `[Cpl_ged]`, `[Cic_ged]`, `[Cbile_ged]` | Both standalone and body-derived sources exist. Check their parameterization and provenance before switching the source. The importer prioritizes the flat body. |

The ICG and gadoxetate models at that revision lack explicit basolateral and
apical membrane compartments. Track membrane annotations upstream. The
importer keeps the transport reactions and removes gut drainage, so a host
that needs biliary outflow must supply it.

## Liver of the PBPK library

In a flat body model the liver is the elements with the prefix `LI__` and
what they read from the body. The importer keeps the reactions of the liver
with the species, compartments, parameters and rules they depend on, removes
the prefix and removes the rest of the body. The liver is in the units of the
package (`min`, `mmole`, `litre`).

### Volumes and phases

The volumes of the liver keep their ids and map onto the phases of a voxel.
The suggestion of the mapping finds them by their names and annotations:

| Volume | Meaning | Species | Phase |
| --- | --- | --- | --- |
| `Vpl` | Plasma, `Vli * f_vas_li * (1 - HCT)` in the body. | `Cpl_<s>` | `plasma` |
| `Vbc` | Erythrocytes, of a substance with kinetic erythrocytes. | `Cbc_<s>` | `erythrocyte` |
| `Vis` | Interstitium, `Vli * f_int_li * f_functional`. | `Cis_<s>` | `interstitial_fluid` |
| `Vic` | Cells, `Vli * (1 - f_vas_li - f_int_li) * f_functional`. | `Cic_<s>` | `hepatocyte` |
| `Vbile` | Bile, a compartment of the body. | `Cbile_<s>` | `bile` |
| `Vti` | Merged tissue, interstitium and cells as one volume. | `Cti_<s>` | Subdivided into `Vis` and `Vic`, or `hepatocyte`. |
| `Vor` | Flow limited organ, blood and tissue as one volume. | `Cor_<s>` | `hepatocyte`, not sized. |
| `Vpl_<s>` | Capacity of the blood of the substance `<s>` as plasma. | `Cpl_<s>` | `plasma`, not sized. |
| `Vbaso`, `Vapical` | Basolateral and apical membrane of the hepatocytes, areas of 1 m2. | none | No phase. |

The library builds for every substance the parts it needs, so one liver can
have substances in the cells, in the merged tissue and in the flow limited
organ.

In the body every volume is calculated from the liver volume `Vli` and its
fractions. In the imported liver the volumes are constants with the sizes
they have in the body, so that the fraction of a phase can size them (see
[Phases of the liver](model-composition.md#phases-of-the-liver)). What the
body calculates the volumes from follows them instead:

- **Liver volume.** `Vli` scales the rates of the liver (`Vmax * Vli`,
  `PS_vas = k_vas * Vli`). It follows the cells:
  `Vli = Vic / ((1 - f_vas_li - f_int_li) * f_functional)`. In a liver without
  cells it follows the merged tissue,
  `Vli = Vti / ((1 - f_vas_li) * f_functional)`. The capacity of the liver
  therefore changes with the hepatocytes of a voxel.
- **Merged tissue.** In a liver with cells `Vti = Vis + Vic`, an assignment
  rule: `Vti` is mapped onto its parts. In a liver without cells `Vti` is
  the constant volume of the tissue and maps onto the hepatocytes, which
  stand for interstitium and cells.
- **Flow limited organ.** `Vor = Vli`, as in the body. It follows the liver
  volume and no phase sizes it.
- **Capacity of the blood.** With erythrocytes in equilibrium the plasma
  species of a substance carries its blood: it is in `Vpl_<s>`, in the body
  `Vli * f_vas_li * BP_<s>`. This is no physical volume. It follows the
  plasma, `Vpl_<s> = Vpl * BP_<s> / (1 - HCT)`, and no phase sizes it. Its
  species are plasma concentrations, so it maps onto the plasma.
- **Membranes.** A liver with explicit cell membranes can use `Vbaso` and `Vapical`, in which the transports across them are
  located. They are imported when the model has them and are no phase
  volume. The models of pkdb_models do not have them yet.

The [voxel reference](voxel-volume.md) scales the constant volumes and the
constant rates and volumes among the parameters. What an initial assignment
calculates follows them.

### Blood flow

The reactions which carry a substance with the blood into and out of the
liver (`J_in_*`, `J_out_*`, `J_shunt_*`) are removed with the blood pools of
the body. The perfusion is the task of the tissue: it exchanges with the
plasma species `Cpl_<s>`, or with `Cor_<s>` of a flow limited substance. The
manifest lists the removed reactions (`removed.flows`).

### Bile

The bile `Vbile` is a compartment of the body (0.058 l) which the liver
secretes into. In the body the gut drains it (`J_bile_<s>`, with `k_bile`
into the duodenum or the feces). The imported liver keeps `Vbile` and its
species and not the drain: what the cell exports into the bile stays in it,
and there is no enterohepatic circulation. This is what the liver submodels
do with `Vbi`. A single point therefore accumulates what it secretes. The
drainage of the bile is a transport of the tissue, like the blood flow. The
manifest lists the removed drains (`removed.reactions`).

A reaction of the liver may leave the liver through the bile alone. The
importer refuses a reaction into another compartment of the body.

### Inputs of the body

A parameter the liver reads from the body, such as the hematocrit, a
fraction unbound or the functional fraction of the liver, is a constant with
the value it has in the body at the start of a simulation. The parameters of
the liver itself keep their initial assignments, so `K_int_pls_<s>` still
follows `fu_<s>`.

A parameter of the body which changes in time stays with its rules if it
follows the liver alone, such as the induction of CYP2E1 by ethanol in the
liver (`chlorzoxazone_liver`) or the inactivation of CYP2C19
(`omeprazole_liver`). Otherwise it is held at its value at the start and the
manifest lists it (`frozen`): the liver volume of a model with a changing
body weight (`dulaglutide_liver`), or a fraction unbound which follows the
blood of the body (`fu_lng` of `ethinylestradiol_liver`).

A species which the body starts in a steady state with its blood starts with
that concentration (`creatinine_liver`).

The importer checks every imported liver against its body: the parameters,
the compartments and the initial concentrations of the species have the
values of the body, to a relative tolerance of 1e-9.

### Livers without a metabolism

A liver into which the substances only distribute has neither a metabolism
nor a transport and is not imported. The manifest lists it with the reason
(`excluded`): `hctz_liver`, `inulin_liver`, `liraglutide_liver`,
`lisinopril_liver` and `lixisenatide_liver`.

## Liver submodels

A liver submodel is taken as it is, in the units of the package, with one
change. The compartments of the feces (`Vfeces`) and of the intestinal lumen
(`Vlumen`, `Vduodenum`), their species and the reactions with one of them
are removed, and with them what only they use: parameters, rules and ports.
The bile (`Vbi`) stays a phase of the model: what the cell exports into the
bile stays in it, and there is no enterohepatic circulation. The volumes are
`Vext` (plasma), `Vli` (cells) and `Vbi` (bile).

The translation relies on two conventions of the liver submodels of
pkdb_models, checks them, and does not import a model which breaks one:

- **Through the bile.** The cell exports into the bile, and only the bile
  into the feces or the lumen (`<x>` to `<x>_bi`, then `<x>_bi` to
  `<x>_feces` or `<x>_lumen`). A reaction from the cell straight out of the
  liver would take its elimination out of the cell when it is removed, so
  the importer refuses it: route it through the bile in pkdb_models.
- **Membranes.** Every liver submodel has the basolateral membrane `Vbaso`
  and the apical membrane `Vapical`, each with an area of 1 m2. No rate
  depends on the area.

A model which still depends on a removed element, e.g. a kept reaction whose
rate names a species of the feces, is not imported either.

## Reading and writing

The importer reads, translates, validates and writes a model with the comp
API of [sbmlsim-core](https://github.com/matthiaskoenig/sbmlsim-core)
(`sbmlsim_core.sbml.CompDocument`), libsbml is not used:
`remove_with_dependents` removes elements with what depends on them and
refuses a removal on which a kept element depends, and `remove_id_prefix`
removes the prefix of the liver. The values of a body are read with the
engine of sbmlsim. A model is written with its math as the source states it,
and in SBML Level 3 Version 2, to which a model of Version 1 is converted.

A model which cannot be translated is reported and keeps its last import.

## Synchronization

pkdb_models is used from a checkout. The importer reads it from `--source`,
from the environment variable `PKDB_MODELS`, or from `../pkdb_models` next to
this repository:

```bash
uv run python -m voxstrata_models.pkdb sync            # write what is new or changed, remove what is gone
uv run python -m voxstrata_models.pkdb sync --check    # report the changes, write nothing; exit code 1 if there are any
uv run python -m voxstrata_models.pkdb sync --models icg_liver,caffeine_liver
uv run python -m voxstrata_models.pkdb list            # the imported models, what drains their bile, and the excluded ones
```

A synchronization is repeatable: a second run changes nothing. It writes
`<model>.xml` and `manifest.json`, which holds the commit of pkdb_models and,
for every model, the layout, the path and the hash of its source and what
the translation removed and froze, and the models without a liver to import
with the reason. Commit the changes of a synchronization.

`tests/pkdb` tests the translation and the synchronization on small models,
and that every imported model composes and simulates, and that every liver
of the library maps onto the phases of the liver and does not depend on the
size of its voxel. If the checkout of pkdb_models is at the commit of the
manifest, it also checks that the tracked models are what the importer
writes.
