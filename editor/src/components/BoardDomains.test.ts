import { enableAutoUnmount, mount } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { afterEach, expect, it, vi } from "vitest";
import { SCHEMA } from "../api/types";
import { addPhase, removePhase, updatePhase } from "../model/composition";
import { useEditor } from "../store/editor";
import BoardDomains from "./BoardDomains.vue";
import DomainLibrary from "./DomainLibrary.vue";
import DomainPreview from "./DomainPreview.vue";
import { useDomainBoard } from "./domainBoard";
import { TREE_COLORS } from "../model/ui";

enableAutoUnmount(afterEach);

it("distinguishes defaults, explicit phase sets and excluded domains through edits and undo", async () => {
  setActivePinia(createPinia());
  const editor = useEditor();
  editor.domainCatalog = [
    { id: "tumor", type: "tissue", name: "Tumor", phase_keys: null },
    { id: "A", type: "vascular", name: "Arterial tree", phase_keys: ["plasma", "erythrocyte"] },
    { id: "B", type: "biliary", name: "Biliary tree", phase_keys: ["bile"] },
  ];
  editor.load(
    {
      schema: SCHEMA,
      id: "trial",
      instances: [],
      phases: [
        { id: "fluid", phase_key: "plasma" },
        { id: "duct", phase_key: "bile" },
      ],
    },
    null,
  );
  const panel = mount(BoardDomains);
  const box = (name: string) => panel.get<HTMLInputElement>('[name="' + name + '"]');
  expect(box("phase-A-fluid").element.checked).toBe(true);
  expect(box("phase-A-duct").element.checked).toBe(false);
  expect(box("phase-B-duct").element.checked).toBe(true);
  expect(box("phase-tumor-fluid").element.checked).toBe(true);
  expect(editor.dirty).toBe(false);
  await box("phase-A-fluid").setValue(false);
  expect(editor.doc?.domains).toEqual({ tumor: null, A: [], B: null });
  await box("domain-tumor").setValue(false);
  expect(box("phase-tumor-fluid").element.disabled).toBe(true);
  await box("phase-A-fluid").setValue(true);
  editor.apply((c) => updatePhase(c, "fluid", { id: "blood" }), "Rename");
  expect(editor.doc?.domains).toEqual({ A: ["blood"], B: null });
  editor.apply((c) => removePhase(c, "blood"), "Remove");
  expect(editor.doc?.domains?.A).toEqual([]);
  editor.undo();
  editor.apply((c) => addPhase(c, "erythrocyte").composition, "Add red cells");
  await panel.vm.$nextTick();
  expect(box("phase-A-erythrocyte").element.checked).toBe(false);
  await panel.get(".reset").trigger("click");
  expect(box("phase-A-erythrocyte").element.checked).toBe(true);
  expect(editor.doc?.domains).toEqual({ A: null, B: null });
});

it("connects only enabled geometry labels and resolves phase IDs on both ends of a drag", async () => {
  setActivePinia(createPinia());
  const editor = useEditor();
  editor.domainCatalog = [
    { id: "parenchyma", type: "tissue", name: "Liver parenchyma", phase_keys: null },
    { id: "tumor", type: "tissue", name: "Tumor", phase_keys: null },
    { id: "A", type: "vascular", name: "Arterial tree", phase_keys: ["plasma"] },
    { id: "B", type: "biliary", name: "Biliary tree", phase_keys: ["bile"] },
  ];
  editor.domainLibrary = [
    {
      id: "Liver_10",
      name: "Liver 10",
      shape: "liver",
      size: 10,
      trees: ["A", "B"],
      labels: ["parenchyma", "A", "B"],
      edges: { A: 21, B: 21 },
      preview: true,
    },
  ];
  editor.load(
    {
      schema: SCHEMA,
      id: "trial",
      instances: [],
      phases: [
        { id: "fluid", phase_key: "plasma" },
        { id: "duct", phase_key: "bile" },
      ],
      domain_library: "Liver_10",
      domains: { parenchyma: null, A: null },
    },
    null,
  );
  const graph = useDomainBoard();
  const panel = mount(BoardDomains);
  expect(graph.links().map((link) => link.id)).toEqual([
    "geometry|parenchyma",
    "domain|parenchyma|fluid",
    "domain|parenchyma|duct",
    "geometry|A",
    "domain|A|fluid",
  ]);
  expect(panel.findAll(".ports")).toHaveLength(2);
  expect(graph.links().find((link) => link.id === "geometry|A")).toMatchObject({
    source: "geometry",
    target: "domains",
    sourceHandle: "geometry",
    targetHandle: "label|A",
    style: { stroke: TREE_COLORS.A },
  });
  const a = {
    source: "domains",
    sourceHandle: "domain|A",
    target: "phases",
    targetHandle: "phase|duct",
  };
  const reverse = {
    source: a.target,
    target: a.source,
    sourceHandle: a.targetHandle,
    targetHandle: a.sourceHandle,
  };
  expect(graph.connection(a)).toEqual({ domain: "A", phase: "duct" });
  expect(graph.connection(reverse)).toEqual(graph.connection(a));
  expect(graph.connection({ ...a, sourceHandle: "domain|B" })).toBeUndefined();
  expect(graph.connection({ ...a, targetHandle: "phase|missing" })).toBeUndefined();
  expect(graph.connection({ ...a, source: "top" })).toBeUndefined();
  const history = editor.history.length;
  graph.bind("A", "fluid", true);
  expect(editor.history).toHaveLength(history);
  graph.bind("A", "duct", true);
  await panel.vm.$nextTick();
  expect(panel.get<HTMLInputElement>('[name="phase-A-duct"]').element.checked).toBe(true);
  expect(graph.links().find((link) => link.id === "domain|A|duct")).toMatchObject(a);
  graph.bind("A", "fluid", false);
  expect(editor.doc?.domains?.A).toEqual(["duct"]);
  editor.undo();
  editor.undo();
  expect(editor.doc?.domains?.A).toBeNull();
  editor.loadPreset("");
  expect(graph.links().every((link) => link.source === "domains")).toBe(true);
  expect(graph.links().map((link) => link.id)).toContain("domain|A|fluid");
});

it("traces phase and domain links without mutating defaults or drawing unresolved phases", async () => {
  setActivePinia(createPinia());
  const editor = useEditor();
  editor.domainCatalog = [
    { id: "A", type: "vascular", name: "Arterial tree", phase_keys: ["plasma"] },
    { id: "B", type: "biliary", name: "Biliary tree", phase_keys: ["bile"] },
  ];
  editor.load(
    {
      schema: SCHEMA,
      id: "trial",
      instances: [],
      domains: { A: null, B: ["duct", "unknown"] },
      phases: [
        { id: "fluid", phase_key: "plasma" },
        { id: "duct", phase_key: "bile" },
      ],
    },
    null,
  );
  const graph = useDomainBoard();
  const panel = mount(BoardDomains);
  await panel.get("tbody tr").trigger("pointerenter");
  expect(panel.emitted("trace")?.[0]).toEqual(["A"]);
  expect(graph.links("A")).toMatchObject([
    { id: "domain|A|fluid", style: { opacity: 1 } },
    { id: "domain|B|duct", style: { opacity: 0.12 } },
  ]);
  expect(graph.links(undefined, "duct")).toMatchObject([
    { id: "domain|A|fluid", style: { opacity: 0.12 } },
    { id: "domain|B|duct", style: { opacity: 1 } },
  ]);
  expect(editor.dirty).toBe(false);
});

it("loads and previews the pressure channel through its parenchyma label only", async () => {
  setActivePinia(createPinia());
  const editor = useEditor();
  editor.domainCatalog = [
    { id: "parenchyma", type: "tissue", name: "Liver parenchyma", phase_keys: null },
    { id: "A", type: "vascular", name: "Arterial tree", phase_keys: ["plasma"] },
  ];
  editor.domainLibrary = [
    {
      id: "Pressure_channel_8",
      shape: "channel",
      name: "Pressure channel",
      size: 8,
      labels: ["parenchyma"],
      trees: [],
      edges: {},
      preview: true,
    },
  ];
  editor.load(
    { schema: SCHEMA, id: "trial", instances: [], phases: [{ id: "fluid", phase_key: "plasma" }] },
    null,
  );
  const library = mount(DomainLibrary);
  expect(library.get("option").text()).toContain("8 × 1 × 1");
  await library.get(".btn").trigger("click");
  expect(editor.domainMap).toEqual({ parenchyma: null });
  const preview = vi.spyOn(editor, "preview");
  const panel = mount(DomainPreview, { props: { preset: editor.preset! } });
  expect(panel.findAll(".voxels i")).toHaveLength(8);
  expect(panel.text()).toContain("100 µm");
  expect(preview).not.toHaveBeenCalled();
  expect(
    useDomainBoard()
      .links()
      .map((link) => link.id),
  ).toEqual(["geometry|parenchyma", "domain|parenchyma|fluid"]);
});
