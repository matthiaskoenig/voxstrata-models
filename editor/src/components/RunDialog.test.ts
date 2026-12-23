import { enableAutoUnmount, flushPromises, mount } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { afterEach, beforeEach, expect, it, vi } from "vitest";

import { SCHEMA, type Composition, type VoxelRun } from "../api/types";
import { useEditor } from "../store/editor";
import RunDialog from "./RunDialog.vue";

enableAutoUnmount(afterEach);
beforeEach(() => setActivePinia(createPinia()));

const example: Composition = {
  schema: SCHEMA,
  id: "example",
  instances: [
    { id: "cell", model: "spt.spt_liver" },
    { id: "state", model: "blocks.tumor_state" },
  ],
};

function field(values: number[]) {
  return btoa(String.fromCharCode(...new Uint8Array(new Float32Array(values).buffer)));
}

const result: VoxelRun = {
  dims: [1, 1, 1],
  times: [0, 20],
  residual: 0,
  steps: 20,
  fields: { "cells.necrosis": field([0, 0.125]), "cells.tumor": field([0.25, 0.21875]) },
  saved: {
    id: "run",
    created: "2026-12-22T01:00:00Z",
    store: "/runs/run/result.zarr",
    studio: true,
    geometry: "channel",
    composition: "example",
  },
};

it("runs a small example with no board and opens the selected state and time", async () => {
  const editor = useEditor();
  vi.spyOn(editor, "runCatalog").mockResolvedValue({
    available: ["channel"],
    examples: [{ geometry: "channel", composition: example }],
    runs: [],
  });
  const run = vi.spyOn(editor, "simulate").mockResolvedValue(result);
  const launch = vi.spyOn(editor, "launchStudio").mockResolvedValue({});
  const panel = mount(RunDialog);
  panel.get("dialog").element.showModal = vi.fn();
  await panel.get("button").trigger("click");
  await flushPromises();
  await panel.get("dialog .primary").trigger("click");
  await flushPromises();
  expect(run).toHaveBeenCalledWith("channel", example);
  expect(editor.doc).toBeNull();
  expect(panel.get("output").text()).toBe("12.5%");
  expect(panel.get(".fractions").text()).toContain("Healthy 65.63%");
  await panel.get("[name=result-field]").setValue("cells.tumor");
  await panel.get("[name=result-frame]").setValue("0");
  expect(panel.get("output").text()).toBe("25%");
  expect(panel.get(".fractions").text()).toContain("Healthy 75.00%");
  await panel.get(".saved button").trigger("click");
  expect(launch).toHaveBeenCalledWith("run", "cells.tumor", 0, 0);
});

it("keeps saved results available without a simulator and hides system boards", async () => {
  const editor = useEditor();
  editor.files = [
    { path: "system.composition.json", pbpk: true },
    { path: "tissue.composition.json" },
  ];
  expect(editor.tissueFiles).toEqual([{ path: "tissue.composition.json" }]);
  vi.spyOn(editor, "runCatalog").mockResolvedValue({
    available: [],
    examples: [],
    runs: [result.saved!],
  });
  const reopen = vi.spyOn(editor, "reopen").mockResolvedValue(result);
  const panel = mount(RunDialog);
  panel.get("dialog").element.showModal = vi.fn();
  await panel.get("button").trigger("click");
  await flushPromises();
  expect(panel.get("dialog .primary").attributes("disabled")).toBeDefined();
  await panel.get("[name=saved-run]").setValue("run");
  await flushPromises();
  expect(reopen).toHaveBeenCalledWith("run");
  expect(panel.get<HTMLInputElement>("[name=saved-store]").element.value).toBe(result.saved!.store);
});
