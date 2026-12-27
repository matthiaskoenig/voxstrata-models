import { createPinia, setActivePinia } from "pinia";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { RpcError, type Transport } from "../api/transport";
import { type Composition, type Inventory, SCHEMA } from "../api/types";
import { renameJoin, setMapping } from "../model/composition";
import { useEditor } from "./editor";

const FILE: Composition = {
  schema: SCHEMA,
  id: "composed",
  instances: [
    { id: "a", model: "m.a" },
    { id: "b", model: "m.b" },
  ],
  auto_join: "equal",
  joins: [],
  phases: [{ id: "plasma", phase_key: "plasma", fraction: "f_voxel_ext" }],
  mapping: { Vext: "plasma" },
};

function inventory(id: string): Inventory {
  return {
    id,
    name: id,
    compartments: [{ id: "Vext", size: 1, units: "litre", constant: true }],
    species: [],
    parameters: [],
    reactions: [],
    rules: [],
    ports: [{ id: "Vext", kind: "compartment", units: "litre" }],
  };
}

class FakeService implements Transport {
  files: Record<string, Composition> = { "x.composition.json": structuredClone(FILE) };
  calls: string[] = [];

  async call<T>(method: string, params: Record<string, unknown> = {}): Promise<T> {
    this.calls.push(method);
    const answer = ((): unknown => {
      switch (method) {
        case "library.list":
          return [
            {
              id: "m.a",
              package: "m",
              kind: "metabolism",
              name: "",
              description: "",
              parameters: {},
            },
            {
              id: "m.b",
              package: "m",
              kind: "metabolism",
              name: "",
              description: "",
              parameters: {},
            },
          ];
        case "phases.catalog":
          return [{ key: "plasma", description: "", color: "#E88375" }];
        case "phases.templates":
          return [];
        case "phases.states":
          return [{ key: "necrotic", description: "", color: "#494949" }];
        case "composition.list":
          return Object.keys(this.files).map((path) => ({ path }));
        case "composition.open":
          return { path: params.path, composition: this.files[params.path as string] };
        case "library.inventory":
          if (params.model === "m.broken") throw new RpcError(-32602, "needs arguments");
          return inventory(params.model as string);
        case "composition.build": {
          const c = params.composition as Composition;
          if (c.instances[0]?.model === "pkdb.test") {
            const flat = inventory("test");
            flat.compartments[0]!.phase_key = "bile";
            const target = c.phases?.find((p) => p.phase_key === "bile");
            return {
              flat,
              messages: [],
              phases: c.phases ?? [],
              defaults: target && c.mapping?.Vext === undefined ? { Vext: target.id } : {},
            };
          }
          const unmapped = Object.keys(c.mapping ?? {}).length === 0;
          return {
            defaults: unmapped && c.phases?.length ? { Vext: "plasma" } : {},
            messages: unmapped
              ? [{ level: "error", code: "unmapped", message: "Vext", target: "Vext" }]
              : [],
            phases: (c.phases ?? []).map((p) => ({
              ...p,
              fraction: p.fraction ?? null,
              name: null,
            })),
          };
        }
        case "composition.save": {
          // the service normalizes: it drops an empty layout
          const { layout, ...rest } = params.composition as Composition;
          const written = layout && Object.keys(layout).length > 0 ? { ...rest, layout } : rest;
          this.files[params.path as string] = written;
          return { path: params.path, composition: written };
        }
        default:
          throw new RpcError(-32601, `no ${method}`);
      }
    })();
    return answer as T;
  }
}

describe("editor store", () => {
  let service: FakeService;

  beforeEach(() => {
    setActivePinia(createPinia());
    service = new FakeService();
  });

  async function opened() {
    const editor = useEditor();
    await editor.connect(service);
    await editor.open("x.composition.json");
    return editor;
  }

  it("loads the isolated editor without the Studio catalogs", async () => {
    const editor = await opened();
    expect(editor.problem).toBeNull();
    expect(service.calls.some((name) => name.startsWith("domains."))).toBe(false);
  });

  it("confirms an automatic join without changing its definition, then saves it", async () => {
    const editor = await opened();
    editor.makeManual("Vext");
    expect(editor.doc?.joins).toEqual([{ id: "Vext", members: ["a.Vext", "b.Vext"], keep: "a" }]);
    expect(editor.joins[0]?.automatic).toBe(false);
    editor.undo();
    expect(editor.joins[0]?.automatic).toBe(true);
    editor.redo();
    expect(await editor.save()).toBe(true);
    await editor.open("x.composition.json");
    expect(editor.joins[0]).toMatchObject({ automatic: false, keep: "a" });
  });

  it("keeps the top mapping when a short join is renamed and then removed", async () => {
    const editor = await opened();
    editor.apply((c) => ({ ...c, joins: [{ id: "Vext", keep: "a" }] }), "Join");
    editor.apply((c) => renameJoin(c, 0, "Vmerged", editor.joins[0]?.members), "Rename");
    expect(editor.volumes.map((v) => v.id)).toEqual(["Vmerged"]);
    expect(editor.doc?.mapping).toEqual({ Vmerged: "plasma" });
    editor.select({ type: "join", id: "Vmerged" });
    editor.removeSelection();
    expect(editor.doc?.mapping).toEqual({ Vext: "plasma" });
    editor.undo();
    expect(editor.doc?.mapping).toEqual({ Vmerged: "plasma" });
  });

  it("applies annotation defaults when adding models, even before an immediate save", async () => {
    const editor = await opened();
    editor.load({ ...FILE, instances: [], mapping: {} }, "example.composition.json");
    editor.apply((c) => ({ ...c, instances: [{ id: "first", model: "m.a" }] }), "Add model");
    expect(await editor.save()).toBe(true);
    expect(service.files["example.composition.json"]?.mapping).toEqual({ Vext: "plasma" });
    editor.undo();
    expect(editor.doc?.instances).toHaveLength(0);
    expect(editor.doc?.mapping).toEqual({});
    editor.redo();
    expect(editor.doc?.mapping).toEqual({ Vext: "plasma" });
    editor.apply((c) => setMapping(c, "Vext", undefined), "Unmap");
    await editor.build();
    expect(editor.doc?.mapping).toEqual({});
  });

  it("adds a missing annotated liver pool in one undo step without resizing other phases", async () => {
    const editor = await opened();
    const bile = { id: "canaliculus", phase_key: "bile", name: "Bile", value: 0.004 };
    editor.templates = [
      { id: "liver", name: "Liver", description: "", reference: "", phases: [bile] },
    ];
    const phases = [{ id: "plasma", phase_key: "plasma", value: 1 }];
    const instances = [{ id: "test", model: "pkdb.test" }];
    editor.load({ ...FILE, instances: [], phases, mapping: {} }, "example.composition.json");
    editor.apply((c) => ({ ...c, instances }), "Insert model");
    await editor.save();
    expect(editor.doc?.mapping).toEqual({ Vext: "canaliculus" });
    expect(editor.doc?.phases).toEqual([
      ...phases,
      { id: "canaliculus", phase_key: "bile", name: "Bile" },
    ]);
    editor.undo();
    expect(editor.doc?.phases).toEqual(phases);
    expect(editor.doc?.instances).toHaveLength(0);
    editor.apply((c) => ({ ...c, instances, mapping: { Vext: null } }), "Exclude volume");
    await editor.save();
    expect(editor.doc?.mapping).toEqual({ Vext: null });
    expect(editor.doc?.phases).toEqual(phases);
  });

  it("maps a new phase without replacing a manual exclusion", async () => {
    const editor = await opened();
    editor.load({ ...FILE, phases: [], mapping: {} }, "example.composition.json");
    editor.apply((c) => ({ ...c, phases: FILE.phases }), "Add plasma");
    await editor.build();
    expect(editor.doc?.mapping).toEqual({ Vext: "plasma" });
    editor.undo();
    editor.apply((c) => ({ ...c, phases: FILE.phases, mapping: { Vext: null } }), "Exclude volume");
    await editor.build();
    expect(editor.doc?.mapping).toEqual({ Vext: null });
  });

  it("releases a phase key immediately on deletion, before rebuilding", async () => {
    const editor = await opened();
    editor.select({ type: "phase", id: "plasma" });
    editor.removeSelection();
    expect(editor.hasPhaseKey("plasma")).toBe(false);
    editor.undo();
    expect(editor.hasPhaseKey("plasma")).toBe(true);
  });

  it("starts a composition from scratch, which the first save writes", async () => {
    const editor = await opened();
    editor.create("fresh", "new/fresh.composition.json");
    expect(editor.doc).toEqual({
      schema: "voxstrata.model-composition/1",
      id: "fresh",
      instances: [],
      auto_join: "first",
    });
    expect(editor.path).toBe("new/fresh.composition.json");
    expect(editor.dirty).toBe(true);
    expect(editor.canUndo).toBe(false);
    expect(Object.keys(service.files)).toEqual(["x.composition.json"]);

    expect(await editor.save()).toBe(true);
    expect(editor.dirty).toBe(false);
    expect(service.files["new/fresh.composition.json"]?.id).toBe("fresh");
    expect(editor.files.map((f) => f.path)).toContain("new/fresh.composition.json");
  });

  it("opens a composition with its inventories and its build", async () => {
    const editor = await opened();
    expect(editor.files.map((f) => f.path)).toEqual(["x.composition.json"]);
    expect(editor.inventories.a?.id).toBe("m.a");
    expect(editor.joins.map((j) => j.id)).toEqual(["Vext"]);
    expect(editor.volumes.map((v) => v.id)).toEqual(["Vext"]);
    expect(editor.messages).toEqual([]);
    expect(editor.dirty).toBe(false);
    expect(editor.colorOf("plasma")).toBe("#E88375");
  });

  it("undoes and redoes a change, and validates it", async () => {
    vi.useFakeTimers();
    const editor = await opened();
    editor.apply((c) => setMapping(c, "Vext", undefined), "Unmap Vext");
    expect(editor.dirty).toBe(true);
    expect(editor.undoLabel).toBe("Unmap Vext");
    expect(editor.canUndo).toBe(true);
    await vi.runAllTimersAsync();
    expect(editor.errors.map((m) => m.code)).toEqual(["unmapped"]);

    editor.undo();
    expect(editor.doc?.mapping).toEqual({ Vext: "plasma" });
    expect(editor.dirty).toBe(false);
    expect(editor.canRedo).toBe(true);
    editor.redo();
    expect(editor.doc?.mapping).toEqual({});
    await vi.runAllTimersAsync();
    expect(editor.errors).toHaveLength(1);
    vi.useRealTimers();
  });

  it("keeps the view out of the history", async () => {
    const editor = await opened();
    editor.setView("fields");
    expect(editor.view).toBe("fields");
    expect(editor.canUndo).toBe(false);
    // the view alone leaves the document unedited
    expect(editor.dirty).toBe(false);
  });

  it("undoes in the current view", async () => {
    const editor = await opened();
    editor.apply((c) => setMapping(c, "Vext", null), "Map Vext to no phase volume");
    editor.setView("containment");
    editor.undo();
    expect(editor.doc?.mapping).toEqual({ Vext: "plasma" });
    expect(editor.view).toBe("containment");
  });

  it("keeps a history of labelled actions to travel in", async () => {
    const editor = await opened();
    editor.apply((c) => setMapping(c, "Vext", null), "first");
    editor.apply((c) => setMapping(c, "Vext", undefined), "second");
    editor.apply((c) => setMapping(c, "Vext", "plasma"), "third");
    // a change which changes nothing is no action
    editor.apply((c) => setMapping(c, "Vext", "plasma"), "nothing");
    expect(editor.history).toEqual([
      { label: "first", done: true },
      { label: "second", done: true },
      { label: "third", done: true },
    ]);
    editor.travel(1);
    expect(editor.doc?.mapping).toEqual({ Vext: null });
    expect(editor.history.map((h) => h.done)).toEqual([true, false, false]);
    expect(editor.redoLabel).toBe("second");
    editor.travel(3);
    expect(editor.doc?.mapping).toEqual({ Vext: "plasma" });
    editor.travel(0);
    expect(editor.dirty).toBe(false);
    // a new action drops the undone ones
    editor.apply((c) => setMapping(c, "Vext", null), "other");
    expect(editor.history).toEqual([{ label: "other", done: true }]);
  });

  it("removes the selected instance, and undoes it", async () => {
    const editor = await opened();
    editor.select({ type: "instance", id: "b" });
    expect(editor.removeSelection()).toBe(true);
    expect(editor.doc?.instances.map((i) => i.id)).toEqual(["a"]);
    expect(editor.selection).toBeNull();
    expect(editor.undoLabel).toBe("Remove instance b");
    editor.undo();
    expect(editor.doc?.instances.map((i) => i.id)).toEqual(["a", "b"]);
    // an automatic join is no element of the composition to remove
    editor.select({ type: "join", id: "Vext" });
    expect(editor.removeSelection()).toBe(false);
  });

  it("removes a selected field and phase, and unmaps a compartment", async () => {
    const editor = await opened();
    editor.apply((c) => ({ ...c, fields: [{ id: "p", targets: ["x"] }] }), "Add field p");
    editor.select({ type: "field", id: "p" });
    expect(editor.removeSelection()).toBe(true);
    expect(editor.doc?.fields).toBeUndefined();
    editor.select({ type: "compartment", id: "Vext" });
    expect(editor.removeSelection()).toBe(true);
    expect(editor.doc?.mapping).toEqual({});
    editor.select({ type: "phase", id: "plasma" });
    expect(editor.removeSelection()).toBe(true);
    expect(editor.doc?.phases).toEqual([]);
    expect(editor.history.map((h) => h.label)).toEqual([
      "Add field p",
      "Remove field p",
      "Unmap Vext",
      "Remove phase plasma",
    ]);
  });

  it("saves what the service writes, round trip", async () => {
    const editor = await opened();
    editor.apply((c) => ({ ...c, layout: {} }), "Layout");
    expect(await editor.save()).toBe(true);
    expect(editor.dirty).toBe(false);
    expect(editor.doc).toEqual(FILE);
    expect(service.files["x.composition.json"]).toEqual(FILE);
  });

  it("reports an instance whose model cannot be built", async () => {
    const editor = await opened();
    editor.apply(
      (c) => ({ ...c, instances: [...c.instances, { id: "x", model: "m.broken" }] }),
      "Add m.broken",
    );
    await editor.ensureInventories();
    expect(editor.instanceErrors.x?.message).toBe("needs arguments");
    expect(editor.inventories.x).toBeUndefined();
  });
});
