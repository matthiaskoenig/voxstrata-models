# Model composition and phase mapping: design

Issue: [#12](https://github.com/matthiaskoenig/voxstrata-models/issues/12).
Status: approved in conversation on 2026-12-21. The user asked for the
implementation without further review, so the calls marked "(call)" were made
by the designer.

## Intent

Voxstrata tissue models are SBML models whose compartments live in the phases
of a voxel (plasma or blood, cells, bile, interstitial fluid). Today the
mapping between compartments and phases is implicit (`Vext`, `Vli`, `Vbi` by
convention, three hard-coded roles in the voxstrata cell loader), and
combined models are hand-written Python (`merge_cell_models` and
`hcc_ged.py`). The user wants:

- an inventory of the phases and of the compartments of every model, and a
  mapping table that puts compartments on phases; species follow their
  compartment, the voxel sets the phase volumes,
- model composition in the sense of SBML `comp`: take models from the
  library, connect their ports, store the composition, flatten it into one
  model,
- a graphical viewer and mapper: Vue Flow, embedded later as an egui webview
  in Voxstrata Studio.

Fields (binding phases to voxstrata transport fields) are step 2 and out of
scope.

## Goals

1. A composition format, `voxstrata.model-composition/1`, stored as JSON next
   to the package that owns the composed model.
2. A Python core, `voxstrata_models.compose`: library, inventory and ports,
   validation, comp document, flattening, phase mapping checks, a CLI and a
   local server for the editor.
3. The three hand-built combined models are compositions:
   `droplets_iri_liver`, `droplets_spt_liver`, `hcc_ged`. Their flattened
   models simulate like the hand-built ones. `common/merge.py` is removed.
4. A standalone Vue Flow editor under `editor/`, with two views of one
   document (containment and wiring), the model library, an inspector and a
   validation bar, in the Graphite look of Studio.

## Non-goals

- Field bindings and transport (step 2).
- The Studio panel (`egui_webview` host). This repository only fixes the
  message protocol the editor speaks, so Studio can host it later.
- Editing the math of glue models in the editor. Glue models are Python
  factories in the library; the editor wires them.
- The perfusion models (`spt_liver_perfusion`, `iri_perfusion`), which
  `create_sbml([liver, perfusion])` concatenates; they can become compositions
  later.

## Anti-goals

- A second, informal composition semantics next to comp. The comp document is
  the meaning of a composition; libsbml flattens it.
- Changed simulation results of the migrated models without a recorded reason.
- Ids of the migrated models changing for the consumers (studies, voxstrata
  loader, reports): flattened ids stay the hand-built ids.

## Constraints

- Units: `min`, `mmole`, `litre` (package conventions).
- The factories write SBML L3V2. The tracked SBML is what the factory writes
  (`tests/models/test_factory.py`).
- Voxel scaling (`common/voxel.py`) runs once on the composed model, after the
  compartment definitions are chosen, as `merge_cell_models` did.
- The editor runs in a browser without Studio, and later inside Studio's
  webview (egui 0.38.1 `EmbeddedView`, `egui_webview` with CEF on Linux).
- The editor stack follows the voxstrata JS tooling: TypeScript, npm with a
  lock file, ES modules.

## Approaches

**Where the editor lives.** (1) Format and core here, a Vue Flow web
component embedded in egui through a webview; (2) a full Vue app maintained
long term; (3) no UI until Studio's egui-snarl builder. The user chose (1):
Vue Flow for a state-of-the-art graph editor, egui for the app frame, the
webview to join them, so Studio keeps one shell and the web components keep
their polish.

**How models combine.** (1) Merge by id (`merge_cell_models`): simple, but no
multiple instances and no renames. (2) SBML comp: each model is a submodel,
edges are replacements, libsbml flattens. The user chose comp.

**Replace or coexist.** The user chose to replace the hand-built combined
models, so there is one way to combine models.

**Editor layout.** Containment (phases as regions, compartments dropped into
them), wiring (submodels and phases as nodes, every mapping an edge), or both
as two views of one document. The user chose both.

## Design

### Library

`voxstrata_models.compose.library` lists the composable models. An entry has
an id (`<package>.<model>`), a kind (`cell`, `tissue`, `glue`), a
description and a builder returning the sbmlutils factory `Model` before voxel
scaling. Glue models are small factory models that hold the coupling rules a
plain join cannot express (necrosis combination, beta-oxidation ATP coupling,
identity-dependent transport).

### Inventory and ports (call)

The inventory of a library model lists its compartments (with size, unit,
constancy and annotations), species (compartment, annotations), parameters,
reactions and rules. Ports are derived, not declared: every compartment and
species is a port, a constant parameter is an input, a calculated parameter is
an output. Ports carry the annotations of `common.annotations` and
`pkpdsim.annotations`; the editor suggests joins between ports with an equal
substance annotation. Existing comp `<port>`s of a model are used as port
references in the comp document.

### Composition format

```json
{
  "schema": "voxstrata.model-composition/1",
  "id": "droplets_iri_liver",
  "name": "Lipid droplets of the liver with ischemia-reperfusion injury",
  "notes": "...",
  "instances": [
    {"id": "droplets", "model": "fat.droplets_liver"},
    {"id": "iri", "model": "iri.iri_liver"},
    {"id": "necrosis", "model": "common.necrosis_combine", "args": {"causes": ["fat", "iri"]}},
    {"id": "beta_oxidation", "model": "fat.beta_oxidation_atp"}
  ],
  "auto_join": "equal",
  "joins": [
    {"id": "Vli_nofat", "members": ["droplets.Vli_nofat", "iri.Vli"], "keep": "droplets"},
    {"id": "necrosis_trigger", "keep": "necrosis"}
  ],
  "phases": [
    {"id": "plasma", "phase_key": "plasma", "fraction": "f_voxel_ext"},
    {"id": "hepatocyte", "phase_key": "cell", "fraction": "f_voxel_tissue"}
  ],
  "phase_source": null,
  "mapping": {"Vext": "plasma", "Vli_nofat": "hepatocyte", "Vli": null, "Vmem": null},
  "layout": {}
}
```

- `instances`: submodels, in precedence order. `args` are passed to the
  builder of a parametrized glue model.
- `joins`: an element of the flat model which replaces elements of
  submodels. `members` defaults to every instance holding an element with the
  join's id. `keep` names the instance whose definition wins (comp
  `replacedBy`); the definitions, rules and initial assignments of the other
  members are dropped (comp `replacedElement` and `deletion`). A join with one
  member renames an element.
- `auto_join`: ids which two or more instances share and no join names are
  joined automatically. `equal` requires equal definitions (notes and
  annotations do not count, as in `merge_cell_models`) and reports the
  differing ids; `first` keeps the first instance's definition. Glue
  instances never win an automatic join and are not checked for equality:
  their copies of shared elements are placeholders.
- `phases`: phases of the composed model with a phase key from the catalog
  and the symbol of their voxel fraction. `phase_source` may instead name a
  `voxstrata.composition/1` file of the package whose material and group pools
  are the phases (hcc packages).
- `mapping`: flat compartment id to phase id, `null` for a compartment which
  is no phase volume (membranes, `Vvoxel`, a derived total such as `Vli` of the
  fat models). Every litre compartment of the flat model must be listed.
- `layout`: node positions and the active view of the editor, ignored by
  Python.

A JSON Schema of the format is shipped in
`src/voxstrata_models/data/model_composition.schema.json` and used by the
editor; Python validates the same rules with clear messages.

### Building a composition

1. Build each instance's factory model, declare calculated parameters and
   write it as SBML L3V2 without voxel scaling.
2. Assemble a comp document: one `ModelDefinition` per instance (metaids
   prefixed with the instance id so they are unique), a `Submodel` per
   instance, a top-level placeholder per join with `replacedBy` to the kept
   member and `replacedElement`s for the others (by `portRef` where the
   member has a comp port), `deletion`s of the dropped rules and initial
   assignments. A joined species pulls its compartment into a join.
3. Validate and flatten the comp document with libsbml.
4. Remove the `<instance>__` prefixes libsbml gives unjoined ids, so the flat
   ids are the submodel ids; equal unit definitions are taken once. Two
   different elements which would get one id are an error naming both.
5. Apply the voxel reference (`common.voxel`) to the flat model and write it.
   The voxel reference works on the libsbml model, for compositions and plain
   models alike (one implementation).
6. Check the phase mapping against the flat model.

The comp document (`<id>_comp.xml`) and the flat model (`<id>.xml`) are both
written, the flat one is the master of the COMBINE archive.

### Necrosis convention (call)

A join cannot split one rule into two, and `necrosis_trigger` is both the
model's own threshold and the driver of `necrosis`. Each cell model therefore
gets its own cause, `necrosis_cause_<package>` (for example
`necrosis_cause_iri`), and `necrosis_trigger := necrosis_cause_<package>`.
The glue model `common.necrosis_combine` defines
`necrosis_trigger := 1 - prod(1 - cause)` over its `causes`; a composition
joins `necrosis_trigger` with `keep` on the glue.

### Migrated models

- `droplets_spt_liver`: droplets, spt, necrosis glue; `spt.Vli` joins
  `droplets.Vli_nofat` (what `cell.on_cytosol` did).
- `droplets_iri_liver`: droplets, iri, necrosis glue and the beta-oxidation
  glue (`f_o2`, `f_adp`, `BOXATP` and its parameters); `iri.Vli` joins
  `Vli_nofat`.
- `hcc_ged`: `hcc_vascular.hcc_vascular`, `gdeobdtpa.liver` and the identity
  transport glue (`f_viable`, `f_tumor_identity`, `f_<transporter>`,
  `ged_tumor_*`, `Vbi`, `f_bile_tissue`, `f_voxel_bile`); `gdeobdtpa.Vext`
  joins `Vblood`; `auto_join` is `first` (the hand-built model took the vascular
  definitions).

Acceptance: the flat model of each composition simulates like the hand-built
model of the commit before the migration within the point tolerances, which
`tests/compose/test_migrated.py` checks against reference trajectories
recorded from the hand-built models; the necrosis and beta-oxidation formulas
differ only in grouping.

### Editor

`editor/`: Vue 3, TypeScript, Vite, Vue Flow, Pinia, npm. One document store
(the composition JSON plus the library) with undo and redo, two views:

- containment: phases as coloured regions in a voxel frame, compartment chips
  dragged between them, glue nodes and port joins as edges,
- wiring: instance nodes with ports (compartment, species, input, output)
  on the left, phase nodes on the right, every join and mapping an edge.

A library panel (search, kinds, drag to add an instance), an inspector (the
selected element, its units, the comp construct it produces) and a validation
bar (from the server) complete it. Styling: the Graphite tokens of the Studio
design as CSS variables, Public Sans and JetBrains Mono, Phosphor icons.

### Protocol (call)

The editor speaks JSON-RPC 2.0 to a composition service through a transport:

- HTTP `POST /rpc` to `python -m voxstrata_models.compose serve`, which also
  serves the built editor,
- `postMessage` to a host page (Studio's webview later).

Methods: `library.list`, `library.inventory {model, args}`,
`composition.list`, `composition.open {path}`,
`composition.validate {composition}`, `composition.build {composition}`
(returns the flat inventory and messages), `composition.save {path,
composition}`. Messages carry `level` (`error`, `warning`), `code`, `message`
and an optional `target` (instance, element, phase).

## Left to the builder

- Module boundaries inside `voxstrata_models.compose`.
- The exact JSON Schema text, beyond the fields above.
- Node layout defaults and visual details within the Graphite tokens.
- The test split between Python and the editor (vitest for the store,
  a browser check of the views).
