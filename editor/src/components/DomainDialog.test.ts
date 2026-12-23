import { mount, flushPromises, enableAutoUnmount } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { SCHEMA, type VoxelRun } from "../api/types";
import { useEditor } from "../store/editor";
import DomainDialog from "./DomainDialog.vue";
import VoxelResults from "./VoxelResults.vue";

enableAutoUnmount(afterEach);
beforeEach(() => {
  setActivePinia(createPinia());
});

function field(values: number[]) {
  return btoa(String.fromCharCode(...new Uint8Array(new Float32Array(values).buffer)));
}

const data: VoxelRun = {
  dims: [2, 1, 2],
  times: [0, 20],
  residual: 3e-16,
  steps: 20,
  fields: { S: field([0, 0, 0, 0, 1, 0.5, 0.75, 0.25]), P: field([0, 0, 0, 0, 0, 0, 0, 0.125]) },
};

it("probes a voxel across field, time and slice changes", async () => {
  const panel = mount(VoxelResults, { props: { run: data } });
  const [solute, time, slice] = panel.findAll("select");
  expect(panel.get("output").text()).toBe("0.75 mM");
  await panel.findAll("rect")[1]!.trigger("pointerenter");
  expect(panel.get("output").text()).toBe("0.25 mM");
  await solute!.setValue("P");
  expect(panel.get("output").text()).toBe("0.125 mM");
  await slice!.setValue("0");
  expect(panel.get("output").text()).toBe("0 mM");
  await time!.setValue("0");
  expect(panel.get("svg").attributes("aria-label")).toContain("after 0 seconds");
});

it("runs the selected test and clears results for custom assignments", async () => {
  const editor = useEditor();
  editor.load({ schema: SCHEMA, id: "trial", instances: [], Vvoxel: 1e-9 }, null);
  const domains = vi.spyOn(editor, "domains").mockResolvedValue({
    domains: {
      schema: "voxstrata.domains/1",
      assignments: { tissue: "tissue" },
      voxel_types: { tissue: { phases: { space: "plasma" } } },
    },
    runnable: true,
    archive: "archive",
  });
  const simulate = vi.spyOn(editor, "simulate").mockResolvedValue(data);
  const panel = mount(DomainDialog);
  panel.get("dialog").element.showModal = vi.fn();
  await panel.get(".domains").trigger("click");
  await flushPromises();
  expect(domains).toHaveBeenCalledWith("custom", undefined);
  await panel.get(".picker select").setValue("channel");
  await flushPromises();
  expect(domains).toHaveBeenCalledWith("channel", undefined);
  await panel.get("footer button.primary").trigger("click");
  await flushPromises();
  expect(simulate).toHaveBeenCalledWith("channel");
  expect(panel.text()).toContain("Max balance residual");
  await panel.get(".picker select").setValue("custom");
  await flushPromises();
  expect(panel.find(".results").exists()).toBe(false);
  await panel.get('[aria-label="Domain label 1"]').setValue("region");
  expect(domains).toHaveBeenLastCalledWith("custom", {
    region: "tissue",
    vessel: "vascular",
    duct: "biliary",
  });
  await panel.get('[aria-label="Domain label 2"]').setValue("region");
  expect(panel.get('[role="alert"]').text()).toContain("unique");
  expect(panel.find("footer").exists()).toBe(false);
});

it("previews distinct local bindings in domains sharing a vascular voxel type", async () => {
  const editor = useEditor();
  editor.load({ schema: SCHEMA, id: "trial", instances: [] }, null);
  vi.spyOn(editor, "domains").mockResolvedValue({
    domains: {
      schema: "voxstrata.domains/2",
      assignments: { A: "vascular", P: "vascular" },
      voxel_types: { vascular: { phases: { plasma: "plasma", erythrocyte: "erythrocyte" } } },
      phase_mapping: { A: { fluid: "plasma" }, P: {} },
    },
  });
  const panel = mount(DomainDialog);
  panel.get("dialog").element.showModal = vi.fn();
  await panel.get(".domains").trigger("click");
  await flushPromises();
  const [a, p] = panel.findAll("tbody tr");
  expect(a!.text()).toContain("fluid");
  expect(a!.text()).not.toContain("erythrocyte");
  expect(p!.text()).toContain("No phases assigned");
});
