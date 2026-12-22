<script setup lang="ts">
import { PhCaretDown, PhCaretRight, PhMagnifyingGlass, PhPlus } from "@phosphor-icons/vue";
import { computed, ref } from "vue";

import type { Kind, LibraryModel } from "../api/types";
import { addInstance } from "../model/composition";
import { KINDS, KIND_COLOR, MODEL_MIME, SOURCES, sourceOf } from "../model/ui";
import { useEditor } from "../store/editor";

const editor = useEditor();
const query = ref("");
const kind = ref<Kind | "all">("all");

const groups = computed(() => {
  const q = query.value.trim().toLowerCase();
  const matches = (m: LibraryModel) =>
    !q ||
    m.id.toLowerCase().includes(q) ||
    m.name.toLowerCase().includes(q) ||
    m.description.toLowerCase().includes(q);
  return KINDS.filter((k) => kind.value === "all" || kind.value === k.id)
    .map((k) => {
      const models = editor.library.filter((m) => m.kind === k.id && matches(m));
      // the models of a class by where they come from, the package models first
      const sources = SOURCES.map((s) => ({
        ...s,
        models: models.filter((m) => sourceOf(m) === s.id),
      })).filter((s) => s.models.length > 0);
      return { ...k, count: models.length, sources };
    })
    .filter((g) => g.count > 0);
});

const folded = ref<Set<string>>(new Set());
function fold(key: string): void {
  const next = new Set(folded.value);
  if (next.has(key)) next.delete(key);
  else next.add(key);
  folded.value = next;
}
/** a search opens every folder, so that no match is hidden */
function isFolded(key: string): boolean {
  return query.value.trim() === "" && folded.value.has(key);
}

const used = computed(() => {
  const counts: Record<string, number> = {};
  for (const i of editor.doc?.instances ?? []) counts[i.model] = (counts[i.model] ?? 0) + 1;
  return counts;
});

function select(model: LibraryModel): void {
  editor.select({ type: "library", id: model.id });
  void editor.loadInfo(model.id);
}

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
    <div class="kinds" role="radiogroup" aria-label="Class">
      <button
        role="radio"
        :aria-checked="kind === 'all'"
        :class="{ on: kind === 'all' }"
        @click="kind = 'all'"
      >
        all
      </button>
      <button
        v-for="k in KINDS"
        :key="k.id"
        role="radio"
        :aria-checked="kind === k.id"
        :class="{ on: kind === k.id }"
        :style="{ '--kind': KIND_COLOR[k.id] }"
        :title="k.description"
        @click="kind = k.id"
      >
        {{ k.id }}
      </button>
    </div>
    <div class="items">
      <section
        v-for="g in groups"
        :key="g.id"
        class="group"
        :style="{ '--kind': KIND_COLOR[g.id] }"
      >
        <h6 class="group-title" :title="g.description">
          <i class="bar" />{{ g.label }}
          <span class="muted mono">{{ g.count }}</span>
        </h6>
        <p class="group-desc muted">{{ g.description }}</p>
        <div v-for="s in g.sources" :key="s.id" class="source">
          <button
            v-if="g.sources.length > 1 || s.id !== 'package'"
            class="folder"
            :title="s.description"
            :aria-expanded="!isFolded(`${g.id}:${s.id}`)"
            @click="fold(`${g.id}:${s.id}`)"
          >
            <component :is="isFolded(`${g.id}:${s.id}`) ? PhCaretRight : PhCaretDown" :size="10" />
            <span class="src" :class="s.id">{{ s.badge }}</span>
            {{ s.label }}
            <span class="muted mono n">{{ s.models.length }}</span>
          </button>
          <ul v-show="!isFolded(`${g.id}:${s.id}`)">
            <li
              v-for="model in s.models"
              :key="model.id"
              class="item"
              :class="{
                on: editor.selection?.type === 'library' && editor.selection.id === model.id,
              }"
              draggable="true"
              :title="model.description"
              @click="select(model)"
              @dragstart="drag($event, model)"
              @dblclick="add(model)"
            >
              <span class="name">
                <span class="title"
                  ><span v-if="s.id !== 'package'" class="src" :class="s.id">{{ s.badge }}</span
                  >{{ model.name }}</span
                >
                <span class="mono muted sub">{{ model.id }}</span>
              </span>
              <span v-if="used[model.id]" class="count mono" title="Instances in the composition">{{
                used[model.id]
              }}</span>
              <button
                class="btn icon ghost add"
                :title="`Add ${model.id}`"
                :disabled="!editor.doc"
                @click.stop="add(model)"
              >
                <PhPlus :size="12" />
              </button>
            </li>
          </ul>
        </div>
      </section>
      <p v-if="groups.length === 0" class="none muted">No model matches.</p>
    </div>
    <p class="hint muted">
      Click a model for its information and equations. Drag it onto the canvas, or add it.
    </p>
  </aside>
</template>

<style scoped>
.lib {
  display: flex;
  flex-direction: column;
  width: 260px;
  min-height: 0;
  padding: 0 8px 8px;
  background: var(--panel);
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
  flex-wrap: wrap;
  gap: 4px;
  margin: 8px 0 4px;
}

.kinds button {
  height: 20px;
  padding: 0 7px;
  border: 1px solid var(--line);
  border-bottom: 2px solid var(--kind, var(--line));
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
  min-height: 0;
  overflow-y: auto;
}

.group {
  margin-top: 8px;
}

.group-title {
  display: flex;
  align-items: center;
  gap: 7px;
  margin: 4px 2px 0;
  color: var(--text);
  font-size: 11px;
  font-weight: 600;
  letter-spacing: 0.05em;
  text-transform: uppercase;
}

.group-title .mono {
  margin-left: auto;
  font-weight: 400;
}

.bar {
  width: 3px;
  height: 12px;
  border-radius: 2px;
  background: var(--kind);
}

.group-desc {
  margin: 1px 2px 4px 12px;
  font-size: 10px;
}

.folder {
  display: flex;
  align-items: center;
  gap: 6px;
  width: 100%;
  margin-top: 4px;
  padding: 4px 4px 4px 6px;
  border: 0;
  border-radius: var(--radius);
  background: transparent;
  color: var(--muted);
  font-size: 11px;
  font-weight: 600;
  text-align: left;
  cursor: pointer;
}

.folder:hover {
  background: var(--raised);
  color: var(--text);
}

.folder .n {
  margin-left: auto;
  font-weight: 400;
}

.src {
  display: inline-block;
  margin-right: 5px;
  padding: 0 4px;
  border: 1px solid var(--line-strong);
  border-radius: 3px;
  color: var(--muted);
  font-family: var(--font-mono);
  font-size: 9px;
  font-weight: 600;
  line-height: 13px;
  letter-spacing: 0.04em;
  vertical-align: 1px;
}

.src.pkdb {
  border-color: color-mix(in srgb, var(--source-pkdb) 60%, transparent);
  color: var(--source-pkdb);
}

ul {
  margin: 0;
  padding: 0;
  list-style: none;
}

.item {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 4px 4px 4px 9px;
  border-left: 2px solid transparent;
  border-radius: var(--radius);
  cursor: pointer;
}

.item:hover {
  background: var(--raised);
}

.item.on {
  border-left-color: var(--kind);
  background: var(--control);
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

.title {
  color: var(--text);
}

.sub {
  font-size: 10px;
}

.count {
  min-width: 16px;
  padding: 0 4px;
  border-radius: 7px;
  background: color-mix(in srgb, var(--kind) 35%, transparent);
  font-size: 10px;
  line-height: 14px;
  text-align: center;
}

.add {
  visibility: hidden;
}

.item:hover .add,
.item.on .add {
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
