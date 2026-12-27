import { enableAutoUnmount, flushPromises, mount } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { SCHEMA, type PbpkSystem, type VesselPort } from "../api/types";
import { useEditor } from "../store/editor";
import SystemView from "./SystemView.vue";

enableAutoUnmount(afterEach);
const ports: VesselPort[] = (["A", "P", "V", "A", "V"] as const).map((tree, i) => ({
  tree,
  organ: i < 3 ? "liver" : "kidney",
  source: "start" + i,
  target: "end" + i,
  flow: "Q" + i,
  reaction: "J" + i,
  law: "rate" + i,
}));
const info = { reactions: [], inputs: [], outputs: [] };
const result: PbpkSystem = {
  id: "drug_body",
  amount_unit: "mmole",
  time_unit: "min",
  ports,
  modules: { body: info, liver: info, kidney: info },
  external_returns: {},
};
beforeEach(() => {
  setActivePinia(createPinia());
  const editor = useEditor();
  editor.load(
    { id: "demo", schema: SCHEMA, instances: [{ id: "cell", model: "pkdb.drug_liver" }] },
    "demo.composition.json",
  );
  editor.scale = "body";
  editor.domainLibrary = [
    {
      id: "Liver_10",
      name: "Liver 10",
      trees: ["A", "P", "V", "B"],
      shape: "liver",
      size: 10,
      edges: {},
      labels: [],
      preview: false,
    },
  ];
  vi.spyOn(editor, "pbpkList").mockResolvedValue(["icg", "drug"]);
  vi.spyOn(editor, "pbpkBuild").mockResolvedValue(result);
});
it("previews the matching drug without editing, then selects the organ and vessel", async () => {
  const editor = useEditor();
  const view = mount(SystemView);
  await flushPromises();
  expect(editor.pbpkBuild).toHaveBeenCalledWith({
    model: "drug",
    liver: "lumped",
    kidney: "lumped",
  });
  expect(editor.dirty).toBe(false);
  expect(view.findAll(".links button")).toHaveLength(5);
  await view.get("[name=vessel]").setValue("J1");
  expect(view.get(".law").text()).toBe("rate1");
  await view.findAll("article button")[1]!.trigger("click");
  expect(editor.scale).toBe("kidney");
  expect(view.findAll(".links button")).toHaveLength(2);
  expect(view.get(".law").text()).toBe("rate3");
  expect(view.get("[name=kidney-geometry]").text()).not.toContain("Liver 10");
});
it("persists independent geometries, removes stale tissue links and supports undo", async () => {
  const editor = useEditor();
  const view = mount(SystemView);
  await flushPromises();
  await view.get("[name=liver-geometry]").setValue("Liver_10");
  await view.get("[name=liver_tissue]").setValue("@board");
  await view.get("[name=kidney-geometry]").setValue("capillary");
  await view.get("[name=liver-geometry]").setValue("sinusoid");
  await flushPromises();
  expect(editor.doc?.pbpk).toEqual({ model: "drug", liver: "sinusoid", kidney: "capillary" });
  expect(view.find("[name=liver_tissue]").exists()).toBe(false);
  editor.undo();
  expect(editor.doc?.pbpk?.liver_tissue).toBe("@board");
  editor.travel(0);
  expect(editor.dirty).toBe(false);
});
it("ignores a stale model response after switching to a different abstraction", async () => {
  const editor = useEditor();
  let complete!: (value: PbpkSystem) => void;
  vi.mocked(editor.pbpkBuild).mockReturnValueOnce(
    new Promise((resolve) => {
      complete = resolve;
    }),
  );
  const view = mount(SystemView);
  await flushPromises();
  await view.get("[name=liver-geometry]").setValue("lobulus");
  await flushPromises();
  complete({ ...result, id: "old" });
  await flushPromises();
  expect(view.get(".body-head").text()).toContain("drug_body");
  expect(view.get(".diagram").text()).toContain("Lobulus");
});

it("shows bile returning to the gallbladder, inspects gut drainage and edits meal times", async () => {
  const editor = useEditor();
  const b: VesselPort = {
    organ: "liver",
    tree: "B",
    reaction: "LI__BIL",
    source: "LI__Cic_drug",
    target: "Cbile_drug",
    tissue_species: "Cbile_drug",
    tissue_phase: "bile",
    flux: "flux_LI__BIL",
    flow: "B outlet",
    law: "secretion",
  };
  vi.mocked(editor.pbpkBuild).mockImplementation(async (spec) => ({
    ...result,
    ports: [...ports, b],
    bile: {
      pool: "Vbile",
      signal: "FED",
      law: "clearance",
      k_bile: 0.01,
      fed: 0,
      settings: { mode: "source", factor: 2, times: [0], duration: 60, ...spec.bile },
      drains: {
        Cbile_drug: {
          target: "GU__Clumen_du_drug",
          law: "Q_bile * Cbile_drug",
          reaction: "GU__J_bile_drug",
        },
      },
    },
  }));
  const view = mount(SystemView);
  await flushPromises();
  expect(view.get(".duodenum").text()).toContain("GU__Clumen_du_drug");
  await view.get("[name=vessel]").setValue("LI__BIL");
  expect(view.get(".tools").text()).toContain("flux_LI__BIL");
  expect(view.get(".tools").text()).toContain("GU__J_bile_drug = Q_bile * Cbile_drug");
  await view.get("[name=bile-mode]").setValue("meals");
  await view.get("[name=meal-times]").setValue("20, 2");
  await view.get("[name=meal-duration]").setValue("8");
  await view.get("[name=bile-factor]").setValue("3");
  await flushPromises();
  expect(editor.doc?.pbpk?.bile).toEqual({ mode: "meals", times: [2, 20], duration: 8, factor: 3 });
  await view.get("[name=meal-times]").setValue("-1, ");
  expect(view.get("[role=alert]").text()).toContain("start times");
  expect(editor.doc?.pbpk?.bile?.times).toEqual([2, 20]);
  editor.travel(0);
  await flushPromises();
  expect(editor.dirty).toBe(false);
  expect(view.find("[name=meal-times]").exists()).toBe(false);
});

it.each([
  ["lobulus", "lobulus"],
  ["channel", "sinusoid"],
] as const)("previews a %s grid using its PBPK abstraction", async (shape, liver) => {
  const editor = useEditor();
  editor.domainLibrary = [{ ...editor.domainLibrary[0]!, shape, id: "spatial-grid" }];
  editor.doc!.domain_library = "spatial-grid";
  const view = mount(SystemView);
  await flushPromises();
  expect(editor.pbpkBuild).toHaveBeenCalledWith({ model: "drug", liver, kidney: "lumped" });
  expect(view.get<HTMLSelectElement>('[name="liver-geometry"]').element.value).toBe(liver);
  expect(view.get('[name="kidney-geometry"]').text()).not.toContain("Liver 10");
});
