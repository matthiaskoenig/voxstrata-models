import { VueFlow } from "@vue-flow/core";
import { mount, flushPromises, enableAutoUnmount } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { nextTick } from "vue";
import { SCHEMA, type Inventory } from "../api/types";
import InspectorPanel from "../components/InspectorPanel.vue";
import VoxelVolume from "../components/VoxelVolume.vue";
import SbmlTooltip from "../components/SbmlTooltip.vue";
import PhasesPanel from "../components/PhasesPanel.vue";
import { useEditor } from "../store/editor";
import WiringView from "./WiringView.vue";
import ContainmentView from "./ContainmentView.vue";

enableAutoUnmount(afterEach);
beforeEach(async () => {
  setActivePinia(createPinia());
  const editor = useEditor();
  const flat: Inventory = {
    id: "liver",
    name: "Liver",
    ports: [],
    reactions: [],
    compartments: [{ id: "Vcell", size: 1, units: "litre", constant: true }],
    species: [{ id: "injury", compartment: "Vcell", units: "dimensionless" }],
    parameters: [
      { id: "necrosis", value: 0, units: "dimensionless", role: "output", constant: false },
    ],
    rules: [{ kind: "rate", variable: "necrosis", formula: "k * (1 - necrosis)" }],
  };
  await editor.connect({
    async call<T>(method: string) {
      if (method === "library.inventory") return flat as T;
      if (method === "composition.build") return { flat, phases: [], messages: [] } as T;
      return [] as T;
    },
  });
  editor.load(
    {
      schema: SCHEMA,
      id: "test",
      instances: [{ id: "cell", model: "liver" }],
      joins: [],
      phases: [
        { id: "cell", phase_key: "hepatocyte", value: 0.8 },
        { id: "fat", phase_key: "lipid", value: 0.1, part_of: "cell" },
      ],
      mapping: { Vcell: "cell" },
    },
    null,
  );
  await editor.ensureInventories();
  editor.flat = flat;
  editor.cellStates = [{ key: "necrotic", description: "Dead fraction", color: "#494949" }];
});
afterEach(() => {
  vi.useRealTimers();
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
});

function mockCanvas() {
  vi.stubGlobal(
    "ResizeObserver",
    class {
      observe() {}
      unobserve() {}
      disconnect() {}
    },
  );
  vi.spyOn(HTMLElement.prototype, "offsetWidth", "get").mockReturnValue(960);
  vi.spyOn(HTMLElement.prototype, "offsetHeight", "get").mockReturnValue(600);
  vi.spyOn(HTMLElement.prototype, "getBoundingClientRect").mockReturnValue(
    new DOMRect(0, 0, 960, 600),
  );
}

it("composes and maps only the joined top volume on one board", async () => {
  mockCanvas();
  const editor = useEditor();
  editor.load(
    {
      ...editor.doc!,
      instances: [
        { id: "a", model: "liver" },
        { id: "b", model: "liver" },
      ],
      joins: [{ id: "combined", members: ["a.Vcell", "b.Vcell"] }],
      mapping: { combined: "cell" },
      layout: { view: "fields" },
    },
    null,
  );
  const board = mount(WiringView);
  await flushPromises();
  expect(board.findAll(".node .mapping")).toHaveLength(0);
  expect(board.findAll(".top .mapping")).toHaveLength(1);
  expect(board.find(".board-fields").exists()).toBe(false);
  expect(board.find(".matrix").exists()).toBe(false);
  await board.get('[name="top-combined"]').setValue("fat");
  expect(editor.doc?.mapping).toEqual({ combined: "fat" });
  const canvas = board.getComponent(VueFlow);
  canvas.vm.$emit("connect", {
    source: "i:a",
    sourceHandle: "port|a|Vcell|r",
    target: "phases",
    targetHandle: "phase|cell",
  });
  expect(editor.doc?.mapping).toEqual({ combined: "fat" });
  canvas.vm.$emit("connect", {
    source: "top",
    sourceHandle: "top|combined|r",
    target: "phases",
    targetHandle: "phase|cell",
  });
  expect(editor.doc?.mapping).toEqual({ combined: "cell" });
  editor.undo();
  expect(editor.doc?.mapping).toEqual({ combined: "fat" });
});

it("orders renamed instance volumes by the top-level phase and colors both edges", async () => {
  mockCanvas();
  const editor = useEditor();
  const inv = editor.sources.cell!;
  inv.compartments.push({ id: "A", size: 1, units: "litre", constant: true });
  inv.ports.push(
    { id: "A", kind: "compartment", units: "litre" },
    { id: "Vcell", kind: "compartment", units: "litre" },
  );
  editor.catalog = [
    { key: "hepatocyte", color: "#5678ab", description: "cell" },
    { key: "lipid", color: "#ddae50", description: "lipid" },
  ];
  editor.load(
    {
      ...editor.doc!,
      joins: [{ id: "Z", members: ["cell.Vcell"] }],
      mapping: { Z: "cell", A: "fat" },
    },
    null,
  );
  const wrapper = mount(WiringView);
  await flushPromises();
  const order = (selector: string) => wrapper.findAll(selector).map((e) => e.text());
  expect(order(".top .jid")).toEqual(["Z", "A"]);
  expect(order(".node .pid")).toEqual(["Vcell", "A"]);
  const edges = () => wrapper.getComponent(VueFlow).props("edges")!;
  expect(
    edges()
      .filter((e) => e.id === "map|Z" || e.id.startsWith("j|Z|"))
      .map((e) => e.style),
  ).toMatchObject([{ stroke: "#5678ab" }, { stroke: "#5678ab" }]);
  await wrapper.get('[name="top-Z"]').setValue(":none");
  expect(order(".top .jid")).toEqual(["A", "Z"]);
  expect(order(".node .pid")).toEqual(["A", "Vcell"]);
  expect(edges().some((e) => e.id === "map|Z")).toBe(false);
});

it("keeps a grabbed chip under the pointer when the highlighted phase changes", async () => {
  mockCanvas();
  const wrapper = mount(ContainmentView);
  await flushPromises();
  const chip = wrapper.get('[data-id="c:Vcell"]');
  const start = (chip.element as HTMLElement).style.transform;
  const mouse = async (target: EventTarget, type: string, x: number, y: number) => {
    const point = wrapper.getComponent(VueFlow).vm.flowToScreenCoordinate({ x, y });
    const event = new MouseEvent(type, {
      bubbles: true,
      clientX: point.x,
      clientY: point.y,
      buttons: 1,
    });
    Object.defineProperty(event, "view", { value: window });
    target.dispatchEvent(event);
    await nextTick();
  };
  // Grab the top-left corner. The chip overlaps the second phase even
  // when the pointer is still in the gap between the two regions.
  await mouse(chip.element, "mousedown", 40, 78);
  await mouse(window, "mousemove", 44, 78);
  await mouse(window, "mousemove", 260, 60);
  expect(wrapper.find(".region.active").exists()).toBe(false);
  await mouse(window, "mouseup", 260, 60);
  expect((chip.element as HTMLElement).style.transform).toBe(start);
  expect(useEditor().canUndo).toBe(false);

  await mouse(chip.element, "mousedown", 40, 78);
  await mouse(window, "mousemove", 44, 78);
  await mouse(window, "mousemove", 90, 78);
  await mouse(window, "mousemove", 490, 48);
  expect(wrapper.get(".region.active .name").text()).toBe("fat");
  useEditor().mappingSuggestions = { Vcell: "cell" };
  await nextTick();
  expect((chip.element as HTMLElement).style.transform).not.toBe(start);
  await mouse(window, "mouseup", 490, 48);
  expect(useEditor().doc?.mapping?.Vcell).toBe("fat");
  expect(wrapper.find(".region.active").exists()).toBe(false);
  useEditor().undo();
  await nextTick();
  expect((chip.element as HTMLElement).style.transform).toBe(start);
});

it("ignores outdated suggestions for submodel IDs after a join", async () => {
  const editor = useEditor();
  editor.load(
    { ...editor.doc!, joins: [{ id: "combined", members: ["cell.Vcell"] }], mapping: {} },
    null,
  );
  editor.mappingSuggestions = { Vcell: "fat", combined: "cell" };
  const panel = mount(PhasesPanel);
  await panel.get("button.wide").trigger("click");
  expect(editor.doc?.mapping).toEqual({ combined: "cell" });
});

it("shows model compartments without inventing phase fractions", async () => {
  const editor = useEditor();
  editor.load({ ...editor.doc!, phases: [{ id: "cell", phase_key: "hepatocyte" }] }, null);
  const panel = mount(PhasesPanel);
  expect(panel.find(".budget").exists()).toBe(false);
  const chip = panel.get(".assignments button");
  expect(chip.attributes("aria-label")).toBe("Vcell · cell");
  await chip.trigger("click");
  expect(editor.selection).toEqual({ type: "compartment", id: "Vcell" });
});

it("maps and removes cell states without changing the voxel fractions", async () => {
  const editor = useEditor();
  editor.select({ type: "phase", id: "cell" });
  editor.templates = [
    { id: "liver", name: "Liver", description: "Liver", reference: "Blouin A", phases: [] },
  ];
  const panel = mount(PhasesPanel);
  expect(panel.text()).not.toContain("Blouin");
  expect(panel.text()).not.toContain("Typical composition");
  const inspector = mount(InspectorPanel);
  expect(panel.get(".overview").text()).toContain("80 % predefined");
  expect(panel.get(".phase .share").text()).toBe("70 %");
  await inspector.get("#state-necrotic").setValue("necrosis");
  expect(editor.doc?.phases?.[0]?.states).toEqual({ necrotic: "necrosis" });
  expect(panel.text()).toContain("necrotic · necrosis");
  expect(inspector.get(".rule").text()).toContain("dnecrosis/dt");
  await inspector.get("#state-necrotic").setValue("injury");
  expect(editor.doc?.phases?.[0]?.states).toEqual({ necrotic: "injury" });
  await inspector.get('[aria-label="Remove necrotic mapping"]').trigger("click");
  expect(editor.doc?.phases?.[0]?.states).toBeUndefined();
  expect(panel.get(".phase .share").text()).toBe("70 %");
  editor.undo();
  expect(editor.doc?.phases?.[0]?.states).toEqual({ necrotic: "injury" });
});

it("lists only unused phase keys and updates the list on removal and undo", async () => {
  const editor = useEditor();
  editor.catalog = ["hepatocyte", "lipid", "plasma"].map((key) => ({
    key,
    color: "#123456",
    description: key,
  }));
  editor.select({ type: "phase", id: "cell" });
  const panel = mount(PhasesPanel);
  const inspector = mount(InspectorPanel);
  const available = () => panel.findAll(".key-item").map((b) => b.attributes("data-phase-key"));
  expect(available()).toEqual([]);
  await panel.get(".add-phase").trigger("click");
  expect(available()).toEqual(["plasma"]);
  expect(inspector.get('option[value="lipid"]').attributes("disabled")).toBeDefined();
  await panel.get(".key-item").trigger("click");
  expect(editor.phases).toHaveLength(3);
  expect(panel.text()).not.toContain("Add a phase");
  expect(available()).toEqual([]);
  editor.removeSelection();
  await nextTick();
  expect(available()).toEqual([]);
  await panel.get(".add-phase").trigger("click");
  expect(available()).toEqual(["plasma"]);
  editor.undo();
  await nextTick();
  expect(available()).toEqual([]);
});

it("shows SBML annotations when hovering a mapped volume and hides them on drag", async () => {
  vi.useFakeTimers();
  const editor = useEditor();
  Object.assign(editor.flat!.compartments[0]!, {
    name: "Cell space",
    sbo_title: "physical compartment",
    sbo: "SBO:0000290",
    annotations: [
      { qualifier: "BQB_IS", resource: "https://identifiers.org/CL:0000182", title: "Hepatocyte" },
    ],
  });
  mount(SbmlTooltip);
  const panel = mount(PhasesPanel, { attachTo: document.body });
  const volume = panel.get('[data-sbml="Vcell"]');
  expect(volume.text()).toContain("Cell space");
  await volume.trigger("mouseover");
  await vi.advanceTimersByTimeAsync(250);
  const tip = document.querySelector('[role="tooltip"]');
  for (const field of [
    "Vcell",
    "Hepatocyte",
    "physical compartment",
    "SBO:0000290",
    "litre",
    "BQB_IS",
    "CL:0000182",
  ])
    expect(tip?.textContent).toContain(field);
  await volume.trigger("pointerdown");
  expect(document.querySelector('[role="tooltip"]')).toBeNull();
});

it("sets the total voxel volume independently of the phase fractions", async () => {
  const editor = useEditor();
  const panel = mount(VoxelVolume);
  const volume = panel.get(".volume input");
  await volume.setValue("1e-9");
  expect(editor.doc?.Vvoxel).toBe(1e-9);
  expect(editor.doc?.phases?.[0]?.value).toBe(0.8);
  await volume.setValue("-1");
  expect(editor.doc?.Vvoxel).toBe(1e-9);
  expect(panel.get('[role="alert"]').text()).toContain("positive");
  await volume.setValue("");
  expect(editor.doc).not.toHaveProperty("Vvoxel");
  editor.undo();
  expect(editor.voxelVolume).toBe(1e-9);
});

it("shows only the actual voxel scaling assignments and their initial sizes", () => {
  const editor = useEditor();
  editor.flat!.rules.push(
    { kind: "initial", variable: "Vcell", formula: "0.2 litre * (Vvoxel / 1 litre)" },
    { kind: "initial", variable: "other", formula: "some_Vvoxel + 1" },
  );
  editor.flat!.compartments[0]!.size = 2e-10;
  const panel = mount(VoxelVolume);
  expect(panel.findAll(".voxel-volume .rule")).toHaveLength(1);
  expect(panel.get(".voxel-volume .rule").text()).toContain("2e-10 L");
  expect(panel.get(".voxel-volume .rule").text()).toContain("Vvoxel / 1 litre");
});

it("distinguishes the native compartment from its size in the assembled voxel", async () => {
  vi.useFakeTimers();
  const editor = useEditor();
  editor.flat = {
    ...editor.flat!,
    compartments: [{ id: "Vcell", size: 2e-10, units: "litre", constant: true }],
    rules: [{ kind: "initial", variable: "Vcell", formula: "0.2 litre * (Vvoxel / 1 litre)" }],
  };
  mount(SbmlTooltip);
  const panel = mount(PhasesPanel, { attachTo: document.body });
  const volume = panel.get('[data-sbml="Vcell"]');
  volume.element.setAttribute("data-sbml-instance", "cell");
  await volume.trigger("mouseover");
  await vi.advanceTimersByTimeAsync(250);
  const text = document.querySelector('[role="tooltip"]')?.textContent;
  expect(text).toContain("Source size1");
  expect(text).toContain("In voxel (L)2e-10");
  expect(text).toContain("Vvoxel / 1 litre");
});

it("traces renamed variables across feedback, fields and phases without changing the model", async () => {
  mockCanvas();
  const editor = useEditor();
  const inv = editor.sources.cell!;
  inv.ports.push(
    { id: "Vcell", kind: "compartment", units: "litre" },
    { id: "injury", kind: "species", units: "dimensionless" },
    { id: "necrosis", kind: "output", units: "dimensionless" },
  );
  editor.load(
    {
      ...editor.doc!,
      joins: [{ id: "damage", members: ["cell.necrosis"] }],
      fields: [{ id: "heat", targets: ["injury"] }],
      phases: [{ id: "cell", phase_key: "hepatocyte", states: { necrotic: "damage" } }],
    },
    null,
  );
  editor.flat = {
    ...inv,
    dependencies: [
      ["Vcell", "injury", "concentration"],
      ["injury", "damage", "rate"],
      ["damage", "injury", "assignment"],
      ["damage", "damage", "rate"],
    ],
  };
  const board = mount(WiringView);
  await flushPromises();
  await board.get('.node [aria-label="Trace damage"]').trigger("click");
  expect(board.get('.top [data-sbml="damage"]').attributes("data-trace")).toBe("focus");
  expect(board.get('.node [data-sbml="Vcell"]').attributes("data-trace")).toBe("upstream");
  const drawer = board.get(".trace");
  expect(drawer.text()).toContain("Self · rate");
  expect(drawer.text()).toContain("Phase · cell");
  const field = drawer.get('[aria-label^="Field · heat"]');
  await field.trigger("mouseenter");
  expect(drawer.get(".path").text()).toMatch(/heat.*field input.*injury.*rate.*damage/);
  await drawer.get("select").setValue("injury");
  expect(board.get('.node [data-sbml="injury"]').attributes("data-trace")).toBe("focus");
  expect(board.get('.top [data-sbml="damage"]').attributes("data-trace")).toBe("feedback");
  await drawer.get('[aria-label="Close trace"]').trigger("click");
  expect(board.find(".trace").exists()).toBe(false);
  expect(editor.dirty).toBe(false);
});
