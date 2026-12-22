<script setup lang="ts">
import { onBeforeUnmount, onMounted, reactive, watch } from "vue";

import { defaultTransport } from "./api/transport";
import InspectorPanel from "./components/InspectorPanel.vue";
import LibraryPanel from "./components/LibraryPanel.vue";
import SidePanel from "./components/SidePanel.vue";
import { loadPanels, savePanels } from "./model/panels";
import TopBar from "./components/TopBar.vue";
import EquationsOverlay from "./components/EquationsOverlay.vue";
import ValidationBar from "./components/ValidationBar.vue";
import { useEditor } from "./store/editor";
import FieldsPanel from "./components/FieldsPanel.vue";
import PhasesPanel from "./components/PhasesPanel.vue";
import ContainmentView from "./views/ContainmentView.vue";
import FieldsView from "./views/FieldsView.vue";
import WiringView from "./views/WiringView.vue";

const editor = useEditor();
const panels = reactive(loadPanels());
watch(panels, (value) => savePanels({ ...value }));

function onKey(event: KeyboardEvent): void {
  const target = event.target as HTMLElement | null;
  if (target && ["INPUT", "TEXTAREA", "SELECT"].includes(target.tagName)) return;
  const mod = event.ctrlKey || event.metaKey;
  // the equation overview handles its own keys
  if (editor.inspected) return;
  if (mod && event.key.toLowerCase() === "z") {
    event.preventDefault();
    if (event.shiftKey) editor.redo();
    else editor.undo();
  } else if (mod && event.key.toLowerCase() === "y") {
    event.preventDefault();
    editor.redo();
  } else if (mod && event.key.toLowerCase() === "s") {
    event.preventDefault();
    void editor.save();
  } else if (
    (event.key === "Delete" || event.key === "Backspace") &&
    !mod &&
    !event.defaultPrevented &&
    editor.removeSelection()
  ) {
    // a view removes a selected edge first and prevents the default
    event.preventDefault();
  }
}

function onLeave(event: BeforeUnloadEvent): void {
  if (editor.dirty) event.preventDefault();
}

onMounted(async () => {
  window.addEventListener("keydown", onKey);
  window.addEventListener("beforeunload", onLeave);
  await editor.connect(defaultTransport());
  const wanted = new URLSearchParams(window.location.search).get("path");
  const first = wanted ?? editor.files[0]?.path;
  if (first) await editor.open(first);
});

onBeforeUnmount(() => {
  window.removeEventListener("keydown", onKey);
  window.removeEventListener("beforeunload", onLeave);
});
</script>

<template>
  <div class="shell">
    <TopBar />
    <div class="body">
      <SidePanel
        v-model:width="panels.tools"
        v-model:folded="panels.toolsFolded"
        :side="panels.swapped ? 'right' : 'left'"
        :style="{ order: panels.swapped ? 3 : 1 }"
        :label="
          editor.view === 'containment'
            ? 'phases'
            : editor.view === 'fields'
              ? 'fields'
              : 'model library'
        "
        @swap="panels.swapped = !panels.swapped"
      >
        <PhasesPanel v-if="editor.view === 'containment'" />
        <FieldsPanel v-else-if="editor.view === 'fields'" />
        <LibraryPanel v-else />
      </SidePanel>
      <main class="canvas">
        <template v-if="editor.doc">
          <ContainmentView v-if="editor.view === 'containment'" :key="`c-${editor.path}`" />
          <FieldsView v-else-if="editor.view === 'fields'" :key="`f-${editor.path}`" />
          <WiringView v-else :key="`w-${editor.path}`" />
        </template>
        <div v-else class="empty">
          <p v-if="editor.problem" class="problem">{{ editor.problem.message }}</p>
          <p v-else class="muted">Open a composition, or start a new one in the top bar.</p>
        </div>
      </main>
      <SidePanel
        v-model:width="panels.inspector"
        v-model:folded="panels.inspectorFolded"
        :side="panels.swapped ? 'left' : 'right'"
        :style="{ order: panels.swapped ? 1 : 3 }"
        label="inspector"
        @swap="panels.swapped = !panels.swapped"
      >
        <InspectorPanel />
      </SidePanel>
      <EquationsOverlay v-if="editor.inspected" />
    </div>
    <ValidationBar />
  </div>
</template>

<style scoped>
.shell {
  display: grid;
  grid-template-rows: var(--bar) 1fr auto;
  height: 100%;
}

.body {
  position: relative;
  display: flex;
  min-height: 0;
}

.canvas {
  position: relative;
  order: 2;
  flex: 1;
  min-width: 0;
  background: var(--view);
}

.empty {
  display: grid;
  place-items: center;
  height: 100%;
}

.problem {
  max-width: 480px;
  color: var(--error);
  text-align: center;
}
</style>
