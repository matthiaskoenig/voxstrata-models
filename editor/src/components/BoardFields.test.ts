import { enableAutoUnmount, mount } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { afterEach, expect, it } from "vitest";
import { SCHEMA, type Inventory } from "../api/types";
import { useEditor } from "../store/editor";
import BoardFields from "./BoardFields.vue";

enableAutoUnmount(afterEach);

it("assigns, transfers and removes voxel fields on the board", async () => {
  setActivePinia(createPinia());
  const editor = useEditor();
  const inventory: Inventory = {
    id: "model",
    name: "model",
    compartments: [],
    species: [],
    reactions: [],
    rules: [],
    ports: [],
    parameters: [{ id: "k", role: "input", units: "s-1", value: 1, constant: true }],
  };
  await editor.connect({
    async call<T>(method: string) {
      return (method === "library.inventory" ? inventory : []) as T;
    },
  });
  editor.load({ schema: SCHEMA, id: "trial", instances: [{ id: "a", model: "model" }] }, null);
  await editor.ensureInventories();
  const panel = mount(BoardFields);
  const control = (label: string) => panel.get(`[aria-label="${label}"]`);
  await control("Add field").setValue("protein");
  await control("Assign variable to protein").setValue("k");
  expect(editor.doc?.fields?.[0]?.targets).toEqual(["k"]);
  await control("Add field").setValue("value");
  expect(control("Assign variable to value").text()).toContain("← protein");
  await control("Assign variable to value").setValue("k");
  expect(editor.doc?.fields?.map((f) => f.targets)).toEqual([[], ["k"]]);
  await control("Unassign k from value").trigger("click");
  expect(editor.doc?.fields?.[1]?.targets).toEqual([]);
  await control("Remove field protein").trigger("click");
  expect(editor.doc?.fields?.map((f) => f.id)).toEqual(["value"]);
  editor.undo();
  expect(editor.doc?.fields?.length).toBe(2);
});
