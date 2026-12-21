# Model composition and phase mapping

A composition combines library models into one SBML model through the SBML
`comp` package and maps the compartments of that model onto the phases of a
voxel. It is a JSON file next to the factory that builds it:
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
   the phase mapping.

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

`editor/` is a Vue 3 and Vue Flow app that edits a composition in two views
of one document:

- **Containment** shows the phases as regions of a voxel. The compartments of
  the flat model are chips on their phase, on "No phase volume" or on
  "Unmapped". Drag a chip to map it. Edges link the instances to the
  compartments they contribute. A dashed edge marks a member whose definition
  is replaced.
- **Wiring** shows the instances with their ports and the phases. Drag between
  two ports to join them, and from a compartment to a phase to map it. An edge
  is a join, kept on its arrow's tail, or a mapping. Dashed edges are
  automatic joins. Select an edge and press Delete to take its member out of
  the join or to unmap it.

Add instances from the library panel. Inspect and edit the selected instance,
join, compartment or phase. The inspector also names the comp construct it
produces. The validation bar lists the messages of the service.
Ctrl+Z and Ctrl+Shift+Z undo and redo, and Ctrl+S saves.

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
