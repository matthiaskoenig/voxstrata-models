# Model composition, phases and fields

A composition combines library models into one SBML model through the SBML
`comp` package, maps the compartments of that model onto the phases of a
voxel and declares the fields which set its inputs. The package provides the individual models and
adaptors. The test suite builds two compositions from JSON fixtures under
`tests/data/compose/` and compares their simulations with reference data.

- `fat/models/droplets_iri_liver.composition.json`
- `fat/models/droplets_spt_liver.composition.json`

`voxstrata_models.compose` builds a composition in four steps:

1. Build each instance's model from the library, before voxel scaling.
2. Assemble a comp document: one model definition and one submodel per
   instance, and one element of the top model per join. The submodels are
   equal members of the top model: no submodel is joined to another one.
3. Check and flatten it and restore the ids. An element of an instance
   keeps its id unless its instance has a prefix. A joined element gets the id of its join. Two
   elements which flatten to one id are an error.
4. Apply the [voxel reference](voxel-volume.md) to the flat model and check
   the final SBML, phase mapping and fields.

The comp document is a `CompDocument` of
[sbmlsim-core](https://github.com/matthiaskoenig/sbmlsim-core)
(`sbmlsim_core.sbml`), which assembles, checks, validates and flattens it and
removes the prefixes `<instance>__` of the flattening from the ids of the flat
model. The models of the instances and the flat model are `CompDocument`s as
well, on which the joins, the phases, the fields and the voxel reference
work: `Built.comp` is the comp document and `Built.flat` the flat model of
SBML core. libsbml is not used, so the flat model has the math of its members
as they state it, for example the nested product `a * b * (c * d)` of a
kinetic law. The flat model is written as the flattening states it, without
the indentation of a model a factory writes.

## Library and ports

`voxstrata_models.compose.LIBRARY` lists the composable models. Each has an
id `<package>.<model>`, a short name, a description and a class (`Kind`):

| Class | Meaning | Examples |
| --- | --- | --- |
| `metabolism` | Biochemistry and transport of substances in a cell. | `fat.fat_liver`, `fat.droplets_liver`, `iri.iri_liver`, `spt.spt_liver`, `pkdb.acetaminophen_liver`, `pkdb.gdeobdtpa_liver`, `pkdb.icg_liver` |
| `adaptor` | Coupling of two specific models which a join cannot express. | `fat.beta_oxidation_atp` |
| `block` | A generic, reusable building block parametrized by the ids it joins. | `blocks.necrosis_combine`, `blocks.transport`, `blocks.conversion`, `blocks.decay` |

Adaptors and blocks couple other models. Their copies of elements which other
models define are placeholders, so their definitions never win an automatic
join and are not compared. An adaptor holds the rules of one coupling, for
example the ATP and the oxygen of the beta-oxidation of the droplets in the
energy metabolism of iri (`fat.beta_oxidation_atp`).

The liver models of pkdb_models are metabolism models of the library,
`pkdb.<model>`, see the [import](pkdb-import.md).

### Blocks

A block (`voxstrata_models.compose.blocks`) is built from the `args` of its
instance. The args name the species and compartments it joins, which are
placeholders of the same id, and the id of its reaction. The parameters of a
block carry the reaction id as prefix, so two instances with different
reaction ids do not collide. The units are those of the cell models: mmole,
litre and min. Every arg but `causes` has a default.

| Block | Args (defaults) | Equation | Parameters |
| --- | --- | --- | --- |
| `blocks.necrosis_combine` | `causes`, at least two | `necrosis_trigger = 1 - (1 - necrosis_cause_<c1>) * (1 - necrosis_cause_<c2>) * ...` | none |
| `blocks.transport` | `outer` (`S_ext`), `inner` (`S`), `outer_compartment` (`Vext`), `inner_compartment` (`Vli`), `reaction` (`TRANSPORT`) | `J = <reaction>_k * (outer - inner)` | `<reaction>_k`, a volume flow in l/min |
| `blocks.conversion` | `substrate` (`S`), `product` (`P`), `compartment` (`Vli`), `reaction` (`CONVERSION`) | `v = <reaction>_Vmax * compartment * substrate / (<reaction>_Km + substrate)` | `<reaction>_Vmax` in mmole/min/l, `<reaction>_Km` in mM |
| `blocks.decay` | `species` (`T`), `compartment` (`Vli`), `reaction` (`DECAY`) | `v = <reaction>_k * compartment * species` | `<reaction>_k` in 1/min |

The rates are in mmole/min, the species are concentrations. The instance
`{"id": "decay", "model": "blocks.decay", "args": {"species": "T"}}` next to
`spt.spt_liver` adds the reaction `DECAY` to the ODE of `T`.

The board offers connection points for compartments, species, parameters,
reactions and function definitions. A constant parameter is an input.
A rule, initial assignment or reaction can make a parameter an output.

An SBML comp port publishes a connection point under a stable name. The editor
shows existing ports from the library and lets you add ports to a working copy
or to the top model. Replacements use a port reference when available.
The [connector controls](#sbml-comp-connectors) also support deletions by port.

A port carries the annotations of its element. The editor suggests joining two
species which are the same substance (`BQB_IS`) in joined compartments.

## Format

```json
{
  "schema": "voxstrata.model-composition/1",
  "id": "droplets_spt_liver",
  "name": "Lipid droplets of the liver coupled with SPT",
  "notes": "Markdown notes of the flat model.",
  "instances": [
    {"id": "droplets", "model": "fat.droplets_liver"},
    {"id": "spt", "model": "spt.spt_liver"},
    {"id": "necrosis", "model": "blocks.necrosis_combine", "args": {"causes": ["fat", "spt"]}}
  ],
  "auto_join": "equal",
  "joins": [
    {"id": "Vext", "keep": "droplets"},
    {"id": "Vcell", "members": ["droplets.Vcell", "spt.Vli"], "keep": "droplets"},
    {"id": "necrosis_trigger", "keep": "necrosis"}
  ],
  "phases": [
    {"id": "plasma", "phase_key": "plasma", "fraction": "f_voxel_ext"},
    {"id": "hepatocyte", "phase_key": "hepatocyte"},
    {"id": "lipid", "phase_key": "lipid"}
  ],
  "mapping": {"Vext": "plasma", "Vcell": "hepatocyte", "Vfat": "lipid", "Vli": ["Vcell", "Vfat"]}
}
```

| Field | Meaning |
| --- | --- |
| `id` | The id of the composition, which is the SBML id of the flat model and the key of the model in a voxel. It is given by the user and is not the id of the model of an instance (code `id`). |
| `instances` | Submodels in precedence order. `args` are passed to a parametrized model, such as a block. |
| `instances[].prefix` | Optional namespace for private symbols. A prefix of `zone` gives `zone__S`. Explicit joins take precedence. |
| `instances[].ports` | Maps additional public port IDs to local element IDs. |
| `instances[].deletions` | Local elements, port references, rules and initial assignments to remove from this instance. |
| `joins` | Each join defines a top element with an ID, optional `members` of the form `instance.symbol`, a defining instance (`keep`) and a `replacement` mode. Omitting members selects instances with the matching symbol. A single member renames a symbol. A species join brings along its kept compartment. |
| `ports` | Maps top port IDs to join IDs or `instance.symbol` targets. A private target uses a nested SBML reference. |
| `Vvoxel` | Optional total voxel volume in litres. Enter a finite positive value in **Top model**, or clear it for [automatic sizing](voxel-volume.md). |
| `auto_join` | Ids which several unprefixed instances share, and which no join names, are joined automatically. `equal` requires equal definitions; notes, annotations, metaids and SBO terms do not count. `first` keeps the definition of the first instance. |
| `phases` | The phases of the composed model, with a key of the [phase catalog](phase-keys.md) and the symbol of their voxel fraction. A `value` is the predefined voxel fraction of the phase, see [Phases of the liver](#phases-of-the-liver). `part_of` names the phase a phase takes its volume from. `states` maps the states of its cells onto symbols of the flat model, see [States of the cells](#states-of-the-cells). |
| `phase_source` | A `voxstrata.composition/1` file, relative to the composition. Its material and group pools are phases too. |
| `mapping` | Maps each flat compartment id to a phase, to the list of the compartments it is subdivided into, or to `null` if the compartment is no phase volume. A subdivided compartment is the sum of its parts, which carry the phases: `Vli` of the fat models is `["Vcell", "Vfat"]`. Every litre compartment except `Vvoxel` must be listed. |
| `pbpk` | Optional [whole-body model and organ geometries](pbpk.md). |
| `domain_library` | Optional [domain library](#domain-library) ID. It selects a geometry and its available labels. |
| `domains` | Selects tissue regions and trees. Each value is either `null` for automatic assignment or a list of phase IDs. See [Domain selection](#domain-selection). |
| `fields` | External numerical information of a voxel which sets inputs of the flat model, see [Fields](#fields). |
| `layout` | The board stores card positions under `wiring`. Older files can still include a view preference. |

The JSON Schema of the format is
`src/voxstrata_models/data/model_composition.schema.json`. Python checks the
same rules and reports each problem as a message with a `level` (`error` or
`warning`), a `code`, the `message` and a `target`:

| Code | Problem |
| --- | --- |
| `unknown-model` | The model is not in the library. |
| `model-args` | The model cannot be built from the arguments of the instance. |
| `duplicate-instance` | Two instances have one id. |
| `unknown-instance` | No instance has the id. |
| `unknown-element` | The model of the instance has no element with that id. |
| `unknown-keep` | The kept instance is not a member of the join. |
| `empty-join` | No instance has an element of the join. |
| `joined-twice`, `member-twice` | An element is a member of two joins, or two members of a join are of one instance. |
| `differs` | The instances define a shared id differently. |
| `id-collision` | An element of an instance has the id of a join, or elements of different instances which are not joined get one id in the flat model. |
| `unmapped` | A volume is not in the mapping. |
| `unknown-phase` | The mapping names a phase which does not exist. |
| `unknown-compartment` | The mapping names a compartment which is not in the flat model. |
| `unknown-part` | A part of a subdivided compartment is no volume of the flat model. |
| `phase-key` | The phase key is not in the catalog. |
| `phase-value` | The parts of a phase take more than its value (an error), several compartments are mapped onto a phase with a value, or only some of the phases have a value (warnings). |
| `phase-fraction` | The fraction symbol of a phase is not in the flat model (a warning). |
| `phase-source` | The phase source cannot be read. |
| `deletion` | A join or top port needs a deleted symbol. |
| `flat-sbml` | The flat model fails validation after the voxel reference is added. |
| `flatten` | The comp document cannot be assembled (e.g. a join whose members are of classes which cannot replace each other, which the document refuses as the replacement is added), has a reference which does not resolve, is not valid or cannot be flattened. |
| `field`, `field-id`, `duplicate-field` | A field is malformed, its id is no SBML id, or two fields have one id. |
| `unknown-target` | A field sets an id which is not in the flat model. |
| `field-target` | A field sets an element which is no constant parameter or species, or which a rule or an initial assignment sets. |
| `bound-twice` | Two fields set one element. |
| `field-range` | The min of a field is above its max, or its default is outside them. |
| `field-unit` | A field and the parameter it sets have different units (a warning). |
| `field-unbound` | A field sets no element (a warning). |

## Phases of the liver

A typical voxel of liver parenchyma is the blood of the sinusoids as plasma and
erythrocytes, the interstitial fluid of the space of Disse, hepatocytes and
bile. The `liver` template of the
[phase catalog](phase-keys.md#typical-composition-of-the-liver) has these five
phases with predefined voxel fractions from the stereology of the liver
(0.058, 0.048, 0.049, 0.78 and 0.004), and a new composition of the editor
starts with them. The rest of the voxel are the cells which are no
hepatocytes, which have no phase.

The `value` of a phase sizes the compartment which is mapped onto it: the
compartment takes the fraction as its size before the flat model is scaled to
its voxel, so the fractions of the typical liver replace the sizes the
submodels come with. This holds for one constant compartment per phase. A
compartment which a rule calculates keeps its rule.

A model need not have a compartment for every phase: a liver model without
erythrocytes and interstitial fluid leaves these phases without a compartment
and maps its extracellular compartment onto the plasma. The liver of the PBPK
library has a volume for every phase a substance needs (`Vpl`, `Vbc`, `Vis`,
`Vic`, `Vbile`), see the [import](pkdb-import.md#volumes-and-phases). When every phase a
compartment is mapped onto has a value, the sizes are fractions of a voxel of
one litre before [volume scaling](voxel-volume.md). The input `Vvoxel` sets the actual size and `f_voxel_ext` stays the fraction of the phase.
Otherwise the reference voxel is the sum of the volumes of the model.

A further phase is a part of another: the lipid is a part of the hepatocytes
(`"part_of": "hepatocyte"`). The value of a phase includes its parts, so a
part with a value takes its volume from the phase and adds nothing to the
voxel: with 0.08 lipid the hepatocytes without lipid are 0.70.

The liver volume `Vli` of a model with fat is subdivided the same way, into
the hepatocytes without lipid `Vcell` and their lipid `Vfat`
(`Vli = Vcell + Vfat`). The species of the cell are in `Vcell`, so the lipid
does not dilute them. `Vli` is mapped onto its parts, `Vcell` onto the
hepatocytes and `Vfat` onto the lipid. In the fat models the lipid is a
variable of the model and grows on top of the reference voxel.

### States of the cells

The cells of a phase can be in a state other than healthy. A state is no model
and no phase of its own: the cell model has a symbol which is the fraction of
the phase in the state, between 0 and 1, and its equations change with it, as
with `necrosis` of the cell models. The phase names these symbols by the
catalog state, for example `necrotic`.

```json
{"id": "hepatocyte", "phase_key": "hepatocyte", "states": {"necrotic": "necrosis"}}
```

In **Phases**, select a cell phase and open **Cell states** in the inspector.
Choose a state and a model parameter or species that represents its fraction.
Use a dimensionless fraction from 0 to 1. The inspector shows the defining
rule when available. Change the symbol to reassign it or remove the mapping
to stop tracking that state. Saving the composition preserves the mapping.
The model equations still determine how the state changes.

What is in no state is healthy. A visualization of a voxel reads the symbols
of the states and the colors of the catalog (`phases.states`). A state which
is unknown is an error, a symbol which is no element of the flat model a
warning (`phase-state`).

### Matching by name and annotation

The editor applies `defaults` from `composition.build` when a model or phase
is added. These include unambiguous annotation matches and structural
subdivisions. A manual mapping, explicit exclusion or deliberate unmap
survives rebuilding. Undoing the addition also undoes its defaults. The
editor saves accepted mappings in the composition. Opening an existing file
does not remap it.

The service suggests the mapping of the compartments which are not mapped yet
(`suggestions` of `composition.build`): a compartment is matched with the
phase keys by its name and its annotations, and a compartment which a rule
calculates as the sum of other compartments is subdivided into them. Only a
key the composition has exactly one phase of is suggested. Without a phase of
the best key a broader one stands in, the plasma for the blood of a PBPK
liver, but no key which only shares a word.

## Fields

A field is external numerical information of a voxel, which a study supplies
for every voxel: the position of the voxel in the lobulus, the amount of a
protein from a staining, an initial concentration from an image. The
composition declares the field and the inputs of the flat model it sets. A
field sets its targets once, at the start of a simulation:

- a constant parameter, which no rule and no initial assignment sets, takes the value;
- a species which no rule sets takes it as its initial concentration, or as its
  initial amount if the species is in amounts.

```json
"fields": [
  {
    "id": "position",
    "name": "lobular position",
    "description": "Position of the voxel in the lobulus, from the periportal (0) to the perivenous (1) end.",
    "unit": "dimensionless",
    "default": 0.5,
    "min": 0.0,
    "max": 1.0,
    "targets": ["position"]
  }
]
```

`unit` is an SBML unit id. `default` is the value of a voxel without a value of
its own. `min` and `max` bound the values. `droplets_spt_liver` has the fields
`position` and `protein`, which set `position` and `protein_ext` of SPT.

`field_changes` gets the changes a point of the flat model takes for the
values of a voxel:

```python
from voxstrata_models.common import simulation
from voxstrata_models.compose import build, field_changes, load

composition = load(path)
built = build(composition, path.parent)
point = simulation.load_sbml(built.flat.to_xml())
changes = field_changes(composition, built.flat, {"position": 0.2})
simulation.set_values(point, changes)  # {"position": 0.2, "protein_ext": 0.5}
```

A field without a value takes its default. A value of an unknown field, a
value outside the range of its field and a field without a value or default
raise a `ValueError`.

## Necrosis

Every cell model has its own cause, `necrosis_cause_<package>`, and the
trigger `necrosis_trigger := necrosis_cause_<package>`. A composition joins
`necrosis_trigger` onto the block `blocks.necrosis_combine`. The block
combines the causes, `1 - (1 - c1) * (1 - c2) * ...`, so the cell dies from
any of them.

## Building

Use the command line to validate a composition and build its flat SBML
model in an output directory of your choice.

```bash
uv run python -m voxstrata_models.compose library
uv run python -m voxstrata_models.compose inventory iri.iri_liver
uv run python -m voxstrata_models.compose equations spt.spt_liver
uv run python -m voxstrata_models.compose validate tests/data/compose/fat/models/droplets_spt_liver.composition.json
uv run python -m voxstrata_models.compose build tests/data/compose/fat/models/droplets_spt_liver.composition.json -o out --comp
```

`--comp` also writes the comp document `<id>_comp.xml`, the hierarchical
model before flattening. `equations` prints the ODE system of a library model
(`--args` as JSON) or of the flat model of a composition as markdown.

From Python:

```python
from pathlib import Path

from voxstrata_models.compose import build, load, write

path = Path("tests/data/compose/fat/models/droplets_spt_liver.composition.json")
built = build(load(path), path.parent)
assert not built.errors, built.errors
write(built, Path("out"), comp=True)
```

## Editor

The editor opens the tissue board. **Run** starts [small native simulations](voxel-transport.md)
and reopens saved results. The file picker hides [PBPK compositions](pbpk.md).

The editor combines model composition, phase assignment, domain selection and
field binding on one board. Use the toolbar to zoom to a group of cards.
**Fit entire board** restores the overview. Drag card headers to rearrange
the board. The left dock contains the model library, domain library,
fields and inspector. The colored sections fold and expand independently. Selecting an item
opens its inspector.

- **Models** shows the top model and the instances with their ports. The top
  model lists its elements: one per join, and one per volume of an instance
  which no join names, so that a single model is a member of the top model
  too. Every edge links a port of an instance to the element of the top model
  it is a member of: the instances are equal members, none is joined to
  another. Drag between two ports, or from a port to an element of the top
  model, to join. The top model shows the volumes always and hides its other
  automatic joins until asked. Select a dashed edge or an automatic join in
  the top model and choose **Make manual**. The check on the **auto** badge
  does the same. To confirm every automatic join in one step, click the canvas
  background and choose **Make all joins manual**. Confirmation records the
  current members and the instance supplying the definition. Undo reverses it.
  Both ends of a join list mapped compartments in phase order. Compartments
  on the same phase sort by their shared top-level ID. A single color traces
  each assignment from the instance through the top model to its phase.
  Unassigned compartments and sums of parts follow the mapped compartments.
  Removing a model cleans the top model up: the joins which join nothing any
  more, the renames which kept an element apart from one of its elements and
  the mapping of its volumes go with it. Add a
  model from the library panel, by a drag onto the canvas or with its button.
- **Phases** focuses the top model and the voxel phases. Each litre
  compartment of the composed model except `Vvoxel` has one selector.
  Choose a phase or drag the compartment port to a phase. A colored edge
  shows the assignment. Select the edge to inspect the contributing
  instances, species and size. **Sum of parts** opens the part selection.
  **No phase volume** explicitly excludes a compartment. Deleting a mapping
  leaves the compartment unassigned. Expand **Add a phase** to see unused keys.
  The editor can suggest mappings from names and annotations.
- **Domains** focuses the [domain matrix](#domain-selection). Select the
  regions to include and use the phase columns to edit each region.
- **Fields** opens the input editor in the left dock. Choose **Add field** and then
  **Assign variable**. The options group constant parameters and initial
  species values by their defining instance. Each target uses its top-level
  ID. Choosing a target already bound to another field transfers it. Select
  the field to edit units, range and default value in the inspector.

**New** in the top bar starts a composition from scratch: give it an id and a
folder, then add models, phases and fields and connect them. It starts with
the phases of the typical liver, and with `auto_join` `first`, since the
models of the library differ in the sizes and names of what they share. A composition
without an instance is a draft, which is saved and read but not built: the
build reports `instances` until a model is added. The first save writes the
file.

The **Metabolism** tab groups Fat liver, Lipid droplets liver, IRI liver and
SPT liver under native models. Imported PBPK liver models from pkdb_models
have a separate folder. **Composition tools** contains adaptors and building
blocks. Hover over an SBML identifier while mapping to inspect its SId, name,
units, SBO term and available annotations. Names appear next to IDs. Hovering also shows readable term titles, their IDs and qualifiers. Instance ports show their original
definition. A joined identifier shows the kept definition and its members.

A click on a model shows its preview in the inspector:
the name and description, the SBML id, level, creators and units, the counts
of its elements, its arguments and its notes.

**Equations** opens the equation overview, typeset from the ODE system of
sbmlsim: the ODE system, the rates, the assignment rules and the initial
values, and a table of the symbols. It shows one piece at a time: the composed
model, an instance or a library model. Hover a symbol for its id, name, value
and unit, click it to go to the equation which defines it. The filter narrows
the equations to those which name an id.

Select a model, a join, a phase, a field or an edge and press Delete to
remove it. Delete takes a member out of its join, unmaps a compartment and
unsets an input. The inspector edits the selection and names the comp
construct it produces. The validation bar lists the messages of the service.

Drag the dock edge or focus it and use the arrow keys to change its width.
Double-click the edge to fold the dock. The browser remembers its width and
which sections are open.

Every change is an action of the history: Ctrl+Z and Ctrl+Shift+Z undo and
redo it, and the history menu next to them lists the actions and goes back or
forward to any of them. Moving a card also creates a history entry. Zooming and panning leave the document unchanged. Ctrl+S saves.

To try the editor with the test compositions, copy them into a local
workspace. Edits there leave the reference fixtures unchanged.

```bash
cd editor && npm ci && npm run build && cd ..
mkdir -p build/compositions
cp -R tests/data/compose/fat build/compositions/
uv run python -m voxstrata_models.compose serve --root build/compositions
```

Open `http://127.0.0.1:8765/`; `?path=<composition>` opens a composition.
The server binds to the loopback interface. It reads and writes composition
files only under its root (`--root`, the package by default). For development,
`npm run dev` in `editor/` serves the editor with hot reload and proxies `/rpc`
to the server.

### SBML comp connectors

Open **SBML comp** on the top card or **Comp** on an instance. The scope
selector switches between models. The source documents stay unchanged.

- **Replacements** lists automatic and explicit joins. Choose which instance
  supplies the definition. In `auto` mode, the top model copies the kept
  definition and replaces every member with `replacedElement`. For reactions
  and functions, `replacedBy` retains the local math. You can also choose
  `replacedBy` explicitly for a species, compartment or parameter. The kept
  member then defines the top element. The top element replaces the others.
- **Ports** lists library ports and editable declarations. For example, on
  instance `cell`, set `"ports": {"substrate": "S"}`. On the top model,
  `"ports": {"substrate_out": "cell.S"}` exposes that symbol to a parent.
- **Deletions** lists explicit removals and the rules and initial assignments
  removed automatically from members whose definitions lose a join. Use
  `"TDETOX"` for an element, `"port:detox"` for a port's target,
  `"rule:necrosis"` for a rule or `"initial:S"` for an initial assignment
  if one exists. Removing a port declaration alone keeps the target.

Edit **Prefix** on a model card or click **Use** to accept its suggestion.
The editor suggests a unique prefix for each additional copy. Changing a
prefix makes existing automatic joins involving that instance explicit so
they stay connected. The editor updates mappings, cell states and fields.

Every edit triggers validation. The editor checks the top hierarchy before
flattening and the final SBML after voxel scaling. Unit consistency and
modeling practice checks are excluded. You can save a draft with errors.
**Comp SBML** and **Flat SBML** require a successful build.

### Domain library

In **Domain library**, choose a geometry and click **Load**. Each vessel set
contains parenchyma and four trees. Letters identify the arterial (A), portal
(P), venous (V) and biliary (B) trees. The number in the set name is the
generator size. The library shows the physical edge count for each tree.

| Shape | Available sizes | Example ID |
| --- | --- | --- |
| Pressure channel | 8 × 1 × 1 voxels of 100 µm | `Pressure_channel_8` |
| Cube | 10, 100, 1,000, 10,000, 100,000 | `Cube_quad_1000` |
| Liver | 10, 100, 1,000, 10,000 | `Liver_1000` |
| Rectangle | 10 | `Rectangle_quad_10` |

The pressure channel includes parenchyma only. Loading a vessel set enables
all five labels and retains assignments for shared labels. The supplied geometries have no tumor label. **Undo**
restores the previous geometry and its bindings. **Detach geometry** keeps
the current bindings and makes the full domain list available again.

Drag the preview to rotate it. Click a tree letter to highlight its branches.
These controls only affect the display. The checkboxes in **Tissue domains**
control which trees appear in the model and the exported domain map.
Large previews retain up to 512 connected edges per tree, prioritizing
branches with the most descendants. Coordinates use a common scale across
all four trees. Saving stores the geometry ID and domain selections. The
preview coordinates stay outside the composition.

Cube 10 and Rectangle 10 previews ship with the package. For additional
previews, point `VOXSTRATA_DOMAIN_ROOT` at a directory containing the named
vessel sets. Each set supplies `julia/A_nodes.csv` and `julia/A.lg`, with
matching files for P, V and B. For sets containing only `A.arrow`, `P.arrow`,
`V.arrow` and `B.arrow`, include the optional Arrow reader.

```bash
VOXSTRATA_DOMAIN_ROOT=/path/to/vessel-sets uv run --with pyarrow \
  python -m voxstrata_models.compose serve --root build/compositions
```

Sets without local coordinates remain available as metadata. The native
trees study supports Rectangle 10 and requires the corresponding simulation
files. Cube and liver sets support assignment and export. See
[voxel transport](voxel-transport.md) for executable study requirements.

### Domain selection

The geometry card connects to the tissue domains supplied by that geometry.
Hover a domain to trace its links to the voxel phases. Each row enables a
domain. Colored dots show its phases. Hover a column icon to see the phase ID.
Click a dot to toggle a binding or drag between a domain and a phase.
Select a link and press **Delete** to remove it.

| Domain | ID | Automatic phase selection |
| --- | --- | --- |
| Liver parenchyma | `parenchyma` | All phases |
| Tumor | `tumor` | All phases, editable separately from parenchyma |
| Arterial, portal and venous trees | `A`, `P`, `V` | Present phases with key `blood`, `plasma` or `erythrocyte` |
| Biliary tree | `B` | Present phases with key `bile` |

**Auto** follows changes to the composition. Editing a phase binding fixes that
row to an explicit list of phase IDs. **Reset** restores automatic selection.
Renaming or removing a phase updates explicit lists. Excluding a domain
removes its entry. Re-enabling it restores the defaults.

For example, the following selection leaves parenchyma and the arterial tree
automatic, assigns two local phases to the tumor and keeps the biliary tree
with no local phase binding. It excludes the portal and venous trees.

```json
{
  "domains": {
    "parenchyma": null,
    "tumor": ["plasma", "hepatocyte"],
    "A": null,
    "B": []
  }
}
```

Omit `domains` to use all available labels, including tumor when no geometry is attached. Use `{}` to select none.
A domain assignment does not change voxel fractions or create a tumor
kinetic model. See [design precedents](../research/simulators.md#editing-tissue-models)
and [transport and export limits](voxel-transport.md).

### Protocol

The editor speaks JSON-RPC 2.0 to the composition service, over
`POST /rpc` or, with `?host=<origin>`, through `postMessage` to a host
page such as the webview of voxstrata Studio. The methods:

| Method | Result |
| --- | --- |
| `library.list` | The library models: `id`, `package`, `kind`, `name`, `description` and `parameters`, the args of a block with a description each. |
| `library.info {model, args?}` | The entry of a model with `kind_description`, the metadata of its SBML (`sbml`: id, name, level, version, SBO term, XHTML notes, creators, created and modified dates), the `counts` of its elements and its model `units`. |
| `library.inventory {model, args}` | The inventory of a model: compartments, species, parameters, reactions, rules and ports. |
| `library.equations {model, args?}` | The equations of a model, see below. |
| `phases.catalog` | The phase keys of the catalog with their colors. |
| `phases.states` | The states of the cells of a phase with their colors. |
| `phases.templates` | The typical phases of a tissue with their voxel fractions and their reference. |
| `pbpk.list` | Compatible flat bodies of the configured pkdb_models checkout. |
| `pbpk.build {pbpk, composition?, path?, archive?}` | Vessel connections, module inputs and outputs, and optional ZIP archive of the system. |
| `domains.library` | Vessel sets, available labels, edge counts and preview availability. |
| `domains.preview {id}` | Normalized 3D segments grouped by tree for a library ID. |
| `domains.catalog` | Domain IDs, names, voxel types and default phase keys. A null key list accepts every phase. |
| `composition.domains {composition, path?, geometry, assignments?}` | Use `custom` without `assignments` to export the board. The native geometries `channel` and `trees` also report study compatibility. |
| `composition.simulate {composition, geometry}` | Run an SPT study and save inputs and native results. |
| `runs.list` | Available geometries, example compositions and completed runs, newest first. |
| `runs.open {id}` | Read a saved result. Add `field`, `time` in seconds and zero-based `depth` to launch Studio. |
| `composition.list` | The composition files under the root. |
| `composition.open {path}` | A composition file. |
| `composition.validate {composition, path?}` | The messages and the phases. |
| `composition.build {composition, path?}` | The messages, the phases, annotation defaults, name-based suggestions for unmapped compartments and the inventory of the flat model. |
| `composition.export {composition, path?}` | Validate and return both hierarchical (`comp`) and flattened (`flat`) SBML strings. |
| `composition.equations {composition, path?}` | The equations of the flat model. |
| `composition.save {path, composition}` | Writes the file. The result is the composition as Python writes it. |

A composition which cannot be read is error `1`, and its `data` holds the
messages.

The equations are those of the reports of sbml4humans, typeset in LaTeX by
`OdeSystem.typeset` of sbmlsim-core (`voxstrata_models.compose.equations`).
`sections` holds the `initial` values, the `assignments`, the rates of the
`reactions`, the `odes`, the `algebraic` rules, the `events` and the
`functions`. Each equation has its `lhs`, its `lines`, its `origin` and the id
of its `variable`. A symbol of a compartment, species, parameter or reaction is
wrapped in `\htmlData{pk=<id>}{...}`, and `symbols` holds the element of each
id: its `id`, `name`, `kind`, `units`, `value` and `constant`. `unsupported`
lists the elements the ODEs leave out, `warnings` the warnings of the export.
