<script setup lang="ts">
import CompositionFiles from "./CompositionFiles.vue";
import {
  PhArrowClockwise,
  PhArrowCounterClockwise,
  PhCircleNotch,
  PhClockCounterClockwise,
  PhCube,
  PhDrop,
  PhGraph,
  PhCornersOut,
  PhFloppyDisk,
  PhFunction,
  PhPlus,
  PhWaveform,
} from "@phosphor-icons/vue";
import { type Component, computed, onBeforeUnmount, onMounted, ref } from "vue";

import { useSpatialTools } from "../spatial";
import type { BoardFocus } from "../model/ui";
import { useEditor } from "../store/editor";

const spatial = useSpatialTools();
const emit = defineEmits<{ focusBoard: [target: BoardFocus] }>();
const editor = useEditor();
const historyOpen = ref(false);
const menu = ref<HTMLElement | null>(null);

// --- a new composition ---------------------------------------------------------
const SUFFIX = ".composition.json";
const newOpen = ref(false);
const newMenu = ref<HTMLElement | null>(null);
const newId = ref("");
const newFolder = ref("compositions");
/** the id of the template the composition starts with, empty for no phases */
const newTemplate = ref("liver");
const newPath = computed(() => {
  const folder = newFolder.value.trim().replace(/^\/+|\/+$/g, "");
  return `${folder ? `${folder}/` : ""}${newId.value.trim()}${SUFFIX}`;
});
const newProblem = computed(() => {
  const id = newId.value.trim();
  if (!id) return "Give the composition an id.";
  if (!/^[A-Za-z_][A-Za-z0-9_]*$/.test(id))
    return "The id starts with a letter or '_' and has letters, digits and '_' only.";
  if (newFolder.value.split("/").includes("..")) return "The folder stays under the root.";
  if (editor.files.some((f) => f.path === newPath.value))
    return "There is a composition at this path already.";
  return null;
});

function openNew(): void {
  newOpen.value = !newOpen.value;
  if (newOpen.value) newId.value = "";
}

function createNew(): void {
  if (newProblem.value) return;
  editor.create(
    newId.value.trim(),
    newPath.value,
    editor.templates.find((t) => t.id === newTemplate.value),
  );
  newOpen.value = false;
}

/** the files and the path of a new composition, which is no file yet */
const fileOptions = computed(() => {
  const paths = editor.files.map((f) => f.path);
  return editor.path && !paths.includes(editor.path) ? [editor.path, ...paths] : paths;
});

const destinations = computed<{ id: BoardFocus; label: string; icon: Component; count: number }[]>(
  () => [
    { id: "models", label: "Models", icon: PhCube, count: editor.doc?.instances.length ?? 0 },
    { id: "phases", label: "Phases", icon: PhDrop, count: editor.phases.length },
    ...(spatial
      ? [
          {
            id: "domains" as const,
            label: "Domains",
            icon: PhGraph,
            count: Object.keys(editor.domainMap).length,
          },
          {
            id: "fields" as const,
            label: "Fields",
            icon: PhWaveform,
            count: editor.doc?.fields?.length ?? 0,
          },
        ]
      : []),
  ],
);

const current = computed({
  get: () => editor.path ?? "",
  set: (path: string) => {
    if (!path || path === editor.path) return;
    if (editor.dirty && !window.confirm("Discard unsaved changes and open another composition?"))
      return;
    void editor.open(path);
  },
});

/** the number of actions done */
const done = computed(() => editor.history.filter((h) => h.done).length);

function travel(count: number): void {
  editor.travel(count);
}

function onDocumentClick(event: MouseEvent): void {
  if (menu.value && !menu.value.contains(event.target as Node)) historyOpen.value = false;
  if (newMenu.value && !newMenu.value.contains(event.target as Node)) newOpen.value = false;
}

onMounted(() => document.addEventListener("mousedown", onDocumentClick));
onBeforeUnmount(() => document.removeEventListener("mousedown", onDocumentClick));
</script>

<template>
  <header class="top">
    <select
      name="composition-file"
      v-model="current"
      class="field file mono"
      aria-label="Composition file"
      :title="editor.path ?? undefined"
    >
      <option v-for="file in fileOptions" :key="file" :value="file">
        {{ file }}
      </option>
    </select>
    <CompositionFiles />
    <div ref="newMenu" class="history">
      <button
        class="btn ghost"
        :class="{ on: newOpen }"
        title="Start a new composition"
        @click="openNew"
      >
        <PhPlus :size="13" weight="bold" /> New
      </button>
      <form v-if="newOpen" class="menu new" @submit.prevent="createNew">
        <h5 class="section-title">New composition</h5>
        <label class="row">
          <span>Id</span>
          <input
            v-model="newId"
            class="field mono"
            placeholder="my_liver"
            aria-label="Id of the composition"
            autofocus
          />
        </label>
        <label class="row">
          <span>Folder</span>
          <input v-model="newFolder" class="field mono" aria-label="Folder of the file" />
        </label>
        <label class="row">
          <span>Phases</span>
          <select v-model="newTemplate" class="field" aria-label="Phases to start with">
            <option v-for="t in editor.templates" :key="t.id" :value="t.id">
              {{ t.name }}: {{ t.phases.map((p) => p.id).join(", ") }}
            </option>
            <option value="">none</option>
          </select>
        </label>
        <p class="path mono muted">{{ newPath }}</p>
        <p v-if="newId && newProblem" class="warn">{{ newProblem }}</p>
        <p class="muted hint">
          The composition starts empty: add models from the library, then map their compartments to
          phases. The first save writes the file.
        </p>
        <p v-if="editor.dirty" class="warn">
          The open composition has unsaved changes, which a new one discards.
        </p>
        <button class="btn primary" type="submit" :disabled="newProblem !== null">
          {{ editor.dirty ? "Discard the changes and create" : "Create" }}
        </button>
      </form>
    </div>
    <span v-if="editor.doc" class="title">
      <b class="mono">{{ editor.doc.id }}</b>
      <span v-if="editor.dirty" class="dirty" title="Unsaved changes">edited</span>
    </span>
    <span class="spacer" />
    <div class="board-nav" role="group" aria-label="Focus board">
      <button
        :disabled="!editor.doc"
        title="Fit entire board"
        aria-label="Fit entire board"
        @click="emit('focusBoard', 'all')"
      >
        <PhCornersOut :size="15" />
      </button>
      <button
        v-for="v in destinations"
        :key="v.id"
        :title="'Focus ' + v.label.toLowerCase()"
        :disabled="!editor.doc"
        @click="emit('focusBoard', v.id)"
      >
        <component :is="v.icon" :size="14" />
        {{ v.label }}
        <span class="count mono">{{ v.count }}</span>
      </button>
    </div>
    <span class="spacer" />
    <button v-if="editor.scale === 'tissue'" class="btn ghost" @click="editor.scale = 'body'">
      Whole body
    </button>
    <component v-if="spatial && editor.scale === 'tissue'" :is="spatial.RunDialog" />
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
  flex-wrap: wrap;
  min-height: var(--bar);
  position: relative;
  z-index: 10;
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 4px 10px;
  background: var(--panel);
  border-bottom: 1px solid var(--line);
}

.file {
  width: clamp(150px, 16vw, 320px);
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

.board-nav {
  display: inline-flex;
  gap: 2px;
  padding: 2px;
  border: 1px solid var(--line);
  border-radius: var(--radius);
  background: var(--bg);
}

.board-nav button {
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

.board-nav button:hover:not(:disabled) {
  color: var(--text);
}

@media (max-width: 1440px) {
  .file {
    width: 200px;
  }
  .board-nav button {
    padding: 0 6px;
  }
  .title b {
    display: none;
  }
}
@media (max-width: 1150px) {
  .board-nav .count {
    display: none;
  }
  .file {
    width: 150px;
  }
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

.menu.new {
  right: auto;
  left: 0;
  display: flex;
  flex-direction: column;
  gap: 6px;
  width: clamp(150px, 16vw, 320px);
  padding: 0 10px 10px;
}

.menu.new .row {
  display: grid;
  grid-template-columns: 52px 1fr;
  align-items: center;
  gap: 8px;
  color: var(--muted);
}

.menu.new .path {
  margin: 0;
  font-size: 11px;
  overflow-wrap: anywhere;
}

.menu.new .warn {
  margin: 0;
  color: var(--warn);
  font-size: 11px;
}

.menu.new .hint {
  margin: 0;
  font-size: 11px;
}

.menu.new .btn {
  justify-content: center;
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
