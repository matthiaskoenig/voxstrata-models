// The document store of the editor: the library, the open composition with its
// history, the inventories of its instances and the result of its last build.

import { defineStore } from "pinia";
import { computed, ref, shallowRef } from "vue";

import { type Transport, RpcError } from "../api/transport";
import type {
  BuildResult,
  CatalogPhase,
  Composition,
  CompositionFile,
  Inventory,
  LibraryModel,
  Message,
  ResolvedPhase,
  View,
} from "../api/types";
import {
  type Inventories,
  type Kinds,
  type ResolvedJoin,
  flatVolumes,
  resolveJoins,
  serialize,
  suggestions,
  withView,
} from "../model/composition";

export type Selection =
  | { type: "instance"; id: string }
  | { type: "join"; id: string }
  | { type: "compartment"; id: string }
  | { type: "phase"; id: string }
  | null;

/** the most steps the history keeps */
const HISTORY = 200;
/** the delay of a build after a change, in ms */
const BUILD_DELAY = 250;

function inventoryKey(model: string, args?: Record<string, unknown>): string {
  return `${model}|${JSON.stringify(args ?? {})}`;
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
  const library = ref<LibraryModel[]>([]);
  const catalog = ref<CatalogPhase[]>([]);
  const files = ref<CompositionFile[]>([]);
  const path = ref<string | null>(null);
  const doc = ref<Composition | null>(null);
  const saved = ref("");
  const past = ref<string[]>([]);
  const future = ref<string[]>([]);
  const cache = ref<Record<string, Inventory | Message>>({});
  const messages = ref<Message[]>([]);
  const resolvedPhases = ref<ResolvedPhase[]>([]);
  const flat = ref<Inventory | null>(null);
  const building = ref(false);
  const problem = ref<Message | null>(null);
  const selection = ref<Selection>(null);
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

  const inventories = computed<Inventories>(() => {
    const result: Inventories = {};
    for (const instance of doc.value?.instances ?? []) {
      const entry = cache.value[inventoryKey(instance.model, instance.args)];
      result[instance.id] = entry && "ports" in entry ? entry : undefined;
    }
    return result;
  });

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
  const volumes = computed(() =>
    doc.value ? flatVolumes(doc.value, inventories.value, joins.value) : [],
  );
  const suggested = computed(() =>
    doc.value ? suggestions(doc.value, inventories.value, kinds.value) : [],
  );
  const phases = computed<ResolvedPhase[]>(() => {
    const own = (doc.value?.phases ?? []).map((p) => ({
      id: p.id,
      phase_key: p.phase_key,
      fraction: p.fraction ?? null,
      name: p.name ?? null,
    }));
    const ids = new Set(own.map((p) => p.id));
    return [...own, ...resolvedPhases.value.filter((p) => !ids.has(p.id))];
  });
  const view = computed<View>(() => doc.value?.layout?.view ?? "containment");
  const dirty = computed(() => doc.value !== null && serialize(doc.value) !== saved.value);
  const errors = computed(() => messages.value.filter((m) => m.level === "error"));
  const warnings = computed(() => messages.value.filter((m) => m.level === "warning"));
  const canUndo = computed(() => past.value.length > 0);
  const canRedo = computed(() => future.value.length > 0);

  function colorOf(phaseKey: string | null | undefined): string {
    return catalog.value.find((p) => p.key === phaseKey)?.color ?? "#8b929b";
  }

  // --- loading ---------------------------------------------------------------

  async function connect(to: Transport): Promise<void> {
    transport.value = to;
    try {
      const [models, keys, listed] = await Promise.all([
        rpc().call<LibraryModel[]>("library.list"),
        rpc().call<CatalogPhase[]>("phases.catalog"),
        rpc().call<CompositionFile[]>("composition.list"),
      ]);
      library.value = models;
      catalog.value = keys;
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
    doc.value = composition;
    saved.value = serialize(composition);
    path.value = at;
    past.value = [];
    future.value = [];
    selection.value = null;
    messages.value = [];
    resolvedPhases.value = [];
    flat.value = null;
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

  // --- editing ---------------------------------------------------------------

  /** Change the document; `record` false for layout, which the history skips. */
  function apply(change: (c: Composition) => Composition, record = true): void {
    if (!doc.value) return;
    const before = doc.value;
    const after = change(before);
    if (after === before) return;
    if (record) {
      past.value = [...past.value.slice(-HISTORY + 1), serialize(before)];
      future.value = [];
    }
    doc.value = after;
    schedule();
  }

  function undo(): void {
    const previous = past.value.at(-1);
    if (!doc.value || previous === undefined) return;
    future.value = [...future.value, serialize(doc.value)];
    past.value = past.value.slice(0, -1);
    doc.value = JSON.parse(previous) as Composition;
    schedule();
  }

  function redo(): void {
    const next = future.value.at(-1);
    if (!doc.value || next === undefined) return;
    past.value = [...past.value, serialize(doc.value)];
    future.value = future.value.slice(0, -1);
    doc.value = JSON.parse(next) as Composition;
    schedule();
  }

  function setView(next: View): void {
    apply((c) => withView(c, next), false);
  }

  function select(next: Selection): void {
    selection.value = next;
  }

  // --- service ---------------------------------------------------------------

  function schedule(): void {
    clearTimeout(timer);
    timer = setTimeout(() => {
      void ensureInventories().then(build);
    }, BUILD_DELAY);
  }

  async function build(): Promise<void> {
    if (!doc.value) return;
    const mine = ++generation;
    building.value = true;
    try {
      const result = await rpc().call<BuildResult>("composition.build", {
        composition: doc.value,
        ...(path.value ? { path: path.value } : {}),
      });
      if (mine !== generation) return;
      messages.value = result.messages;
      resolvedPhases.value = result.phases;
      flat.value = result.flat ?? null;
    } catch (error) {
      if (mine !== generation) return;
      messages.value = [messageOf(error)];
      flat.value = null;
    } finally {
      if (mine === generation) building.value = false;
    }
  }

  async function save(): Promise<boolean> {
    if (!doc.value || !path.value) return false;
    try {
      const result = await rpc().call<{ composition: Composition }>("composition.save", {
        path: path.value,
        composition: doc.value,
      });
      // the service writes the composition as Python normalizes it
      if (serialize(result.composition) !== serialize(doc.value)) {
        doc.value = result.composition;
      }
      saved.value = serialize(result.composition);
      problem.value = null;
      return true;
    } catch (error) {
      problem.value = messageOf(error);
      return false;
    }
  }

  return {
    // state
    library,
    catalog,
    files,
    path,
    doc,
    messages,
    flat,
    building,
    problem,
    selection,
    // derived
    kinds,
    inventories,
    instanceErrors,
    joins,
    volumes,
    suggested,
    phases,
    view,
    dirty,
    errors,
    warnings,
    canUndo,
    canRedo,
    colorOf,
    // actions
    connect,
    open,
    load,
    ensureInventories,
    apply,
    undo,
    redo,
    setView,
    select,
    build,
    save,
  };
});
