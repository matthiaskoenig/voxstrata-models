<script setup lang="ts">
import {
  PhArrowClockwise,
  PhArrowCounterClockwise,
  PhCircleNotch,
  PhFloppyDisk,
} from "@phosphor-icons/vue";
import { computed } from "vue";

import type { View } from "../api/types";
import { useEditor } from "../store/editor";

const editor = useEditor();

const views: { id: View; label: string }[] = [
  { id: "containment", label: "Containment" },
  { id: "wiring", label: "Wiring" },
];

const current = computed({
  get: () => editor.path ?? "",
  set: (path: string) => {
    if (path && path !== editor.path) void editor.open(path);
  },
});
</script>

<template>
  <header class="top">
    <span class="brand">Model composition</span>
    <select v-model="current" class="field file mono" aria-label="Composition file">
      <option v-for="file in editor.files" :key="file.path" :value="file.path">
        {{ file.path }}
      </option>
    </select>
    <span v-if="editor.doc" class="title">
      <b class="mono">{{ editor.doc.id }}</b>
      <span v-if="editor.dirty" class="dirty" title="Unsaved changes">edited</span>
    </span>
    <span class="spacer" />
    <div class="segmented" role="tablist" aria-label="View">
      <button
        v-for="v in views"
        :key="v.id"
        role="tab"
        :aria-selected="editor.view === v.id"
        :class="{ on: editor.view === v.id }"
        :disabled="!editor.doc"
        @click="editor.setView(v.id)"
      >
        {{ v.label }}
      </button>
    </div>
    <span class="spacer" />
    <PhCircleNotch v-if="editor.building" class="spin" :size="14" aria-label="Building" />
    <button
      class="btn icon ghost"
      title="Undo (Ctrl+Z)"
      :disabled="!editor.canUndo"
      @click="editor.undo()"
    >
      <PhArrowCounterClockwise :size="14" />
    </button>
    <button
      class="btn icon ghost"
      title="Redo (Ctrl+Shift+Z)"
      :disabled="!editor.canRedo"
      @click="editor.redo()"
    >
      <PhArrowClockwise :size="14" />
    </button>
    <button
      class="btn primary"
      title="Save (Ctrl+S)"
      :disabled="!editor.dirty"
      @click="editor.save()"
    >
      <PhFloppyDisk :size="14" /> Save
    </button>
  </header>
</template>

<style scoped>
.top {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 0 10px;
  background: var(--panel);
  border-bottom: 1px solid var(--line);
}

.brand {
  font-weight: 600;
  padding-right: 4px;
}

.file {
  width: 320px;
}

.title {
  display: inline-flex;
  align-items: center;
  gap: 8px;
}

.dirty {
  color: var(--warn);
  font-size: 11px;
}

.spacer {
  flex: 1;
}

.segmented {
  display: inline-flex;
  padding: 2px;
  border: 1px solid var(--line);
  border-radius: var(--radius);
  background: var(--bg);
}

.segmented button {
  height: 22px;
  padding: 0 12px;
  border: 0;
  border-radius: 3px;
  background: transparent;
  color: var(--muted);
  cursor: pointer;
}

.segmented button.on {
  background: var(--control);
  color: var(--text);
}

.spin {
  color: var(--muted);
  animation: spin 0.9s linear infinite;
}

@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}
</style>
