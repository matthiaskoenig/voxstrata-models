import { enableAutoUnmount, mount } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { afterEach, expect, it, vi } from "vitest";
import { SCHEMA, type Inventory } from "../api/types";
import { useEditor } from "../store/editor";
import CompDialog from "./CompDialog.vue";

enableAutoUnmount(afterEach);
afterEach(() => vi.restoreAllMocks());

it("exposes a local port, deletes its target by port, restores it and exposes it on top", async ({
  onTestFinished,
}) => {
  setActivePinia(createPinia());
  const editor = useEditor();
  editor.load({ schema: SCHEMA, id: "trial", instances: [{ id: "cell", model: "m.cell" }] }, null);
  const source: Inventory = {
    id: "m.cell",
    name: "Cell",
    compartments: [],
    species: [],
    reactions: [],
    parameters: [],
    rules: [],
    ports: [{ id: "S", kind: "species", units: "mmole" }],
  };
  await editor.connect({
    async call<T>(method: string) {
      return (method === "library.inventory" ? source : []) as T;
    },
  });
  await editor.ensureInventories();
  editor.compScope = "cell";
  const prototype = window.HTMLDialogElement.prototype;
  const previous = Object.getOwnPropertyDescriptor(prototype, "showModal");
  prototype.showModal = vi.fn();
  onTestFinished(() => {
    if (previous) Object.defineProperty(prototype, "showModal", previous);
    else Reflect.deleteProperty(prototype, "showModal");
  });
  const panel = mount(CompDialog);
  const select = (value: string) => panel.get("[name=comp-target]").setValue(value);
  const tab = (name: string) =>
    panel
      .findAll("nav button")
      .find((b) => b.text() === name)!
      .trigger("click");
  await select("S");
  await panel.get("form").trigger("submit");
  expect(editor.doc?.instances[0]?.ports).toEqual({ S_port: "S" });
  await tab("Deletions");
  await select("port:S_port");
  await panel.get("form").trigger("submit");
  expect(editor.doc?.instances[0]?.deletions).toEqual(["port:S_port"]);
  expect(editor.inventories.cell?.ports).toEqual([]);
  await panel.get('[aria-label="Restore port:S_port"]').trigger("click");
  await panel.get("[name=comp-scope]").setValue("");
  await tab("Ports");
  await select("cell.S");
  await panel.get("input").setValue("substrate");
  await panel.get("form").trigger("submit");
  expect(editor.doc?.ports).toEqual({ substrate: "cell.S" });
  expect(panel.get("footer button").attributes("disabled")).toBeDefined();
});
