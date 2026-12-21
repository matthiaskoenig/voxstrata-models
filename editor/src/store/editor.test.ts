import { createPinia, setActivePinia } from "pinia";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { RpcError, type Transport } from "../api/transport";
import { type Composition, type Inventory, SCHEMA } from "../api/types";
import { setMapping } from "../model/composition";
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
            { id: "m.a", package: "m", kind: "cell", description: "", parameters: {} },
            { id: "m.b", package: "m", kind: "cell", description: "", parameters: {} },
          ];
        case "phases.catalog":
          return [{ key: "plasma", description: "", color: "#E88375" }];
        case "composition.list":
          return Object.keys(this.files).map((path) => ({ path }));
        case "composition.open":
          return { path: params.path, composition: this.files[params.path as string] };
        case "library.inventory":
          if (params.model === "m.broken") throw new RpcError(-32602, "needs arguments");
          return inventory(params.model as string);
        case "composition.build": {
          const c = params.composition as Composition;
          const unmapped = Object.keys(c.mapping ?? {}).length === 0;
          return {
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
    editor.apply((c) => setMapping(c, "Vext", undefined));
    expect(editor.dirty).toBe(true);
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

  it("keeps the layout out of the history", async () => {
    const editor = await opened();
    editor.setView("wiring");
    expect(editor.view).toBe("wiring");
    expect(editor.canUndo).toBe(false);
    expect(editor.dirty).toBe(true);
  });

  it("saves what the service writes, round trip", async () => {
    const editor = await opened();
    editor.apply((c) => ({ ...c, layout: {} }));
    expect(await editor.save()).toBe(true);
    expect(editor.dirty).toBe(false);
    expect(editor.doc).toEqual(FILE);
    expect(service.files["x.composition.json"]).toEqual(FILE);
  });

  it("reports an instance whose model cannot be built", async () => {
    const editor = await opened();
    editor.apply((c) => ({ ...c, instances: [...c.instances, { id: "x", model: "m.broken" }] }));
    await editor.ensureInventories();
    expect(editor.instanceErrors.x?.message).toBe("needs arguments");
    expect(editor.inventories.x).toBeUndefined();
  });
});
