import { enableAutoUnmount, mount, flushPromises } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { afterEach, expect, it, vi } from "vitest";
import { SCHEMA, type Inventory, type Composition } from "../api/types";
import { useEditor } from "../store/editor";
import ReplacementPreview from "./ReplacementPreview.vue";
import { disconnect, resolveJoins } from "../model/composition";
import { replacementRows } from "../model/replacements";

enableAutoUnmount(afterEach);
afterEach(() => {
  vi.useRealTimers();
  vi.restoreAllMocks();
});

function source(id: string, scale: number, dimension = "time"): Inventory {
  const units = scale === 1 ? "second" : "min";
  return {
    id,
    name: id,
    compartments: [],
    species: [],
    parameters: [],
    reactions: [],
    rules: [{ variable: "t", kind: "initial", formula: "d / v" }],
    ports: [{ id: "t", kind: "input", units }],
    unit_profiles: { t: { label: units, scale, dimension } },
  };
}
const board: Composition = {
  id: "test",
  schema: SCHEMA,
  instances: [
    { id: "a", model: "m.a" },
    { id: "b", model: "m.b", prefix: "copy" },
  ],
};
const proposal: Composition = {
  ...board,
  joins: [{ id: "duration", members: ["a.t", "b.t"], keep: "a" }],
};

it("previews actual math without editing the board and commits a single reversible conversion", async ({
  onTestFinished,
}) => {
  vi.useFakeTimers({ toFake: ["setTimeout", "clearTimeout"] });
  const proto = HTMLDialogElement.prototype;
  const previous = Object.getOwnPropertyDescriptor(proto, "showModal");
  proto.showModal = vi.fn();
  onTestFinished(() => {
    if (previous) Object.defineProperty(proto, "showModal", previous);
    else Reflect.deleteProperty(proto, "showModal");
  });
  setActivePinia(createPinia());
  const editor = useEditor();
  editor.load(board, null);
  await editor.connect({
    async call<T>(method: string, params?: Record<string, unknown>) {
      return (
        method === "library.inventory"
          ? source(String(params?.model), params?.model === "m.a" ? 60 : 1)
          : []
      ) as T;
    },
  });
  await editor.ensureInventories();
  editor.flat = { ...source("before", 60), reactions: [{ id: "flux", formula: "copy__t * v" }] };
  const preview = vi.spyOn(editor, "previewReplacement").mockResolvedValue({
    messages: [],
    phases: [],
    flat: {
      ...source("after", 60),
      rules: [],
      reactions: [{ id: "flux", formula: "duration / cf_duration_b * v" }],
    },
  });
  editor.reviewJoin("duration", proposal);
  const panel = mount(ReplacementPreview);
  panel.get("dialog").element.close = vi.fn();
  expect(panel.text()).toContain("Conversion required");
  expect(panel.get(".primary").attributes("disabled")).toBeDefined();
  expect(preview).not.toHaveBeenCalled();
  await panel.get(".factor button").trigger("click");
  await vi.advanceTimersByTimeAsync(200);
  await flushPromises();
  expect(preview).toHaveBeenCalledOnce();
  expect(panel.text()).toContain("Delete initial assignment");
  expect(panel.text()).toContain("− copy__t * v");
  expect(panel.text()).toContain("+ duration / cf_duration_b * v");
  expect(editor.doc?.joins).toBeUndefined();
  await panel.get(".primary").trigger("click");
  expect(editor.doc?.joins?.[0]?.conversion_factors).toEqual({ b: 1 / 60 });
  editor.undo();
  expect(editor.doc?.joins).toBeUndefined();
});

it("blocks dimension mismatch, even with an explicit scale", () => {
  const models = { a: source("a", 1), b: source("b", 1, "length") };
  const join = resolveJoins(proposal, models, {})[0]!;
  const rows = replacementRows(
    join,
    { ...proposal.joins![0]!, conversion_factors: { b: 1 } },
    models,
  );
  expect(rows[1]).toMatchObject({ blocked: true, status: "Incompatible dimensions" });
});

it("removes obsolete member factors on disconnect", () => {
  const c: Composition = {
    ...board,
    instances: [...board.instances, { id: "c", model: "m.c" }],
    joins: [
      {
        id: "duration",
        keep: "a",
        members: ["a.t", "b.t", "c.t"],
        conversion_factors: { b: 1 / 60, c: 1 / 60 },
      },
    ],
  };
  const next = disconnect(c, {}, {}, { instance: "b", element: "t" });
  expect(next.joins?.[0]?.conversion_factors).toEqual({ c: 1 / 60 });
  const changed = disconnect(c, {}, {}, { instance: "a", element: "t" });
  expect(changed.joins?.[0]?.conversion_factors).toBeUndefined();
});
