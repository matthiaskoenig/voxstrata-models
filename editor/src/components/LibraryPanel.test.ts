import { enableAutoUnmount, mount } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { afterEach, expect, it } from "vitest";
import { useEditor } from "../store/editor";
import LibraryPanel from "./LibraryPanel.vue";

enableAutoUnmount(afterEach);

it("labels imported models and filters by origin or known phase", async () => {
  setActivePinia(createPinia());
  const editor = useEditor();
  editor.library = [
    {
      id: "fat.droplets_liver",
      name: "droplets",
      package: "fat",
      kind: "metabolism",
      description: "",
      parameters: {},
      phase_keys: ["lipid", "hepatocyte"],
    },
    {
      id: "pkdb.icg_liver",
      name: "Icg liver",
      package: "pkdb",
      kind: "metabolism",
      description: "",
      parameters: {},
      phase_keys: ["interstitial_fluid", "plasma"],
    },
  ];
  const panel = mount(LibraryPanel);
  expect(panel.findAll(".pbpk")).toHaveLength(1);
  expect(panel.get('[aria-label="Inspect fat.droplets_liver"]').find(".pbpk").exists()).toBe(false);
  await panel.get("input").setValue("PBPK");
  expect(panel.get(".title").text()).toBe("Icg liver");
  expect(panel.findAll('[role="img"]').map((icon) => icon.attributes("aria-label"))).toEqual([
    "interstitial fluid",
    "plasma",
  ]);
  await panel.get("input").setValue("lipid");
  expect(panel.get(".title").text()).toBe("droplets");
  expect(panel.find(".pbpk").exists()).toBe(false);
});
