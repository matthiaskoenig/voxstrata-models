# Liver models of pkdb_models

For separate body, liver and kidney modules with live circulation, see
[whole-body and organ models](pbpk.md).

A PBPK model of pkdb_models has a liver with the metabolism and the
transporters of its substances. `voxstrata_models.pkdb` imports every liver
as a metabolism model of the tissue. The imported models are tracked in
`src/voxstrata_models/liver/pbpkpd` and are models of the
[composition library](model-composition.md), `pkdb.<model>_liver`: the editor
lists them under metabolism, with their information and equations.

Every model of pkdb_models is built with the PBPK library of pkpdsim, so its
liver is a part of the flat body model, `<model>_body_flat.xml`, from which
it is imported. This holds for the glucose model and for LiMAx too. A liver
model which a package has next to its body (`gdeobdtpa_liver.xml`, the
zonated livers) is no source. The body of another sex
(`<model>_body_female_flat.xml`) has the same liver with other values and is
not imported.

The import follows one rule: what is outside of the liver is no part of the
tissue. The body, the blood flow through the liver, the feces, the
intestinal lumen and the enterohepatic circulation are removed. The bile
stays a phase of the model.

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
no fixed lipid fraction.

The glucose liver subdivides its cells `Vcell` into the mitochondria,
`Vmito = f_mito_li * Vcell`, and the cytosol, `Vcyto = Vcell - Vmito`. Both map
onto the hepatocytes and follow the cells, whose phase alone sizes `Vcell`.
Glucose and lactate are in plasma, interstitium and cells, the reversible
carriers `GLUT2` and `LACT` exchange them between interstitium and cells,
and the liver clears insulin, glucagon, GIP and GLP-1 from its plasma. The
enzymes of the glucose metabolism have their maximal rates in `mmole/min`
and multiply them by `scale = f_cyto * Vcyto / (1 litre)`, so the adapter
leaves these reference capacities unchanged.

The LiMAx liver has 13C-methacetin and paracetamol in plasma, interstitium
and cells, with CYP1A2 in the cells. 13C-CO2 is a flow limited substance in
the organ `Vorgan`, which follows the liver volume and is sized by no phase.

## Upstream issues to track

The [pinned pkdb_models revision](https://github.com/matthiaskoenig/pkdb_models/tree/57c420096fc5e2178741f6b6c5ec5cdaf5b0fc52/pkdb_models/models)
supplies all three drug models through flat body files. These are the
interface differences to check when updating that revision.

| Model | Input and readout | Upstream follow-up |
| --- | --- | --- |
| Acetaminophen | `[Cpl_apap]`, `[Cti_apap]`, `C_napqi_adducts` | The liver has merged tissue and no necrosis trigger or uptake derivative. Confirm the injury and tangent interface before using either in a coupling. |
| ICG | `[Cpl_icg]`, `[Cic_icg]`, `[Cbile_icg]` | Bilirubin inhibition uses the parameter `C_bilirubin`. Confirm how a time-varying plasma bilirubin field should drive this parameter. |
| Gadoxetate | `[Cpl_ged]`, `[Cic_ged]`, `[Cbile_ged]` | Both standalone and body-derived sources exist. Check their parameterization and provenance before switching the source. The importer prioritizes the flat body. |

The importer locates ICG and gadoxetate transport on the basolateral and
apical surfaces even when the source omits those compartments. An isolated
liver retains bile. Supply biliary outflow in the host if needed.

## Liver of the PBPK library

In a flat body model the liver is the elements with the prefix `LI__` and
what they read from the body. The importer keeps the reactions of the liver
with the species, compartments, parameters and rules they depend on, removes
the prefix and removes the rest of the body. The liver is in the units of the
package (`min`, `mmole`, `litre`).

### Volumes and phases

Native and imported liver models use `Vplasma` for plasma and `Vcell` for
hepatocytes. The importer translates older pkpdsim compartment IDs, including
`Vpl` and `Vic`, and updates their SBML references. The PBPK parameter `Vli`
still scales whole-liver rates. Default phase assignments use ontology terms
and compartment relationships. Interactive suggestions also use names.

| Volume | Meaning | Species | Phase |
| --- | --- | --- | --- |
| `Vplasma` | Plasma, `Vli * f_vas_li * (1 - HCT)` in the body. | `Cpl_<s>` | `plasma` |
| `Verythrocytes` | Erythrocytes, of a substance with kinetic erythrocytes. | `Cbc_<s>` | `erythrocyte` |
| `Vinterstitial` | Interstitium, `Vli * f_int_li * f_functional`. | `Cis_<s>` | `interstitial_fluid` |
| `Vcell` | Cells, `Vli * (1 - f_vas_li - f_int_li) * f_functional`. | `Cic_<s>` | `hepatocyte` |
| `Vbile` | Bile, a compartment of the body. | `Cbile_<s>` | `bile` |
| `Vtissue` | Merged tissue, interstitium and cells as one volume. | `Cti_<s>` | Subdivided into `Vinterstitial` and `Vcell`, or `hepatocyte`. |
| `Vorgan` | Flow limited organ, blood and tissue as one volume. | `Cor_<s>` | `hepatocyte`, not sized. |
| `Vplasma_<s>` | Capacity of the blood of the substance `<s>` as plasma. | `Cpl_<s>` | `plasma`, not sized. |
| `Vbaso`, `Vapical` | Basolateral and apical membrane of the hepatocytes, areas in m². | none | No phase. |

The library builds for every substance the parts it needs, so one liver can
have substances in the cells, in the merged tissue and in the flow limited
organ.

In the body every volume is calculated from the liver volume `Vli` and its
fractions. In the imported liver the volumes are constants with the sizes
they have in the body, so that the fraction of a phase can size them (see
[Phases of the liver](model-composition.md#phases-of-the-liver)). What the
body calculates the volumes from follows them instead, by an assignment rule
and not by an initial assignment: a host such as the voxel engine sizes the
volumes of every voxel after the start, and an assignment rule has the value of
these sizes at every time, where an initial assignment would keep the one of
the sizes at the start.

- **Liver volume.** `Vli` scales the rates of the liver (`Vmax * Vli`,
  `PS_vas = k_vas * Vli`). It follows the cells:
  `Vli = Vcell / ((1 - f_vas_li - f_int_li) * f_functional)`. In a liver without
  cells it follows the merged tissue,
  `Vli = Vtissue / ((1 - f_vas_li) * f_functional)`. The capacity of the liver
  therefore changes with the hepatocytes of a voxel.
- **What reads a volume.** A parameter or a compartment which the body starts
  from a volume by an initial assignment, directly or through the liver volume
  (`PS_vas = k_vas * Vli`, the exchange `PS_<s>` of a substance, a compartment
  inside the cells such as `Vmito`), is an assignment rule with the same
  formula. The start of a species is not changed, and an initial assignment
  which reads no volume stays one.
- **Merged tissue.** A drug in a merged tissue pool needs a compartment
  for its concentration. The standalone model keeps the PBPK sizing formula
  of `Vtissue`, as an assignment rule. When the model also has separate cells and interstitium,
  composition sets `Vtissue = Vinterstitial + Vcell` and maps it to those two
  parts. Otherwise `Vtissue` maps directly to the hepatocyte phase.
- **Flow limited organ.** `Vorgan = Vli`, as in the body. It follows the liver
  volume and no phase sizes it.
- **Capacity of the blood.** With erythrocytes in equilibrium the plasma
  species of a substance carries its blood: it is in `Vplasma_<s>`, in the body
  `Vli * f_vas_li * BP_<s>`. This is no physical volume. It follows the
  plasma, `Vplasma_<s> = Vplasma * BP_<s> / (1 - HCT)`, and no phase sizes it. Its
  species are plasma concentrations, so it maps onto the plasma.
- **Membranes.** Transport between `Vinterstitial` and `Vcell` uses `Vbaso` (basolateral).
  Transport between `Vcell` and `Vbile` uses `Vapical` (canalicular). The
  importer preserves source areas and supplies a 1 m² reference area when
  missing. This metadata leaves kinetic laws and voxel fractions unchanged.

The [voxel reference](voxel-volume.md) scales the constant volumes and the
constant rates and volumes among the parameters. What an assignment rule or
an initial assignment calculates follows them.

### Blood flow

The reactions which carry a substance with the blood into and out of the
liver (`J_in_*`, `J_out_*`, `J_shunt_*`) are removed with the blood pools of
the body. The perfusion is the task of the tissue: it exchanges with the
plasma species `Cpl_<s>`, or with `Cor_<s>` of a flow limited substance. The
manifest lists the removed reactions (`removed.flows`).

### Bile

For the coupled model, see [biliary drainage and meals](pbpk.md#biliary-tree-and-meals).

The bile `Vbile` is a compartment of the body (0.058 l) which the liver
secretes into. In the body the gut drains it (`J_bile_<s>`, with `k_bile`
into the duodenum or the feces). The imported liver keeps `Vbile` and its
species and not the drain: what the cell exports into the bile stays in it,
and there is no enterohepatic circulation. A single point therefore
accumulates what it secretes. The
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
blood of the body (`fu_lng` of `levonorgestrel_liver`).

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

Standard OSP studies supply `pkdb_models/osp/<id>/study.json` and
`models/<id>_body_flat.xml` in the same study directory. A main-package
model takes precedence for duplicate IDs. Distribution-only livers appear
under exclusions. The manifest records a checksum for each imported body.
Optional OSP bodies are local build outputs. Synchronizing without them
preserves existing exports. When a study registry is available, synchronization
removes exclusions for packages that have left the registry.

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
for every model, the path and the hash of its source and what
the translation removed and froze, and the models without a liver to import
with the reason. Commit the changes of a synchronization.

`tests/pkdb` tests the translation and the synchronization on small models,
and that every imported model composes and simulates, maps onto the phases
of the liver and does not depend on the size of its voxel. If the checkout of pkdb_models is at the commit of the
manifest, it also checks that the tracked models are what the importer
writes.
