<script setup lang="ts">
import {
  PhArrowClockwise,
  PhArrowCounterClockwise,
  PhCircleNotch,
  PhClockCounterClockwise,
  PhCube,
  PhDrop,
  PhFloppyDisk,
  PhFunction,
  PhWaveform,
} from "@phosphor-icons/vue";
import { type Component, computed, onBeforeUnmount, onMounted, ref } from "vue";

import type { View } from "../api/types";
import { useEditor } from "../store/editor";

const editor = useEditor();
const historyOpen = ref(false);
const menu = ref<HTMLElement | null>(null);

const views = computed<{ id: View; label: string; icon: Component; count: number }[]>(() => [
  { id: "wiring", label: "Models", icon: PhCube, count: editor.doc?.instances.length ?? 0 },
  { id: "containment", label: "Phases", icon: PhDrop, count: editor.phases.length },
  { id: "fields", label: "Fields", icon: PhWaveform, count: editor.doc?.fields?.length ?? 0 },
]);

const current = computed({
  get: () => editor.path ?? "",
  set: (path: string) => {
    if (path && path !== editor.path) void editor.open(path);
  },
});

/** the number of actions done */
const done = computed(() => editor.history.filter((h) => h.done).length);

function travel(count: number): void {
  editor.travel(count);
}

function onDocumentClick(event: MouseEvent): void {
  if (menu.value && !menu.value.contains(event.target as Node)) historyOpen.value = false;
}

onMounted(() => document.addEventListener("mousedown", onDocumentClick));
onBeforeUnmount(() => document.removeEventListener("mousedown", onDocumentClick));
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
    <div class="workspaces" role="tablist" aria-label="Workspace">
      <button
        v-for="v in views"
        :key="v.id"
        role="tab"
        :class="[v.id, { on: editor.view === v.id }]"
        :aria-selected="editor.view === v.id"
        :disabled="!editor.doc"
        @click="editor.setView(v.id)"
      >
        <component :is="v.icon" :size="14" :weight="editor.view === v.id ? 'fill' : 'regular'" />
        {{ v.label }}
        <span class="count mono">{{ v.count }}</span>
      </button>
    </div>
    <span class="spacer" />
    <PhCircleNotch v-if="editor.building" class="spin" :size="14" aria-label="Building" />
    <button
      class="btn ghost"
      title="The equations of the composed model and its pieces"
      :disabled="!editor.doc"
      @click="editor.inspect({ type: 'flat' })"
    >
      <PhFunction :size="14" weight="bold" /> Equations
    </button>
    <button
      class="btn icon ghost"
      :title="editor.undoLabel ? `Undo ${editor.undoLabel} (Ctrl+Z)` : 'Nothing to undo'"
      aria-label="Undo"
      :disabled="!editor.canUndo"
      @click="editor.undo()"
    >
      <PhArrowCounterClockwise :size="14" />
    </button>
    <button
      class="btn icon ghost"
      :title="editor.redoLabel ? `Redo ${editor.redoLabel} (Ctrl+Shift+Z)` : 'Nothing to redo'"
      aria-label="Redo"
      :disabled="!editor.canRedo"
      @click="editor.redo()"
    >
      <PhArrowClockwise :size="14" />
    </button>
    <div ref="menu" class="history">
      <button
        class="btn ghost"
        :class="{ on: historyOpen }"
        title="History of the actions"
        :disabled="!editor.doc"
        @click="historyOpen = !historyOpen"
      >
        <PhClockCounterClockwise :size="14" />
        <span class="mono">{{ done }}</span>
      </button>
      <div v-if="historyOpen" class="menu" role="menu">
        <h5 class="section-title">History</h5>
        <ol>
          <li role="menuitem" :class="{ current: done === 0 }" @click="travel(0)">
            <span class="step mono">0</span
            ><span class="label" :title="editor.path ?? ''"
              >Opened {{ editor.path?.split("/").pop() }}</span
            >
          </li>
          <li
            v-for="(entry, k) in editor.history"
            :key="k"
            role="menuitem"
            :class="{ undone: !entry.done, current: done === k + 1 }"
            @click="travel(k + 1)"
          >
            <span class="step mono">{{ k + 1 }}</span><span class="label" :title="entry.label">{{
              entry.label
            }}</span>
          </li>
        </ol>
        <p v-if="editor.history.length === 0" class="muted empty">No action yet.</p>
        <p class="muted foot">Click an action to go back or forward to it.</p>
      </div>
    </div>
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
  position: relative;
  z-index: 10;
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

.workspaces {
  display: inline-flex;
  gap: 2px;
  padding: 2px;
  border: 1px solid var(--line);
  border-radius: var(--radius);
  background: var(--bg);
}

.workspaces button {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  height: 24px;
  padding: 0 12px;
  border: 0;
  border-bottom: 2px solid transparent;
  border-radius: 3px;
  background: transparent;
  color: var(--muted);
  cursor: pointer;
}

.workspaces button:hover:not(:disabled) {
  color: var(--text);
}

.workspaces button.on {
  background: var(--control);
  color: var(--text);
}

.workspaces button.wiring.on {
  border-bottom-color: var(--kind-metabolism);
}

.workspaces button.containment.on {
  border-bottom-color: #e88375;
}

.workspaces button.fields.on {
  border-bottom-color: var(--field);
}

.count {
  min-width: 16px;
  padding: 0 4px;
  border-radius: 7px;
  background: rgb(255 255 255 / 6%);
  font-size: 10px;
  line-height: 14px;
  text-align: center;
}

.history {
  position: relative;
}

.history > .btn {
  gap: 5px;
}

.history > .btn.on {
  background: var(--control);
}

.menu {
  position: absolute;
  top: 30px;
  right: 0;
  width: 300px;
  max-height: 420px;
  padding: 0 6px 6px;
  overflow-y: auto;
  border: 1px solid var(--line-strong);
  border-radius: var(--radius);
  background: var(--panel);
  box-shadow: var(--shadow);
}

.menu ol {
  margin: 0;
  padding: 0;
  list-style: none;
}

.menu li {
  display: flex;
  gap: 8px;
  padding: 4px 6px;
  border-radius: 3px;
  cursor: pointer;
}

.menu li:hover {
  background: var(--raised);
}

.menu li.undone {
  color: var(--faint);
}

.menu li.current {
  background: var(--control);
  box-shadow: inset 2px 0 0 var(--accent);
}

.label {
  min-width: 0;
  overflow: hidden;
  white-space: nowrap;
  text-overflow: ellipsis;
}

.step {
  width: 22px;
  color: var(--faint);
  text-align: right;
  flex: none;
}

.empty,
.foot {
  margin: 6px 4px 0;
  font-size: 11px;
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
