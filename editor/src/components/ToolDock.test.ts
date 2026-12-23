import { enableAutoUnmount, mount, flushPromises } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { SCHEMA, type DomainPreset } from "../api/types";
import { useEditor } from "../store/editor";
import ToolDock from "./ToolDock.vue";
import DomainPreview from "./DomainPreview.vue";
import BoardDomains from "./BoardDomains.vue";

enableAutoUnmount(afterEach);
beforeEach(() => {
  setActivePinia(createPinia());
  const editor = useEditor();
  editor.load(
    {
      schema: SCHEMA,
      id: "trial",
      instances: [],
      domains: { tumor: null, A: ["fluid"] },
      phases: [{ id: "fluid", phase_key: "plasma" }],
    },
    null,
  );
  const preset: DomainPreset = {
    id: "Cube_quad_10",
    name: "Cube 10",
    shape: "cube",
    size: 10,
    trees: ["A", "P", "V", "B"],
    edges: { A: 21 },
    labels: ["parenchyma", "A", "P", "V", "B"],
    preview: true,
  };
  editor.domainLibrary = [preset, { ...preset, id: "Liver_10", name: "Liver 10", shape: "liver" }];
  editor.domainCatalog = [
    { id: "A", type: "vascular", phase_keys: ["plasma"], name: "Arterial tree" },
    { id: "tumor", type: "tissue", phase_keys: null, name: "Tumor" },
  ];
});

it("keeps all tools on the left and opens the inspector on selection", async () => {
  const editor = useEditor();
  const dock = mount(ToolDock);
  expect(dock.findAll(".side.left")).toHaveLength(1);
  expect(dock.find(".side.right").exists()).toBe(false);
  expect(dock.findAll(".heading")).toHaveLength(4);
  expect(dock.find("#dock-fields .board-fields").exists()).toBe(true);
  await dock.get(".models .heading").trigger("click");
  await dock.get(".inspector .heading").trigger("click");
  expect(dock.get(".inspector .heading").attributes("aria-expanded")).toBe("false");
  editor.select({ type: "phase", id: "fluid" });
  await flushPromises();
  expect(dock.get(".inspector .heading").attributes("aria-expanded")).toBe("true");
  expect(dock.get(".models .heading").attributes("aria-expanded")).toBe("false");
  expect(dock.get("#dock-inspector").text()).toContain("fluid");
  expect(editor.dirty).toBe(false);
  await dock.get(".models .heading").trigger("click");
});

it("maximizes one tool temporarily and restores the previous folds", async () => {
  const editor = useEditor();
  const dock = mount(ToolDock);
  const expanded = (group: string) => dock.get(`.${group} .heading`).attributes("aria-expanded");
  await dock.get(".domains .heading").trigger("click");
  await dock.get(".models .maximize").trigger("click");
  expect(expanded("models")).toBe("true");
  expect(expanded("inspector")).toBe("false");
  await dock.get('[aria-label="Restore dock"]').trigger("click");
  expect(expanded("domains")).toBe("false");
  expect(expanded("inspector")).toBe("true");
  await dock.get(".models .maximize").trigger("click");
  editor.select({ type: "phase", id: "fluid" });
  await flushPromises();
  expect(expanded("inspector")).toBe("true");
  expect(dock.get(".inspector .detail").attributes("data-selection")).toBe("phase");
  expect(expanded("domains")).toBe("false");
  expect(editor.dirty).toBe(false);
  await dock.get(".domains .heading").trigger("click");
});

it("loads a geometry with shared overrides, filters labels, detaches and undoes", async () => {
  const editor = useEditor();
  const dock = mount(ToolDock);
  const matrix = mount(BoardDomains);
  await dock.get('[name="domain-library"]').setValue("Liver_10");
  expect(editor.dirty).toBe(false);
  await dock.get("#dock-domains .btn").trigger("click");
  expect(editor.doc?.domain_library).toBe("Liver_10");
  expect(editor.doc?.domains).toEqual({
    parenchyma: null,
    A: ["fluid"],
    P: null,
    V: null,
    B: null,
  });
  expect(matrix.find('[name="domain-tumor"]').exists()).toBe(false);
  expect(dock.get("#dock-domains .loaded").text()).toBe("Loaded");
  await dock.get('[name="domain-library"]').setValue("Cube_quad_10");
  expect(dock.get("#dock-domains .info").text()).toContain("Liver 10");
  expect(editor.doc?.domain_library).toBe("Liver_10");
  await dock.get('[aria-label="Detach geometry"]').trigger("click");
  expect(editor.doc?.domain_library).toBeUndefined();
  expect(editor.doc?.domains?.A).toEqual(["fluid"]);
  expect(matrix.find('[name="domain-tumor"]').exists()).toBe(true);
  editor.undo();
  expect(editor.doc?.domain_library).toBe("Liver_10");
  editor.undo();
  expect(editor.doc?.domains).toEqual({ tumor: null, A: ["fluid"] });
});

it("previews only selected trees and highlights a tree without changing the model", async () => {
  const editor = useEditor();
  editor.loadPreset("Cube_quad_10");
  vi.spyOn(editor, "preview").mockResolvedValue({
    id: "Cube_quad_10",
    segments: { A: [[0, 0, 0, 1, 1, 1]], P: [[0, 1, 0, 1, 0, 1]] },
  });
  const panel = mount(DomainPreview, { props: { preset: editor.preset! } });
  await flushPromises();
  expect(panel.get('[data-tree="A"]').attributes("d")).toMatch(/^M.*L/);
  const history = editor.history.length;
  await panel.get(".keys button").trigger("click");
  expect(panel.get('[data-tree="P"]').attributes("opacity")).toBe("0.1");
  expect(editor.history).toHaveLength(history);
  editor.apply((c) => ({ ...c, domains: { P: null } }), "Only portal");
  await flushPromises();
  expect(panel.get('[data-tree="A"]').attributes("style")).toContain("display: none");
  expect(panel.get('[data-tree="P"]').attributes("opacity")).toBe("0.9");
});
