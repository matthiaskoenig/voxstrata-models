<script setup lang="ts">
import { PhMagnifyingGlass, PhPlus } from "@phosphor-icons/vue";
import { computed, ref } from "vue";

import type { Kind, LibraryModel } from "../api/types";
import { addInstance } from "../model/composition";
import { MODEL_MIME } from "../model/ui";
import { useEditor } from "../store/editor";

const editor = useEditor();
const query = ref("");
const kind = ref<Kind | "all">("all");
const kinds: (Kind | "all")[] = ["all", "cell", "tissue", "glue"];

const shown = computed(() => {
  const q = query.value.trim().toLowerCase();
  return editor.library.filter(
    (m) =>
      (kind.value === "all" || m.kind === kind.value) &&
      (!q || m.id.toLowerCase().includes(q) || m.description.toLowerCase().includes(q)),
  );
});

const used = computed(() => {
  const counts: Record<string, number> = {};
  for (const i of editor.doc?.instances ?? []) counts[i.model] = (counts[i.model] ?? 0) + 1;
  return counts;
});

function add(model: LibraryModel): void {
  let added = "";
  editor.apply((c) => {
    const result = addInstance(c, editor.inventories, model.id);
    added = result.id;
    return result.composition;
  }, `Add ${model.id}`);
  if (added) editor.select({ type: "instance", id: added });
}

function drag(event: DragEvent, model: LibraryModel): void {
  event.dataTransfer?.setData(MODEL_MIME, model.id);
  if (event.dataTransfer) event.dataTransfer.effectAllowed = "copy";
}
</script>

<template>
  <aside class="lib">
    <h5 class="section-title">Model library</h5>
    <label class="search">
      <PhMagnifyingGlass :size="13" class="muted" />
      <input v-model="query" placeholder="Search models" aria-label="Search models" />
    </label>
    <div class="kinds" role="radiogroup" aria-label="Kind">
      <button
        v-for="k in kinds"
        :key="k"
        role="radio"
        :aria-checked="kind === k"
        :class="{ on: kind === k }"
        @click="kind = k"
      >
        {{ k }}
      </button>
    </div>
    <ul class="items">
      <li
        v-for="model in shown"
        :key="model.id"
        class="item"
        draggable="true"
        :title="model.description"
        @dragstart="drag($event, model)"
        @dblclick="add(model)"
      >
        <span class="dot" :class="model.kind" />
        <span class="name">
          <span class="mono">{{ model.id }}</span>
          <span class="desc muted">{{ model.description }}</span>
        </span>
        <span v-if="used[model.id]" class="count mono muted">{{ used[model.id] }}</span>
        <button
          class="btn icon ghost add"
          :title="`Add ${model.id}`"
          :disabled="!editor.doc"
          @click="add(model)"
        >
          <PhPlus :size="12" />
        </button>
      </li>
      <li v-if="shown.length === 0" class="none muted">No model matches.</li>
    </ul>
    <p class="hint muted">
      Drag a model onto the canvas, or add it. Select a model there and press Delete to remove it.
    </p>
  </aside>
</template>

<style scoped>
.lib {
  display: flex;
  flex-direction: column;
  width: 240px;
  min-height: 0;
  padding: 0 8px 8px;
  background: var(--panel);
  border-right: 1px solid var(--line);
}

.search {
  display: flex;
  align-items: center;
  gap: 6px;
  height: 26px;
  padding: 0 8px;
  border: 1px solid var(--line);
  border-radius: var(--radius);
  background: var(--control);
}

.search:focus-within {
  border-color: var(--line-strong);
}

.search input {
  flex: 1;
  min-width: 0;
  border: 0;
  outline: none;
  background: transparent;
}

.kinds {
  display: flex;
  gap: 4px;
  margin: 8px 0 6px;
}

.kinds button {
  flex: 1;
  height: 20px;
  border: 1px solid var(--line);
  border-radius: 3px;
  background: transparent;
  color: var(--muted);
  font-size: 10px;
  font-weight: 600;
  letter-spacing: 0.04em;
  text-transform: uppercase;
  cursor: pointer;
}

.kinds button.on {
  background: var(--control);
  color: var(--text);
}

.items {
  flex: 1;
  margin: 0;
  padding: 0;
  overflow-y: auto;
  list-style: none;
}

.item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 5px 4px 5px 7px;
  border-radius: var(--radius);
  cursor: grab;
}

.item:hover {
  background: var(--raised);
}

.name {
  display: flex;
  flex-direction: column;
  flex: 1;
  min-width: 0;
}

.name > span {
  overflow: hidden;
  white-space: nowrap;
  text-overflow: ellipsis;
}

.desc {
  font-size: 11px;
}

.dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  flex: none;
}

.dot.cell {
  background: var(--kind-cell);
}

.dot.tissue {
  background: var(--kind-tissue);
}

.dot.glue {
  background: var(--kind-glue);
}

.add {
  visibility: hidden;
}

.item:hover .add {
  visibility: visible;
}

.none {
  padding: 8px;
}

.hint {
  margin: 8px 2px 0;
  font-size: 11px;
}
</style>
