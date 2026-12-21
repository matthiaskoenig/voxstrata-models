# Model composition, phases and fields

A composition combines library models into one SBML model through the SBML
`comp` package, maps the compartments of that model onto the phases of a
voxel and declares the fields which set its inputs. It is a JSON file next to the factory that builds it:
`fat/models/droplets_iri_liver.composition.json`,
`fat/models/droplets_spt_liver.composition.json` and
`hcc_ged/models/hcc_ged.composition.json` are the combined models of the
package. The models are abstract examples: the mechanism does not depend on
their biology.

`voxstrata_models.compose` builds a composition in four steps:

1. Build each instance's model from the library, before voxel scaling.
2. Assemble a comp document: one `ModelDefinition` and one `Submodel` per
   instance, and one element of the composed model per join.
3. Flatten it with libsbml and restore the ids. An element of an instance
   keeps its id, and a joined element gets the id of its join. Two
   elements which flatten to one id are an error.
4. Apply the [voxel reference](voxel-volume.md) to the flat model and check
   the phase mapping and the fields.

## Library and ports

`voxstrata_models.compose.LIBRARY` lists the composable models. Each has an
id `<package>.<model>` and a kind:

| Kind | Models |
| --- | --- |
| `cell` | `acetaminophen.apap_liver_minimal_11`, `fat.fat_liver`, `fat.droplets_liver`, `gdeobdtpa.gdeobdtpa_liver`, `icg.icg_liver`, `iri.iri_liver`, `spt.spt_liver`, `spt.spt_liver_tumor`, `tumor_growth.tumor_growth_liver` |
| `tissue` | `hcc.hcc_lenvatinib`, `hcc_exclusive.hcc_exclusive`, `hcc_vascular.hcc_vascular` |
| `glue` | `compose.necrosis_combine`, `fat.beta_oxidation_atp`, `hcc_ged.identity_transport` |

Some couplings cannot be expressed by a join. A glue model holds the rules for
such a coupling, for example the combination of necrosis causes. Its copies of
elements which other models define are placeholders, so its definitions never
win an automatic join and are not compared.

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
    {"id": "necrosis", "model": "compose.necrosis_combine", "args": {"causes": ["fat", "spt"]}}
  ],
  "auto_join": "equal",
  "joins": [
    {"id": "Vext", "keep": "droplets"},
    {"id": "Vli_nofat", "members": ["droplets.Vli_nofat", "spt.Vli"], "keep": "droplets"},
    {"id": "necrosis_trigger", "keep": "necrosis"}
  ],
  "phases": [
    {"id": "plasma", "phase_key": "plasma", "fraction": "f_voxel_ext"},
    {"id": "hepatocyte", "phase_key": "cell"},
    {"id": "lipid", "phase_key": "lipid"}
  ],
  "mapping": {"Vext": "plasma", "Vli_nofat": "hepatocyte", "Vli_fat": "lipid", "Vli": null}
}
```

| Field | Meaning |
| --- | --- |
| `instances` | Submodels in precedence order. `args` are passed to a parametrized glue model. |
| `joins` | Each join is one element of the flat model, and it replaces the elements of its `members` (`<instance>.<id>`). By default, the members are every instance with an element of that id. The definition of the `keep` instance wins (comp `replacedBy`). The definitions of the other members are replaced (`replacedElement`), and their rules and initial assignments of the element are deleted. A join with one member renames an element. A joined species brings its kept compartment into the join. |
| `auto_join` | Ids which several instances share, and which no join names, are joined automatically. `equal` requires equal definitions; notes, annotations, metaids and SBO terms do not count. `first` keeps the definition of the first instance. |
| `phases` | The phases of the composed model, with a key of the [phase catalog](phase-keys.md) and the symbol of their voxel fraction. |
| `phase_source` | A `voxstrata.composition/1` file, relative to the composition. Its material and group pools are phases too (`hcc_ged`). |
| `mapping` | Maps each flat compartment id to a phase, or to `null` if the compartment is no phase volume (a membrane or a derived total such as `Vli` of the fat models). Every litre compartment except `Vvoxel` must be listed. |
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
| `id-collision` | An element of an instance has the id of a join. |
| `unmapped` | A volume is not in the mapping. |
| `unknown-phase` | The mapping names a phase which does not exist. |
| `unknown-compartment` | The mapping names a compartment which is not in the flat model. |
| `phase-key` | The phase key is not in the catalog. |
| `phase-fraction` | The fraction symbol of a phase is not in the flat model (a warning). |
| `phase-source` | The phase source cannot be read. |
| `flatten` | libsbml cannot flatten the comp document. |
| `field`, `field-id`, `duplicate-field` | A field is malformed, its id is no SBML id, or two fields have one id. |
| `unknown-target` | A field sets an id which is not in the flat model. |
| `field-target` | A field sets an element which is no constant parameter or species, or which a rule or an initial assignment sets. |
| `bound-twice` | Two fields set one element. |
| `field-range` | The min of a field is above its max, or its default is outside them. |
| `field-unit` | A field and the parameter it sets have different units (a warning). |
| `field-unbound` | A field sets no element (a warning). |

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
from libsbml import writeSBMLToString

from voxstrata_models.common import simulation
from voxstrata_models.compose import build, field_changes, load

composition = load(path)
built = build(composition, path.parent)
point = simulation.load_sbml(writeSBMLToString(built.flat))
changes = field_changes(composition, built.flat.getModel(), {"position": 0.2})
simulation.set_values(point, changes)  # {"position": 0.2, "protein_ext": 0.5}
```

A field without a value takes its default. A value of an unknown field, a
value outside the range of its field and a field without a value or default
raise a `ValueError`.

## Necrosis

Every cell model has its own cause, `necrosis_cause_<package>`, and the
trigger `necrosis_trigger := necrosis_cause_<package>`. A composition joins
`necrosis_trigger` onto the glue `compose.necrosis_combine`. The glue
combines the causes, `1 - (1 - c1) * (1 - c2) * ...`, so the cell dies from
any of them.

## Building

The factories of `fat` and `hcc_ged` build their compositions and write the
flat models, which are tracked as before. The command line builds any
composition:

```bash
uv run python -m voxstrata_models.compose library
uv run python -m voxstrata_models.compose inventory iri.iri_liver
uv run python -m voxstrata_models.compose validate src/voxstrata_models/fat/models/droplets_spt_liver.composition.json
uv run python -m voxstrata_models.compose build src/voxstrata_models/fat/models/droplets_spt_liver.composition.json -o out --comp
```

`--comp` also writes the comp document `<id>_comp.xml`, the hierarchical
model before flattening.

From Python:

```python
from pathlib import Path

from voxstrata_models.compose import build, load, write

path = Path("src/voxstrata_models/fat/models/droplets_spt_liver.composition.json")
built = build(load(path), path.parent)
assert not built.errors, built.errors
write(built, Path("out"), comp=True)
```

## Editor

`editor/` is a Vue 3 and Vue Flow app that edits a composition in three
workspaces of one document. Each workspace has its own panel on the left:

- **Models** shows the instances with their ports. Add a model from the
  library panel, by a drag onto the canvas or with its button. Drag between
  two ports to join them. An edge is a join, kept on its arrow's tail. Dashed
  edges are automatic joins.
- **Phases** shows the phases as rounded regions of a voxel, tinted in the
  color of their phase key, apart from the model cards. The compartments of
  the flat model are chips on their phase, on "No phase volume" or on
  "Unmapped". Drag a chip to map it. Edges link the instances to the
  compartments they contribute. A dashed edge marks a member whose definition
  is replaced. The panel lists the phases, the unmapped compartments and the
  phase keys of the catalog to add a phase from.
- **Fields** shows the fields on the left and, for every instance, the inputs a
  field can set: its constant parameters and its species which no rule sets.
  Add a field from a preset in the panel. Drag from a field to an input to let
  the field set it.

Select a model, a join, a phase, a field or an edge and press Delete to
remove it. Delete takes a member out of its join, unmaps a compartment and
unsets an input. The inspector edits the selection and names the comp
construct it produces. The validation bar lists the messages of the service.

Every change is an action of the history: Ctrl+Z and Ctrl+Shift+Z undo and
redo it, and the history menu next to them lists the actions and goes back or
forward to any of them. Moving a node is an action too. Switching the
workspace is none, and undo keeps the workspace. Ctrl+S saves.

Build the editor once, then serve it with the compositions of the package:

```bash
cd editor && npm ci && npm run build && cd ..
uv run python -m voxstrata_models.compose serve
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
| `library.list` | The library models. |
| `library.inventory {model, args}` | The inventory of a model: compartments, species, parameters, reactions, rules and ports. |
| `phases.catalog` | The phase keys of the catalog with their colors. |
| `composition.list` | The composition files under the root. |
| `composition.open {path}` | A composition file. |
| `composition.validate {composition, path?}` | The messages and the phases. |
| `composition.build {composition, path?}` | The messages, the phases and the inventory of the flat model. |
| `composition.save {path, composition}` | Writes the file. The result is the composition as Python writes it. |

A composition which cannot be read is error `1`, and its `data` holds the
messages.
