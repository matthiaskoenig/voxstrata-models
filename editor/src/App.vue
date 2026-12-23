<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref } from "vue";

import { defaultTransport } from "./api/transport";
import CompDialog from "./components/CompDialog.vue";
import ToolDock from "./components/ToolDock.vue";
import SbmlTooltip from "./components/SbmlTooltip.vue";
import type { BoardFocus } from "./model/ui";
import TopBar from "./components/TopBar.vue";
import EquationsOverlay from "./components/EquationsOverlay.vue";
import ValidationBar from "./components/ValidationBar.vue";
import { useEditor } from "./store/editor";
import WiringView from "./views/WiringView.vue";

const board = ref<InstanceType<typeof WiringView>>();
const editor = useEditor();
const dock = ref<InstanceType<typeof ToolDock>>();

function focus(target: BoardFocus) {
  if (target === "fields") {
    void dock.value?.reveal("fields", true);
    return;
  }
  if (target === "models" || target === "domains") void dock.value?.reveal(target);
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
  const first =
    editor.tissueFiles.find((f) => f.path === wanted)?.path ?? editor.tissueFiles[0]?.path;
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
      <ToolDock ref="dock" />
      <main class="canvas">
        <WiringView v-if="editor.doc" ref="board" :key="editor.path ?? editor.doc.id" />
        <div v-else class="empty">
          <p v-if="editor.problem" class="problem">{{ editor.problem.message }}</p>
          <p v-else class="muted">Open a composition, or start a new one in the top bar.</p>
        </div>
      </main>

      <EquationsOverlay v-if="editor.inspected" />
    </div>
    <ValidationBar />
    <CompDialog v-if="editor.compScope !== null && editor.doc" />
    <SbmlTooltip />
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
