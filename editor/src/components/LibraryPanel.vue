<script setup lang="ts">
import { PhCaretDown, PhCaretRight, PhMagnifyingGlass, PhPlus } from "@phosphor-icons/vue";
import { computed, ref } from "vue";

import type { LibraryModel } from "../api/types";
import { addInstance } from "../model/composition";
import { KINDS, KIND_COLOR, MODEL_MIME, SOURCES, couples, sourceOf } from "../model/ui";
import { useEditor } from "../store/editor";
import PhaseIcon from "./PhaseIcon.vue";

const editor = useEditor();
const query = ref("");
const tools = ref(false);

const groups = computed(() => {
  const q = query.value.trim().toLowerCase();
  const matches = (m: LibraryModel) =>
    !q ||
    m.id.toLowerCase().includes(q) ||
    m.name.toLowerCase().includes(q) ||
    m.description.toLowerCase().includes(q) ||
    (m.package === "pkdb" && "pbpk".includes(q)) ||
    m.phase_keys?.some((key) => key.replaceAll("_", " ").includes(q));
  return KINDS.filter((k) => couples(k.id) === tools.value)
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
    const result = addInstance(c, editor.inventories, model);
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
    <label class="search">
      <PhMagnifyingGlass :size="13" class="muted" />
      <input
        type="search"
        name="search-models"
        v-model="query"
        placeholder="Search models"
        aria-label="Search models"
      />
    </label>
    <div class="kinds" role="group" aria-label="Library section">
      <button :aria-pressed="!tools" :class="{ on: !tools }" @click="tools = false">
        Metabolism
      </button>
      <button :aria-pressed="tools" :class="{ on: tools }" @click="tools = true">
        Composition tools
      </button>
    </div>
    <div class="items">
      <section
        v-for="g in groups"
        :key="g.id"
        class="group"
        :style="{ '--kind': KIND_COLOR[g.id] }"
      >
        <h6 v-if="tools" class="group-title" :title="g.description">
          <i class="bar" />{{ g.label }}
          <span class="muted mono">{{ g.count }}</span>
        </h6>
        <p v-if="tools" class="group-desc muted">{{ g.description }}</p>
        <div v-for="s in g.sources" :key="s.id" class="source">
          <button
            v-if="!tools || g.sources.length > 1 || s.id !== 'package'"
            class="folder"
            :title="s.description"
            :aria-expanded="!isFolded(`${g.id}:${s.id}`)"
            @click="fold(`${g.id}:${s.id}`)"
          >
            <component :is="isFolded(`${g.id}:${s.id}`) ? PhCaretRight : PhCaretDown" :size="10" />
            {{ s.id === "package" ? "Native" : "Imported" }} {{ s.label.toLowerCase() }}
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
              :title="model.id + '\n' + model.description"
              @click="select(model)"
              @dragstart="drag($event, model)"
              @dblclick="add(model)"
            >
              <button class="name" :aria-label="'Inspect ' + model.id">
                <span class="title">{{ model.name }}</span>
                <span class="badges">
                  <span v-if="s.id === 'pkdb'" class="pbpk">{{ s.badge }}</span>
                  <span
                    v-for="key in model.phase_keys"
                    :key="key"
                    class="phase"
                    role="img"
                    :aria-label="key.replaceAll('_', ' ')"
                    :title="key.replaceAll('_', ' ')"
                    :style="{ color: editor.colorOf(key) }"
                  >
                    <PhaseIcon :phase-key="key" :size="14" />
                  </span>
                </span>
                <span class="mono muted sub">{{ model.id }}</span>
              </button>
              <span v-if="used[model.id]" class="count mono" title="Instances in the composition">{{
                used[model.id]
              }}</span>
              <button
                class="btn icon ghost add"
                :title="`Add ${model.id}`"
                :aria-label="`Add ${model.id}`"
                :disabled="!editor.doc"
                @click.stop="add(model)"
                @dblclick.stop
              >
                <PhPlus :size="12" />
              </button>
            </li>
          </ul>
        </div>
      </section>
      <p v-if="groups.length === 0" class="none muted">No model matches.</p>
    </div>
  </aside>
</template>

<style scoped>
.lib {
  display: flex;
  flex-direction: column;
  height: 100%;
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
  border-color: var(--section);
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
  gap: 2px;
  padding: 2px;
  margin-top: 6px;
  border-radius: var(--radius);
  background: var(--bg);
}

.kinds button {
  flex: 1;
  height: 22px;
  padding: 0 2px;
  border: 0;
  border-radius: 3px;
  background: transparent;
  color: #b2b8c2;
  font-size: 11px;
  font-weight: 500;
  cursor: pointer;
}

.kinds button:hover {
  color: var(--text);
}

.kinds button.on {
  background: color-mix(in srgb, var(--section) 18%, var(--panel));
  color: color-mix(in srgb, var(--section) 40%, white);
}

.items {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
}

.group {
  margin-top: 4px;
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
  padding: 4px;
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

ul {
  margin: 0;
  padding: 0;
  list-style: none;
}

.item {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 1px 2px 1px 13px;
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
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  align-items: center;
  text-align: left;
  gap: 2px 6px;
  flex: 1;
  min-width: 0;
  padding: 2px 0;
  background: transparent;
  border: 0;
  cursor: pointer;
}

.name > span {
  overflow: hidden;
  white-space: nowrap;
  text-overflow: ellipsis;
}

.title {
  color: var(--text);
}

.badges,
.phase {
  display: flex;
  align-items: center;
  gap: 3px;
}

.pbpk {
  padding: 1px 4px;
  border-radius: 4px;
  background: color-mix(in srgb, var(--kind) 14%, transparent);
  color: var(--text);
  font-size: 9px;
  line-height: 13px;
  font-weight: 600;
  letter-spacing: 0.04em;
}

.sub {
  grid-column: 1 / -1;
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
  color: var(--muted);
  height: 20px;
}

.item:hover .add,
.item.on .add {
  color: var(--text);
}

.none {
  padding: 8px;
}
</style>
