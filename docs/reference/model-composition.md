# Model composition, phases and fields

A composition combines library models into one SBML model through the SBML
`comp` package, maps the compartments of that model onto the phases of a
voxel and declares the fields which set its inputs. The package provides the individual models and
adaptors. The test suite builds three compositions from JSON fixtures under
`tests/data/compose/` and compares their simulations with reference data.

- `fat/models/droplets_iri_liver.composition.json`
- `fat/models/droplets_spt_liver.composition.json`
- `hcc_ged/models/hcc_ged.composition.json`

`voxstrata_models.compose` builds a composition in four steps:

1. Build each instance's model from the library, before voxel scaling.
2. Assemble a comp document: one model definition and one submodel per
   instance, and one element of the top model per join. The submodels are
   equal members of the top model: no submodel is joined to another one.
3. Check and flatten it and restore the ids. An element of an instance
   keeps its id, and a joined element gets the id of its join. Two
   elements which flatten to one id are an error.
4. Apply the [voxel reference](voxel-volume.md) to the flat model and check
   the phase mapping and the fields.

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

| Class | Meaning | Models |
| --- | --- | --- |
| `metabolism` | Biochemistry and transport of substances in a cell. | `acetaminophen.apap_liver_minimal_11`, `fat.fat_liver`, `fat.droplets_liver`, `gdeobdtpa.gdeobdtpa_liver`, `icg.icg_liver`, `iri.iri_liver`, `spt.spt_liver`, `spt.spt_liver_tumor` |
| `tissue` | Populations, growth and volume fractions of the voxel. | `tumor_growth.tumor_growth_liver`, `hcc.hcc_lenvatinib`, `hcc_exclusive.hcc_exclusive`, `hcc_vascular.hcc_vascular` |
| `adaptor` | Coupling of two specific models which a join cannot express. | `fat.beta_oxidation_atp`, `hcc_ged.identity_transport` |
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

Ports are not declared. They come from the inventory of a model:

- every compartment and species is a port;
- a constant parameter is an input;
- a parameter which a rule, an initial assignment or a reaction changes is an output.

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
| `joins` | Each join is one element of the flat model, and it replaces the elements of its `members` (`<instance>.<id>`). By default, the members are every instance with an element of that id. The element of the top model is a copy of the element of the `keep` instance and replaces the element of every member alike (comp `replacedElement`). The rules and initial assignments of the element are deleted in every member but the `keep` instance, whose rules define the element. A reaction or a function definition cannot be copied into the top model, there the element of the `keep` instance replaces a placeholder (`replacedBy`). A join with one member renames an element. A joined species brings its kept compartment into the join. |
| `auto_join` | Ids which several instances share, and which no join names, are joined automatically. `equal` requires equal definitions; notes, annotations, metaids and SBO terms do not count. `first` keeps the definition of the first instance. |
| `phases` | The phases of the composed model, with a key of the [phase catalog](phase-keys.md) and the symbol of their voxel fraction. A `value` is the predefined voxel fraction of the phase, see [Phases of the liver](#phases-of-the-liver). `part_of` names the phase a phase takes its volume from. `states` maps the states of its cells onto symbols of the flat model, see [States of the cells](#states-of-the-cells). |
| `phase_source` | A `voxstrata.composition/1` file, relative to the composition. Its material and group pools are phases too (`hcc_ged`). |
| `mapping` | Maps each flat compartment id to a phase, to the list of the compartments it is subdivided into, or to `null` if the compartment is no phase volume. A subdivided compartment is the sum of its parts, which carry the phases: `Vli` of the fat models is `["Vcell", "Vfat"]`. Every litre compartment except `Vvoxel` must be listed. |
| `fields` | External numerical information of a voxel which sets inputs of the flat model, see [Fields](#fields). |
| `layout` | Node positions and the active view of the editor. Python ignores it. |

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
one litre and `Vvoxel` is 1, so `f_voxel_ext` is the fraction of the phase.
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
variable of the model and grows on top of the reference voxel; in
acetaminophen it is a constant volume which a value sizes.

### States of the cells

The cells of a phase can be in a state other than healthy. A state is no model
and no phase of its own: the cell model has a symbol which is the fraction of
the phase in the state, between 0 and 1, and its equations change with it, as
with `necrosis` of the cell models. The phase names these symbols by the
states of the catalog (`necrotic`, `tumor`):

```json
{"id": "hepatocyte", "phase_key": "hepatocyte", "states": {"necrotic": "necrosis"}}
```

What is in no state is healthy. A visualization of a voxel reads the symbols
of the states and the colors of the catalog (`phases.states`). A state which
is unknown is an error, a symbol which is no element of the flat model a
warning (`phase-state`).

### Matching by name and annotation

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

`editor/` is a Vue 3 and Vue Flow app that edits a composition in three
workspaces of one document. Each workspace has its own panel on the left:

- **Models** shows the top model and the instances with their ports. The top
  model lists its elements: one per join, and one per volume of an instance
  which no join names, so that a single model is a member of the top model
  too. Every edge links a port of an instance to the element of the top model
  it is a member of: the instances are equal members, none is joined to
  another. Drag between two ports, or from a port to an element of the top
  model, to join. The top model shows the volumes always and hides its other
  automatic joins until asked, the edges of automatic joins are dashed. The
  instances and the top model list their elements in one order, by kind and
  by the id of the element of the top model, so that the edges cross least.
  Removing a model cleans the top model up: the joins which join nothing any
  more, the renames which kept an element apart from one of its elements and
  the mapping of its volumes go with it. Add a
  model from the library panel, by a drag onto the canvas or with its button.
- **Phases** shows the phases as rounded regions of a voxel, tinted in the
  color of their phase key, apart from the model cards. The compartments of
  the flat model are chips on their phase, on "No phase volume" or on
  "Unmapped". Drag a chip to map it. Edges link the instances to the
  compartments they contribute. A dashed edge marks a member whose definition
  is replaced. The panel lists the phases, the unmapped compartments and the
  phase keys of the catalog to add a phase from. A compartment lists its
  species by the submodels they come from, the species which submodels share
  first, so it is clear what is in a phase. A phase shows its fraction of the
  voxel. "Subdivided" holds the compartments which are the sum of their parts.
  The panel adds the phases of the typical liver, and maps the unmapped
  compartments by name and annotation with one button.
- **Fields** shows the fields on the left and, for every instance, the inputs a
  field can set: its constant parameters and its species which no rule sets.
  Add a field from a preset in the panel. Drag from a field to an input to let
  the field set it.

**New** in the top bar starts a composition from scratch: give it an id and a
folder, then add models, phases and fields and connect them. It starts with
the phases of the typical liver, and with `auto_join` `first`, since the
models of the library differ in the sizes and names of what they share. A composition
without an instance is a draft, which is saved and read but not built: the
build reports `instances` until a model is added. The first save writes the
file.

The library panel lists the models by class: metabolism, tissue, adaptors
and building blocks. Within a class the models are grouped by their source,
in folders which fold: the tissue models of the package, and the PBPK liver
models imported from pkdb_models, which carry a `PBPK` badge in the library
and on their instances. A click on a model shows its preview in the inspector:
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

The side panels are movable: drag the edge of a panel towards the canvas to
change its width (or focus it and use the arrow keys), double-click the edge
or use its fold button to fold the panel away, and use the swap button on the
edge to move the library to the right and the inspector to the left. The
layout is kept in the browser.

Every change is an action of the history: Ctrl+Z and Ctrl+Shift+Z undo and
redo it, and the history menu next to them lists the actions and goes back or
forward to any of them. Moving a node is an action too. Switching the
workspace is none, and undo keeps the workspace. Ctrl+S saves.

To try the editor with the test compositions, copy them into a local
workspace. Edits there leave the reference fixtures unchanged.

```bash
cd editor && npm ci && npm run build && cd ..
mkdir -p build/compositions
cp -R tests/data/compose/fat tests/data/compose/hcc_ged build/compositions/
uv run python -m voxstrata_models.compose serve --root build/compositions
```

Open `http://127.0.0.1:8765/`; `?path=<composition>` opens a composition.
The server binds to the loopback interface. It reads and writes composition
files only under its root (`--root`, the package by default). For development,
`npm run dev` in `editor/` serves the editor with hot reload and proxies `/rpc`
to the server.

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
| `composition.list` | The composition files under the root. |
| `composition.open {path}` | A composition file. |
| `composition.validate {composition, path?}` | The messages and the phases. |
| `composition.build {composition, path?}` | The messages, the phases, the suggested mapping of the unmapped compartments and the inventory of the flat model. |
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
