// The document store of the editor: the library, the open composition with its
// history, the inventories of its instances and the result of its last build.

import type { SpatialTools } from "../spatial";
import { defineStore } from "pinia";
import { computed, ref, shallowRef } from "vue";

import { type Transport, RpcError } from "../api/transport";
import { SCHEMA, VOXEL } from "../api/types";
import type {
  BuildResult,
  Scale,
  PbpkSpec,
  PbpkSystem,
  DomainDefinition,
  DomainPreset,
  TreeId,
  CatalogPhase,
  Composition,
  CompositionFile,
  Equations,
  Inventory,
  LibraryInfo,
  LibraryModel,
  Message,
  CellState,
  PhaseTemplate,
  ResolvedPhase,
  View,
} from "../api/types";
import {
  type Inventories,
  activeInventory,
  type Kinds,
  type ResolvedJoin,
  type Target,
  fieldTargets,
  addTemplate,
  addLiverPools,
  applySuggestions,
  volumeSpecies,
  topElements,
  flatCompartments,
  makeExplicit,
  removeField,
  removeInstance,
  removeJoin,
  removePhase,
  resolveJoins,
  reconcileJoins,
  serialize,
  setMapping,
  suggestions,
  withView,
} from "../model/composition";

export type BranchSelection = {
  type: "branch";
  id: TreeId;
  index: number;
  preset: string;
  sampled: boolean;
};

export type Selection =
  | BranchSelection
  | { type: "instance"; id: string }
  | { type: "join"; id: string }
  | { type: "compartment"; id: string }
  | { type: "phase"; id: string }
  | { type: "field"; id: string }
  | { type: "library"; id: string }
  | null;

/**
 * A piece whose equations the overview shows: the flat model of the
 * composition, an instance, or a model of the library.
 */
export type Piece =
  { type: "flat" } | { type: "instance"; id: string } | { type: "library"; id: string };

/** a step of the history: the action and the document on its other side */
interface Step {
  label: string;
  state: string;
}

/** an action of the history, for the history list */
export interface HistoryEntry {
  label: string;
  /** whether the document has the action: it is undone otherwise */
  done: boolean;
}

/** the most steps the history keeps */
const HISTORY = 200;
/** the delay of a build after a change, in ms */
const BUILD_DELAY = 250;

function inventoryKey(model: string, args?: Record<string, unknown>): string {
  return `${model}|${JSON.stringify(args ?? {})}`;
}

/** Get a composition without the view of the editor in its layout. */
function withoutView(composition: Composition): Composition {
  if (composition.layout?.view === undefined) return composition;
  const { view: _view, ...layout } = composition.layout;
  const { layout: _layout, ...rest } = composition;
  return Object.keys(layout).length === 0 ? rest : { ...rest, layout };
}

function messageOf(error: unknown): Message {
  if (error instanceof RpcError) {
    const data = Array.isArray(error.data) ? (error.data as Message[]) : [];
    return data[0] ?? { level: "error", code: `rpc-${error.code}`, message: error.message };
  }
  return { level: "error", code: "service", message: String(error) };
}

export const useEditor = defineStore("editor", () => {
  const transport = shallowRef<Transport | null>(null);
  const scale = ref<Scale>("tissue");
  const pbpkList = () => rpc().call<string[]>("pbpk.list");
  const pbpkBuild = (pbpk: PbpkSpec, archive = false) =>
    rpc().call<PbpkSystem>("pbpk.build", {
      pbpk,
      archive,
      composition: doc.value,
      path: path.value,
    });
  function setPbpk(spec?: PbpkSpec) {
    apply(
      (c) => {
        const { pbpk: old, ...rest } = c;
        return spec ? { ...rest, pbpk: spec } : rest;
      },
      spec ? "Set PBPK model and organ geometries" : "Detach PBPK model",
    );
  }
  const library = ref<LibraryModel[]>([]);
  const domainLibrary = ref<DomainPreset[]>([]);
  const preset = computed(() =>
    domainLibrary.value.find((p) => p.id === doc.value?.domain_library),
  );
  const domainCatalog = ref<DomainDefinition[]>([]);
  const catalog = ref<CatalogPhase[]>([]);
  const files = ref<CompositionFile[]>([]);
  const path = ref<string | null>(null);
  const doc = ref<Composition | null>(null);
  const saved = ref("");
  /** the actions done, with the document before each */
  const past = ref<Step[]>([]);
  /** the actions undone, the last undone last, with the document after each */
  const future = ref<Step[]>([]);
  const cache = ref<Record<string, Inventory | Message>>({});
  const messages = ref<Message[]>([]);
  const readiness = ref<BuildResult["readiness"]>();
  const resolvedPhases = ref<ResolvedPhase[]>([]);
  /** the mapping the service suggests for the compartments which are not mapped */
  const mappingSuggestions = ref<Record<string, string | string[]>>({});
  const templates = ref<PhaseTemplate[]>([]);
  const cellStates = ref<CellState[]>([]);
  /** the compartments of the phases view which list all their species */
  const expandedVolumes = ref<Set<string>>(new Set());
  const flat = ref<Inventory | null>(null);
  const voxelVolume = computed(
    () => doc.value?.Vvoxel ?? flat.value?.compartments.find((c) => c.id === VOXEL)?.size,
  );
  const building = ref(false);
  const compScope = ref<string | null>(null);
  const review = shallowRef<{ id: string; candidate: Composition } | null>(null);

  function reviewJoin(id: string, candidate = doc.value) {
    if (!candidate) return;
    review.value = { id, candidate: makeExplicit(candidate, inventories.value, kinds.value, id) };
  }

  /** Build a proposed edit without changing validation, history or the current document. */
  function previewReplacement(candidate: Composition) {
    return rpc().call<BuildResult>("composition.build", {
      composition: reconcileJoins(doc.value!, candidate, inventories.value, kinds.value),
      ...(path.value ? { path: path.value } : {}),
    });
  }
  const exportSbml = () =>
    rpc().call<{ comp: string; flat: string }>("composition.export", {
      composition: doc.value,
      ...(path.value ? { path: path.value } : {}),
    });
  const problem = ref<Message | null>(null);
  const selection = ref<Selection>(null);
  const infos = ref<Record<string, LibraryInfo | Message>>({});
  const equationCache = ref<Record<string, Equations | Message>>({});
  /** the equations of the flat model, of the document of the last build */
  const flatEquations = ref<Equations | Message | null>(null);
  /** the piece the equation overview shows, null while it is closed */
  const inspected = ref<Piece | null>(null);
  // Apply defaults only to new instances and newly available target phases.
  // Opening a file, undo and an explicit unmap must never reassign a volume.
  const newInstances = new Set<string>();
  const newPhases = new Set<string>();
  function clearDefaults() {
    newInstances.clear();
    newPhases.clear();
  }

  let generation = 0;
  let timer: ReturnType<typeof setTimeout> | undefined;

  function rpc(): Transport {
    if (!transport.value) throw new Error("The editor has no transport.");
    return transport.value;
  }

  // --- derived ---------------------------------------------------------------

  const kinds = computed<Kinds>(() => {
    const byModel = new Map(library.value.map((m) => [m.id, m.kind]));
    return Object.fromEntries(
      (doc.value?.instances ?? []).map((i) => [i.id, byModel.get(i.model)]),
    );
  });

  const sources = computed<Inventories>(() => {
    const result: Inventories = {};
    for (const instance of doc.value?.instances ?? []) {
      const entry = cache.value[inventoryKey(instance.model, instance.args)];
      result[instance.id] = entry && "ports" in entry ? entry : undefined;
    }
    return result;
  });

  const inventories = computed<Inventories>(() =>
    Object.fromEntries(
      (doc.value?.instances ?? []).map((i) => {
        const source = sources.value[i.id];
        return [i.id, source ? activeInventory(source, i) : undefined];
      }),
    ),
  );

  /** the error of an instance whose inventory cannot be built, by instance id */
  const instanceErrors = computed<Record<string, Message>>(() => {
    const result: Record<string, Message> = {};
    for (const instance of doc.value?.instances ?? []) {
      const entry = cache.value[inventoryKey(instance.model, instance.args)];
      if (entry && !("ports" in entry)) result[instance.id] = entry;
    }
    return result;
  });

  const joins = computed<ResolvedJoin[]>(() =>
    doc.value ? resolveJoins(doc.value, inventories.value, kinds.value) : [],
  );
  const compartments = computed(() =>
    doc.value ? flatCompartments(doc.value, inventories.value, joins.value) : [],
  );
  const volumes = computed(() => compartments.value.filter((c) => c.volume));
  const species = computed(() =>
    doc.value ? volumeSpecies(doc.value, inventories.value, joins.value) : {},
  );
  const top = computed(() => topElements(joins.value, compartments.value));
  const suggested = computed(() =>
    doc.value ? suggestions(doc.value, inventories.value, kinds.value) : [],
  );
  const phases = computed<ResolvedPhase[]>(() => {
    const own = (doc.value?.phases ?? []).map((p) => ({
      id: p.id,
      phase_key: p.phase_key,
      fraction: p.fraction ?? null,
      name: p.name ?? null,
      value: p.value ?? null,
      part_of: p.part_of ?? null,
      states: p.states ?? {},
    }));
    const ids = new Set(own.map((p) => p.id));
    return [...own, ...resolvedPhases.value.filter((p) => !ids.has(p.id))];
  });
  // Ports and connections share a single lookup, keyed by the top model's IDs.
  const volumePhases = computed(() => {
    const ordered = new Map(
      phases.value.map((p, index) => [p.id, { ...p, index, color: colorOf(p.phase_key) }]),
    );
    const mapped = new Map<string, NonNullable<ReturnType<typeof ordered.get>>>();
    for (const { id } of volumes.value) {
      const target = doc.value?.mapping?.[id];
      const phase = typeof target === "string" && ordered.get(target);
      if (phase) mapped.set(id, phase);
    }
    return mapped;
  });
  const phaseOrder = computed(
    () => new Map(Array.from(volumePhases.value, ([id, p]) => [id, p.index])),
  );
  function hasPhaseKey(key: string, exceptId?: string): boolean {
    return phases.value.some((p) => p.phase_key === key && p.id !== exceptId);
  }
  const domainMap = computed<Record<string, string[] | null>>(
    () =>
      doc.value?.domains ??
      Object.fromEntries(
        (preset.value?.labels ?? domainCatalog.value.map((d) => d.id)).map((id) => [id, null]),
      ),
  );
  const view = computed<View>(() => doc.value?.layout?.view ?? "wiring");
  const targets = computed<Record<string, Target[]>>(() =>
    doc.value ? fieldTargets(doc.value, inventories.value, joins.value) : {},
  );
  /** whether the document differs from the file, apart from the view it is shown in */
  const dirty = computed(
    () =>
      doc.value !== null &&
      // a new composition has no saved state yet
      (saved.value === "" ||
        serialize(withoutView(doc.value)) !== serialize(withoutView(JSON.parse(saved.value)))),
  );
  const errors = computed(() => messages.value.filter((m) => m.level === "error"));
  const warnings = computed(() => messages.value.filter((m) => m.level === "warning"));
  const canUndo = computed(() => past.value.length > 0);
  const canRedo = computed(() => future.value.length > 0);
  const undoLabel = computed(() => past.value.at(-1)?.label ?? null);
  const redoLabel = computed(() => future.value.at(-1)?.label ?? null);
  /** the actions, the oldest first: the done ones, then the undone ones */
  const history = computed<HistoryEntry[]>(() => [
    ...past.value.map((s) => ({ label: s.label, done: true })),
    ...[...future.value].reverse().map((s) => ({ label: s.label, done: false })),
  ]);

  function colorOf(phaseKey: string | null | undefined): string {
    return catalog.value.find((p) => p.key === phaseKey)?.color ?? "#8b929b";
  }

  // --- loading ---------------------------------------------------------------

  let studio = false;
  async function connect(to: Transport, spatialCatalog?: SpatialTools["catalog"]): Promise<void> {
    transport.value = to;
    studio = !!spatialCatalog;
    try {
      const [models, keys, typical, states, listed, spatial] = await Promise.all([
        rpc().call<LibraryModel[]>("library.list"),
        rpc().call<CatalogPhase[]>("phases.catalog"),
        rpc().call<PhaseTemplate[]>("phases.templates"),
        rpc().call<CellState[]>("phases.states"),
        rpc().call<CompositionFile[]>("composition.list"),
        spatialCatalog?.(to),
      ]);
      library.value = models;
      catalog.value = keys;
      domainCatalog.value = spatial?.[0] ?? [];
      domainLibrary.value = spatial?.[1] ?? [];
      templates.value = typical;
      cellStates.value = states;
      files.value = listed;
      problem.value = null;
    } catch (error) {
      problem.value = messageOf(error);
    }
  }

  async function ensureInventories(): Promise<void> {
    const wanted = (doc.value?.instances ?? []).filter(
      (i) => !(inventoryKey(i.model, i.args) in cache.value),
    );
    await Promise.all(
      wanted.map(async (instance) => {
        const key = inventoryKey(instance.model, instance.args);
        try {
          const inventory = await rpc().call<Inventory>("library.inventory", {
            model: instance.model,
            ...(instance.args ? { args: instance.args } : {}),
          });
          cache.value = { ...cache.value, [key]: inventory };
        } catch (error) {
          cache.value = { ...cache.value, [key]: messageOf(error) };
        }
      }),
    );
  }

  function load(composition: Composition, at: string | null): void {
    clearTimeout(timer);
    generation++;
    building.value = false;
    compScope.value = null;
    review.value = null;
    clearDefaults();
    doc.value = composition;
    scale.value = composition.pbpk ? "body" : "tissue";
    saved.value = serialize(composition);
    path.value = at;
    past.value = [];
    future.value = [];
    selection.value = null;
    messages.value = [];
    readiness.value = undefined;
    resolvedPhases.value = [];
    mappingSuggestions.value = {};
    expandedVolumes.value = new Set();
    flat.value = null;
    flatEquations.value = null;
    inspected.value = null;
  }

  async function open(at: string): Promise<void> {
    try {
      const opened = await rpc().call<{ composition: Composition }>("composition.open", {
        path: at,
      });
      load(opened.composition, at);
      problem.value = null;
      await ensureInventories();
      await build();
    } catch (error) {
      problem.value = messageOf(error);
    }
  }

  function toggleVolume(id: string): void {
    const next = new Set(expandedVolumes.value);
    if (next.has(id)) next.delete(id);
    else next.add(id);
    expandedVolumes.value = next;
  }

  /**
   * Start a composition without instances at a path, which the first save writes;
   * with a template it starts with the typical phases of a tissue.
   */
  function create(id: string, at: string, template?: PhaseTemplate): void {
    // the models of a library differ in the sizes and names of what they share: the
    // first instance defines an element, until a join keeps another
    const empty: Composition = { schema: SCHEMA, id, instances: [], auto_join: "first" };
    load(template ? addTemplate(empty, template) : empty, at);
    // a new composition is not saved yet
    saved.value = "";
    problem.value = null;
    void build();
  }

  async function refreshFiles(): Promise<void> {
    try {
      files.value = await rpc().call<CompositionFile[]>("composition.list");
    } catch {
      // the list is a convenience, the saved file is there
    }
  }

  // --- editing ---------------------------------------------------------------

  /**
   * Change the document as the action `label`, which the history keeps; `false`
   * for a change the history skips, the view.
   */
  function apply(change: (c: Composition) => Composition, label: string | false): void {
    if (!doc.value) return;
    const before = doc.value;
    const after = reconcileJoins(before, change(before), inventories.value, kinds.value);
    if (after === before || serialize(after) === serialize(before)) return;
    if (label !== false) {
      past.value = [...past.value.slice(-HISTORY + 1), { label, state: serialize(before) }];
      future.value = [];
    }
    for (const i of after.instances) {
      if (!before.instances.some((old) => old.id === i.id)) newInstances.add(i.id);
    }
    for (const p of after.phases ?? []) {
      if (!before.phases?.some((old) => old.id === p.id)) newPhases.add(p.id);
    }
    doc.value = after;
    if (selection.value?.type === "branch" && !selectable(selection.value)) selection.value = null;
    schedule();
  }

  /** Restore a document of the history in the current view. */
  function restore(state: string): void {
    clearDefaults();
    const restored = JSON.parse(state) as Composition;
    const shown = view.value;
    doc.value =
      (restored.layout?.view ?? "wiring") === shown ? restored : withView(restored, shown);
    const s = selection.value;
    if (s && !selectable(s)) selection.value = null;
    schedule();
  }

  function undo(): void {
    const step = past.value.at(-1);
    if (!doc.value || step === undefined) return;
    future.value = [...future.value, { label: step.label, state: serialize(doc.value) }];
    past.value = past.value.slice(0, -1);
    restore(step.state);
  }

  function redo(): void {
    const step = future.value.at(-1);
    if (!doc.value || step === undefined) return;
    past.value = [...past.value, { label: step.label, state: serialize(doc.value) }];
    future.value = future.value.slice(0, -1);
    restore(step.state);
  }

  /** Go to the document after `count` actions of the history, 0 for the opened one. */
  function travel(count: number): void {
    while (past.value.length > count && past.value.length > 0) undo();
    while (past.value.length < count && future.value.length > 0) redo();
  }

  function makeManual(id?: string): void {
    apply(
      (c) => makeExplicit(c, inventories.value, kinds.value, id),
      id === undefined ? "Make all joins manual" : `Make ${id} manual`,
    );
  }

  function setView(next: View): void {
    apply((c) => withView(c, next), false);
  }

  /** Whether the document still has the element of a selection. */
  function selectable(s: NonNullable<Selection>): boolean {
    const c = doc.value;
    if (!c) return false;
    if (s.type === "branch") return c.domain_library === s.preset && s.id in domainMap.value;
    if (s.type === "instance") return c.instances.some((i) => i.id === s.id);
    if (s.type === "phase") return (c.phases ?? []).some((p) => p.id === s.id);
    if (s.type === "field") return (c.fields ?? []).some((f) => f.id === s.id);
    return true;
  }

  // --- library and equations -----------------------------------------------------

  async function loadInfo(model: string): Promise<void> {
    if (model in infos.value) return;
    try {
      const info = await rpc().call<LibraryInfo>("library.info", { model });
      infos.value = { ...infos.value, [model]: info };
    } catch (error) {
      infos.value = { ...infos.value, [model]: messageOf(error) };
    }
  }

  /** the key of the equations of a piece in the cache, null for the flat model */
  function pieceKey(piece: Piece): string | null {
    if (piece.type === "flat") return null;
    if (piece.type === "library") return inventoryKey(piece.id);
    const instance = doc.value?.instances.find((i) => i.id === piece.id);
    return instance ? inventoryKey(instance.model, instance.args) : null;
  }

  /** the equations of a piece, undefined while they load */
  function equationsOf(piece: Piece): Equations | Message | undefined {
    if (piece.type === "flat") return flatEquations.value ?? undefined;
    const key = pieceKey(piece);
    return key === null ? undefined : equationCache.value[key];
  }

  async function loadEquations(piece: Piece): Promise<void> {
    if (piece.type === "flat") {
      if (!doc.value) return;
      const mine = generation;
      try {
        const result = await rpc().call<Equations>("composition.equations", {
          composition: doc.value,
          ...(path.value ? { path: path.value } : {}),
        });
        if (mine === generation) flatEquations.value = result;
      } catch (error) {
        if (mine === generation) flatEquations.value = messageOf(error);
      }
      return;
    }
    const key = pieceKey(piece);
    if (key === null || key in equationCache.value) return;
    const [model, args] = key.split("|", 2) as [string, string];
    const parsed = JSON.parse(args) as Record<string, unknown>;
    try {
      const result = await rpc().call<Equations>("library.equations", {
        model,
        ...(Object.keys(parsed).length > 0 ? { args: parsed } : {}),
      });
      equationCache.value = { ...equationCache.value, [key]: result };
    } catch (error) {
      equationCache.value = { ...equationCache.value, [key]: messageOf(error) };
    }
  }

  /** Open the equation overview of a piece, or close it with null. */
  function inspect(piece: Piece | null): void {
    inspected.value = piece;
    if (piece) void loadEquations(piece);
  }

  /**
   * Remove what is selected: an instance, a join, a phase of the composition or a
   * field; unmap a compartment. Returns whether something was removed.
   */
  function removeSelection(): boolean {
    const s = selection.value;
    const c = doc.value;
    if (!s || !c) return false;
    if (s.type === "instance") {
      apply(
        (d) => removeInstance(d, s.id, inventories.value, kinds.value),
        `Remove instance ${s.id}`,
      );
    } else if (s.type === "join") {
      const join = joins.value.find((j) => j.id === s.id);
      if (!join || join.index === null) return false;
      const index = join.index;
      apply((d) => removeJoin(d, index), `Remove join ${s.id}`);
    } else if (s.type === "phase") {
      if (!(c.phases ?? []).some((p) => p.id === s.id)) return false;
      apply((d) => removePhase(d, s.id), `Remove phase ${s.id}`);
    } else if (s.type === "field") {
      apply((d) => removeField(d, s.id), `Remove field ${s.id}`);
    } else if (s.type === "compartment") {
      if (c.mapping?.[s.id] === undefined) return false;
      apply((d) => setMapping(d, s.id, undefined), `Unmap ${s.id}`);
      return true;
    }
    selection.value = null;
    return true;
  }

  function select(next: Selection): void {
    selection.value = next;
  }

  // --- service ---------------------------------------------------------------

  function schedule(): void {
    readiness.value = undefined;
    building.value = true;
    generation++;
    clearTimeout(timer);
    timer = setTimeout(() => {
      void ensureInventories().then(build);
    }, BUILD_DELAY);
  }

  const tissueFiles = computed(() => files.value.filter((f) => !f.pbpk));
  async function editExample(example: Composition) {
    let at = example.id + ".composition.json";
    let next = 2;
    while (files.value.some((file) => file.path === at))
      at = example.id + "_" + next++ + ".composition.json";
    load(JSON.parse(JSON.stringify(example)), at);
    saved.value = "";
    problem.value = null;
    await ensureInventories();
    await build();
  }

  async function build(): Promise<void> {
    if (!doc.value) return;
    const mine = ++generation;
    const localIds = new Set(doc.value.phases?.map((p) => p.id));
    building.value = true;
    try {
      const result = await rpc().call<BuildResult>("composition.build", {
        readiness: studio ? true : "model",
        composition: doc.value,
        ...(path.value ? { path: path.value } : {}),
      });
      if (mine !== generation) return;
      if (result.defaults && (newInstances.size || newPhases.size)) {
        const added = new Set(
          volumes.value
            .filter((v) => v.members.every((m) => newInstances.has(m.instance)))
            .map((v) => v.id),
        );
        if (result.flat && added.size) {
          const liver = new Set(
            doc.value.instances.filter((i) => i.model.startsWith("pkdb.")).map((i) => i.id),
          );
          const pools = new Set(
            volumes.value
              .filter(
                (v) =>
                  added.has(v.id) &&
                  v.members.some((m) => liver.has(m.instance)) &&
                  doc.value?.mapping?.[v.id] === undefined &&
                  result.defaults?.[v.id] === undefined,
              )
              .map((v) => v.id),
          );
          const keys = new Set(
            result.flat.compartments.flatMap((c) =>
              c.phase_key && pools.has(c.id) ? [c.phase_key] : [],
            ),
          );
          const next = addLiverPools(
            doc.value,
            templates.value.find((t) => t.id === "liver"),
            keys,
          );
          if (next !== doc.value) {
            doc.value = next;
            return build();
          }
        }
        const matches = Object.fromEntries(
          Object.entries(result.defaults).filter(
            ([id, target]) =>
              volumes.value.some((v) => v.id === id) &&
              doc.value?.mapping?.[id] === undefined &&
              (added.has(id) || (typeof target === "string" && newPhases.has(target))),
          ),
        );
        clearDefaults();
        if (Object.keys(matches).length) {
          // Fold defaults into the addition, so one undo restores the old mapping.
          doc.value = applySuggestions(doc.value, matches);
          return build();
        }
      }
      messages.value = result.messages;
      readiness.value = result.readiness;
      flatEquations.value = null;
      if (inspected.value?.type === "flat") void loadEquations({ type: "flat" });
      // Only source pools belong in the cache. Local phases can be removed between builds.
      resolvedPhases.value = result.phases.filter((p) => !localIds.has(p.id));
      mappingSuggestions.value = result.suggestions ?? {};
      flat.value = result.flat ?? null;
    } catch (error) {
      if (mine !== generation) return;
      messages.value = [messageOf(error)];
      readiness.value = undefined;
      flat.value = null;
    } finally {
      if (mine === generation) building.value = false;
    }
  }

  async function save(): Promise<boolean> {
    if (!doc.value || !path.value) return false;
    if (building.value || !flat.value || newInstances.size || newPhases.size) {
      clearTimeout(timer);
      await ensureInventories();
      await build();
    }
    const current = doc.value;
    try {
      const result = await rpc().call<{ composition: Composition }>("composition.save", {
        path: path.value,
        composition: doc.value,
      });
      if (doc.value !== current) return false;
      // the service writes the composition as Python normalizes it
      if (serialize(result.composition) !== serialize(doc.value)) {
        doc.value = result.composition;
      }
      saved.value = serialize(result.composition);
      problem.value = null;
      if (!files.value.some((f) => f.path === path.value)) await refreshFiles();
      return true;
    } catch (error) {
      problem.value = messageOf(error);
      return false;
    }
  }

  return {
    create,
    scale,
    pbpkList,
    pbpkBuild,
    setPbpk,
    top,
    species,
    mappingSuggestions,
    templates,
    cellStates,
    expandedVolumes,
    toggleVolume,
    // state
    library,
    catalog,
    domainCatalog,
    domainLibrary,
    preset,
    phaseOrder,
    volumePhases,
    domainMap,
    files,
    path,
    doc,
    messages,
    readiness,
    flat,
    voxelVolume,
    building,
    sources,
    compScope,
    review,
    reviewJoin,
    previewReplacement,
    exportSbml,
    problem,
    selection,
    infos,
    inspected,
    // derived
    kinds,
    inventories,
    instanceErrors,
    joins,
    compartments,
    volumes,
    suggested,
    phases,
    hasPhaseKey,
    view,
    dirty,
    errors,
    warnings,
    targets,
    canUndo,
    canRedo,
    undoLabel,
    redoLabel,
    history,
    colorOf,
    rpc,
    // actions
    connect,
    open,
    load,
    ensureInventories,
    apply,
    undo,
    redo,
    travel,
    removeSelection,
    setView,
    makeManual,
    select,
    loadInfo,
    equationsOf,
    loadEquations,
    inspect,
    build,
    tissueFiles,
    editExample,
    save,
  };
});
