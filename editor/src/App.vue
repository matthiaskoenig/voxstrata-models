<script setup lang="ts">
import { onBeforeUnmount, onMounted } from "vue";

import { defaultTransport } from "./api/transport";
import InspectorPanel from "./components/InspectorPanel.vue";
import LibraryPanel from "./components/LibraryPanel.vue";
import TopBar from "./components/TopBar.vue";
import ValidationBar from "./components/ValidationBar.vue";
import { useEditor } from "./store/editor";
import ContainmentView from "./views/ContainmentView.vue";
import WiringView from "./views/WiringView.vue";

const editor = useEditor();

function onKey(event: KeyboardEvent): void {
  const target = event.target as HTMLElement | null;
  if (target && ["INPUT", "TEXTAREA", "SELECT"].includes(target.tagName)) return;
  const mod = event.ctrlKey || event.metaKey;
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
      <LibraryPanel />
      <main class="canvas">
        <template v-if="editor.doc">
          <ContainmentView v-if="editor.view === 'containment'" :key="`c-${editor.path}`" />
          <WiringView v-else :key="`w-${editor.path}`" />
        </template>
        <div v-else class="empty">
          <p v-if="editor.problem" class="problem">{{ editor.problem.message }}</p>
          <p v-else class="muted">Open a composition.</p>
        </div>
      </main>
      <InspectorPanel />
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
