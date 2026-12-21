# Model composition and phase mapping Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Compose the abstract TPM models through SBML comp, map their compartments onto voxel phases, and edit compositions in a Vue Flow editor.

**Architecture:** `voxstrata_models.compose` builds a comp document from library models and a JSON composition, flattens it with libsbml, restores the submodel ids, applies the voxel reference on the flat libsbml model and checks the phase mapping. The three hand-built combined models become compositions. `editor/` is a Vue Flow app that talks JSON-RPC to `python -m voxstrata_models.compose serve`.

**Tech Stack:** Python 3.14, libsbml (comp), sbmlutils, sbmlsim-core; Vue 3, TypeScript, Vite, Vue Flow, Pinia, vitest.

**Spec:** `docs/superpowers/specs/2026-12-21-model-composition-design.md`

## Global Constraints

- The models are abstract examples: no biology changes beyond moving existing code into glue models.
- Units `min`, `mmole`, `litre`; SBML L3V2; tracked SBML is what the factory writes.
- One voxel reference implementation, on libsbml models, for plain and composed models.
- Flat ids of a composition are the submodel ids; collisions are errors.
- Format id `voxstrata.model-composition/1`; phase keys from `voxstrata_models.phases`.
- Full ruff rule set, ruff format, ty; no em dashes in prose.

## Review Focus

- A composition naming an unknown model, instance, member or keep: one message naming it, no traceback.
- Two unjoined elements that flatten to one id: error naming both instances.
- A litre compartment missing from `mapping`: validation error; a mapping to an unknown phase: error.
- A glue placeholder differing from the real element under `auto_join: equal`: not an error.
- Saving from the editor writes valid JSON that Python loads back unchanged (round trip).

---

### Task 1: Voxel reference on libsbml models

**Files:** Modify `src/voxstrata_models/common/voxel.py`, `src/voxstrata_models/common/factory.py`; test `tests/test_voxel_scaling.py`.

- [ ] Port `add_voxel_reference` to `add_voxel_reference(model: libsbml.Model) -> None` with the same leaves, notes, annotations, rules, initial assignments and `<rate>_ref` parameters.
- [ ] `create_sbml` writes the unscaled model with `create_model`, applies the reference on the libsbml document and writes it again.
- [ ] Regenerate all factories; `uv run pytest -q -x` passes (reproducibility and voxel tests unchanged).
- [ ] Commit.

### Task 2: Necrosis cause per model

**Files:** Modify `common/cell.py` (`necrosis_elements(U, trigger, name, cause)`), the four callers, `tests/models/test_tpm_common.py`, README conventions.

- [ ] `necrosis_elements` writes `necrosis_cause_<cause> := trigger` and `necrosis_trigger := necrosis_cause_<cause>`; causes `fat`, `spt`, `apap`, `iri`.
- [ ] Test: the rules of `necrosis_elements(U, "x", name="n", cause="c")` are `necrosis_cause_c = x` and `necrosis_trigger = necrosis_cause_c`.
- [ ] Regenerate, tests pass, commit.

### Task 3: Composition format, library and inventory

**Files:** Create `src/voxstrata_models/compose/{__init__,format,library,inventory}.py`, `src/voxstrata_models/data/model_composition.schema.json`; test `tests/compose/test_format.py`.

- [ ] `Composition.from_json(data) -> Composition`, `.to_json() -> dict` (round trip), `load(path)`, `CompositionError` with messages.
- [ ] `LIBRARY: dict[str, LibraryModel]`, `LibraryModel(id, kind, description, build: Callable[..., Model])`.
- [ ] `inventory(model_id, args) -> dict` with compartments, species, parameters (input/output), reactions, annotations.
- [ ] Tests: round trip; unknown schema, model, instance, member, keep each give one error message.

### Task 4: Comp document, flattening and phase mapping

**Files:** Create `compose/comp.py` (`comp_document(composition) -> libsbml.SBMLDocument`), `compose/flatten.py` (`flatten(document) -> libsbml.SBMLDocument`), `compose/build.py` (`build(composition, output_dir) -> BuildResult`), `compose/validate.py` (`validate(composition) -> list[Message]`); test `tests/compose/test_build.py`.

- [ ] Tests on two small factory models: auto join, keep, rename (one member), deletion of the dropped rule, species pulls its compartment, collision error, unmapped compartment error.
- [ ] Implement as in the spec, metaids prefixed per instance, `portRef` where a port exists.

### Task 5: Migrate the combined models

**Files:** Create glue models `common/glue.py` (`necrosis_combine(causes)`), `fat/models/glue_beta_oxidation.py`, `hcc_ged/models/glue_identity_transport.py`; compositions `fat/models/droplets_iri_liver.composition.json`, `fat/models/droplets_spt_liver.composition.json`, `hcc_ged/models/hcc_ged.composition.json`; factories use `compose.build`; remove `common/merge.py`, `model_droplets_*_liver.py`, `hcc_ged/models/hcc_ged.py`; tests `tests/compose/test_migrated.py`, port `tests/models/test_tpm_consistency.py` merges to compositions.

- [ ] Test: each scenario of `tests/data/compose/scenarios.json` simulated on the flat model matches the recorded trajectories (rtol 1e-6, atol 1e-12).
- [ ] Regenerate, full suite passes, commit.

### Task 6: CLI and server

**Files:** Create `compose/__main__.py`, `compose/server.py`; test `tests/compose/test_server.py`.

- [ ] `python -m voxstrata_models.compose {library,inventory,validate,build,serve}`.
- [ ] JSON-RPC methods of the spec over `POST /rpc`, static editor from `editor/dist`.
- [ ] Test: start the server on a free port, call each method.

### Task 7: Editor

**Files:** `editor/` (Vite app), `editor/src/{api,store,views,components}`; tests `editor/src/**/*.test.ts`.

- [ ] Store: load library and composition, edit joins and mapping, undo/redo, serialize; vitest round trip.
- [ ] Containment and wiring views, library, inspector, validation bar, Graphite tokens.
- [ ] Browser check against the server with the three compositions.

### Task 8: Documentation

- [ ] `docs/reference/model-composition.md` (format, ports, building, editor), nav entry, README sections, package README conventions.
