<script setup lang="ts">
import { PhDownloadSimple, PhUploadSimple, PhCaretDown } from "@phosphor-icons/vue";
import { ref } from "vue";
import type { Composition } from "../api/types";
import { useSpatialTools } from "../spatial";
import { useEditor } from "../store/editor";

const editor = useEditor();
const spatial = useSpatialTools();
const panel = ref<HTMLElement>();
const input = ref<HTMLInputElement>();
const busy = ref(false);
const error = ref("");
type Part = "composition" | "bindings";
let importing: Part = "composition";

async function perform(action: () => Promise<void>) {
  error.value = "";
  busy.value = true;
  try {
    await action();
    panel.value?.hidePopover?.();
  } catch (e) {
    error.value = e instanceof Error ? e.message : String(e);
  } finally {
    busy.value = false;
  }
}

function download(part: Part) {
  const composition = editor.doc;
  if (!composition) return;
  void perform(async () => {
    const parts = await editor
      .rpc()
      .call<Record<Part, unknown>>("composition.split", { composition });
    const json = JSON.stringify(parts[part], null, 2) + "\n";
    const link = document.createElement("a");
    link.download = composition.id + "." + part + ".json";
    link.href = URL.createObjectURL(new Blob([json], { type: "application/json" }));
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 1000);
  });
}

function choose(part: Part) {
  importing = part;
  input.value?.click();
}

function read() {
  const file = input.value?.files?.[0];
  if (!file || !input.value) return;
  input.value.value = "";
  const current = editor.doc;
  void perform(async () => {
    const data: unknown = JSON.parse(await file.text());
    if (importing === "composition") {
      const result = await editor
        .rpc()
        .call<{ composition: Composition }>("composition.split", { composition: data });
      if (current !== editor.doc || editor.dirty) throw new Error("Save the current board first.");
      await editor.editExample(result.composition);
    } else {
      const result = await editor.rpc().call<{ composition: Composition }>("composition.bind", {
        composition: current,
        bindings: data,
      });
      if (current !== editor.doc) throw new Error("The board changed. Apply the bindings again.");
      editor.apply(() => result.composition, "Apply spatial bindings");
      editor.select(null);
    }
  });
}
</script>

<template>
  <button class="btn ghost" popovertarget="parts" aria-label="Reuse model">
    Reuse <PhCaretDown />
  </button>
  <div id="parts" ref="panel" popover>
    <h5 class="section-title">Tissue model</h5>
    <p>Includes the model graph, voxel phases and whole-body settings.</p>
    <button
      class="btn"
      :disabled="busy || !editor.doc || editor.building"
      @click="download('composition')"
    >
      <PhDownloadSimple /> Download model
    </button>
    <button class="btn" :disabled="busy || editor.dirty" @click="choose('composition')">
      <PhUploadSimple /> Open model as a copy
    </button>
    <p v-if="editor.dirty">Save first to open a different model.</p>
    <template v-if="spatial">
      <h5 class="section-title">Spatial bindings</h5>
      <p>
        Replace geometry, voxel size, domains and field inputs together. Undo restores the previous
        bindings.
      </p>
      <button
        class="btn"
        :disabled="busy || !editor.doc || editor.building"
        @click="download('bindings')"
      >
        <PhDownloadSimple /> Download bindings
      </button>
      <button
        class="btn"
        :disabled="busy || !editor.doc || editor.building"
        @click="choose('bindings')"
      >
        <PhUploadSimple /> Apply bindings
      </button>
    </template>
    <input ref="input" type="file" accept=".json" hidden @change="read" />
    <p v-if="error" role="alert">{{ error }}</p>
  </div>
</template>

<style scoped>
#parts {
  position: fixed;
  inset: calc(var(--bar) + 2px) auto auto min(19vw, 320px);
  margin: 0;
  width: 276px;
  padding: 12px;
  border: 1px solid var(--line-strong);
  border-radius: var(--radius);
  background: var(--panel);
  color: var(--text);
  box-shadow: var(--shadow);
}
#parts:popover-open {
  display: grid;
  gap: 6px;
}
p {
  margin: 0 0 4px;
  color: var(--muted);
}
p[role="alert"] {
  color: var(--error);
  overflow-wrap: anywhere;
}
</style>
