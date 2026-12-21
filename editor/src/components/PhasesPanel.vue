<script setup lang="ts">
import { PhDrop, PhPlus, PhWarning } from "@phosphor-icons/vue";
import { computed } from "vue";

import type { CatalogPhase } from "../api/types";
import { addPhase } from "../model/composition";
import { useEditor } from "../store/editor";

const editor = useEditor();

const own = computed(() => new Set((editor.doc?.phases ?? []).map((p) => p.id)));
const unmapped = computed(() =>
  editor.volumes.filter((v) => editor.doc?.mapping?.[v.id] === undefined).map((v) => v.id),
);
const mappedCount = computed(() => {
  const counts: Record<string, number> = {};
  for (const phase of Object.values(editor.doc?.mapping ?? {}))
    if (phase) counts[phase] = (counts[phase] ?? 0) + 1;
  return counts;
});

function add(key: CatalogPhase): void {
  let id = "";
  editor.apply((c) => {
    const result = addPhase(
      c,
      key.key,
      editor.phases.map((p) => p.id),
    );
    id = result.id;
    return result.composition;
  }, `Add phase ${key.key}`);
  editor.select({ type: "phase", id });
}
</script>

<template>
  <aside class="panel">
    <h5 class="section-title">Phases of the voxel</h5>
    <ul class="list">
      <li
        v-for="p in editor.phases"
        :key="p.id"
        class="phase"
        :class="{ on: editor.selection?.type === 'phase' && editor.selection.id === p.id }"
        :style="{ '--tone': editor.colorOf(p.phase_key) }"
        @click="editor.select({ type: 'phase', id: p.id })"
      >
        <PhDrop :size="13" weight="fill" class="drop" />
        <span class="name">
          <span class="mono">{{ p.id }}</span>
          <span class="muted key mono">{{ p.phase_key ?? "group" }}</span>
        </span>
        <span v-if="!own.has(p.id)" class="badge" title="A pool of the phase source">source</span>
        <span class="count mono muted" title="Compartments on the phase">{{
          mappedCount[p.id] ?? 0
        }}</span>
      </li>
      <li v-if="editor.phases.length === 0" class="none muted">No phase yet.</li>
    </ul>
    <template v-if="unmapped.length > 0">
      <h5 class="section-title warn"><PhWarning :size="12" /> Unmapped compartments</h5>
      <ul class="list">
        <li
          v-for="c in unmapped"
          :key="c"
          class="chip mono"
          @click="editor.select({ type: 'compartment', id: c })"
        >
          {{ c }}
        </li>
      </ul>
    </template>
    <h5 class="section-title">Add a phase</h5>
    <ul class="list catalog">
      <li
        v-for="k in editor.catalog"
        :key="k.key"
        class="key-item"
        :title="k.description"
        :style="{ '--tone': k.color }"
        @click="add(k)"
      >
        <span class="swatch" />
        <span class="name">
          <span class="mono">{{ k.key }}</span>
          <span class="muted desc">{{ k.description }}</span>
        </span>
        <PhPlus :size="12" class="plus" />
      </li>
    </ul>
    <p class="hint muted">
      A phase is a material of the voxel. Drag the compartments of the models onto their phase.
    </p>
  </aside>
</template>

<style scoped>
.panel {
  display: flex;
  flex-direction: column;
  width: 240px;
  min-height: 0;
  padding: 0 8px 8px;
  overflow-y: auto;
  background: var(--panel);
  border-right: 1px solid var(--line);
}

.list {
  margin: 0;
  padding: 0;
  list-style: none;
}

.phase {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 4px;
  padding: 5px 8px;
  border: 1px solid color-mix(in srgb, var(--tone) 55%, transparent);
  border-radius: 12px;
  background: color-mix(in srgb, var(--tone) 14%, transparent);
  cursor: pointer;
}

.phase:hover,
.phase.on {
  background: color-mix(in srgb, var(--tone) 26%, transparent);
}

.phase.on {
  border-color: var(--accent);
}

.drop {
  color: var(--tone);
  flex: none;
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

.key,
.desc {
  font-size: 10px;
}

.count {
  font-size: 11px;
}

.chip {
  margin-bottom: 3px;
  padding: 3px 8px;
  border: 1px dashed var(--warn);
  border-radius: var(--radius);
  font-size: 11px;
  cursor: pointer;
}

.chip:hover {
  background: var(--raised);
}

.section-title.warn {
  display: flex;
  align-items: center;
  gap: 5px;
  color: var(--warn);
}

.key-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 4px 6px;
  border-radius: var(--radius);
  cursor: pointer;
}

.key-item:hover {
  background: var(--raised);
}

.swatch {
  width: 10px;
  height: 10px;
  border-radius: 50%;
  background: var(--tone);
  flex: none;
}

.plus {
  visibility: hidden;
  color: var(--muted);
}

.key-item:hover .plus {
  visibility: visible;
}

.none {
  padding: 6px 4px;
}

.hint {
  margin: 10px 2px 0;
  font-size: 11px;
}
</style>
