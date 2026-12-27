<script setup lang="ts">
import { nextTick, onBeforeUnmount, onMounted, ref, watch } from "vue";

import SystemView from "./views/SystemView.vue";
import { useSpatialTools } from "./spatial";
import { defaultTransport, type Transport } from "./api/transport";
import ReplacementPreview from "./components/ReplacementPreview.vue";
import CompDialog from "./components/CompDialog.vue";
import ToolDock from "./components/ToolDock.vue";
import SbmlTooltip from "./components/SbmlTooltip.vue";
import type { BoardFocus } from "./model/ui";
import TopBar from "./components/TopBar.vue";
import EquationsOverlay from "./components/EquationsOverlay.vue";
import ValidationBar from "./components/ValidationBar.vue";
import { useEditor } from "./store/editor";
import WiringView from "./views/WiringView.vue";

const props = defineProps<{ transport?: Transport }>();
const spatial = useSpatialTools();
const fields = ref(false);
const board = ref<InstanceType<typeof WiringView>>();
const editor = useEditor();
const dock = ref<InstanceType<typeof ToolDock>>();

watch(
  () => editor.path,
  () => {
    fields.value = false;
  },
);
watch(
  () => editor.scale,
  (scale) => {
    if (scale !== "tissue") fields.value = false;
  },
);
async function focus(target: BoardFocus) {
  editor.scale = "tissue";
  fields.value = target === "fields";
  await nextTick();
  if (target === "fields") {
    void dock.value?.reveal("fields", true);
    return;
  }
  if (target === "models" || target === "domains") void dock.value?.reveal(target);
  else dock.value?.fitBoard();
  board.value?.focus(target);
}

function onKey(event: KeyboardEvent): void {
  const target = event.target as HTMLElement | null;
  if (target && ["INPUT", "TEXTAREA", "SELECT"].includes(target.tagName)) return;
  const mod = event.ctrlKey || event.metaKey;
  // the equation overview handles its own keys
  if (editor.inspected || target?.closest("dialog")) return;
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
    editor.scale === "tissue" &&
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
  await editor.connect(props.transport ?? defaultTransport(), spatial?.catalog);
  const wanted = new URLSearchParams(window.location.search).get("path");
  const first =
    editor.files.find((f) => f.path === wanted)?.path ??
    editor.tissueFiles[0]?.path ??
    editor.files[0]?.path;
  if (first) await editor.open(first);
});

onBeforeUnmount(() => {
  window.removeEventListener("keydown", onKey);
  window.removeEventListener("beforeunload", onLeave);
});
</script>

<template>
  <div class="shell">
    <TopBar @focus-board="focus" />
    <div class="body">
      <SystemView v-if="editor.scale !== 'tissue'" />
      <template v-else>
        <ToolDock ref="dock" />
        <main class="canvas">
          <component :is="spatial.FieldsView" v-if="fields && spatial && editor.doc" />
          <WiringView v-else-if="editor.doc" ref="board" :key="editor.path ?? editor.doc.id" />
          <div v-else class="empty">
            <p v-if="editor.problem" class="problem">{{ editor.problem.message }}</p>
            <p v-else class="muted">Open a composition, or start a new one in the top bar.</p>
          </div>
        </main>
      </template>

      <EquationsOverlay v-if="editor.inspected" />
    </div>
    <ValidationBar />
    <CompDialog v-if="editor.compScope !== null && editor.doc" />
    <ReplacementPreview v-if="editor.review && editor.doc" />
    <SbmlTooltip />
  </div>
</template>

<style scoped>
.shell {
  display: grid;
  grid-template-rows: auto minmax(0, 1fr) auto;
  height: 100%;
}

.body {
  position: relative;
  display: flex;
  min-height: 0;
}

.canvas {
  position: relative;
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
