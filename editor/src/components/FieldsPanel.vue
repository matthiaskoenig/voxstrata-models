<script setup lang="ts">
import { PhPlus, PhWaveform } from "@phosphor-icons/vue";

import { type FieldPreset, FIELD_PRESETS, addField } from "../model/composition";
import { useEditor } from "../store/editor";

const editor = useEditor();

function add(preset: FieldPreset): void {
  let id = "";
  editor.apply((c) => {
    const result = addField(c, preset);
    id = result.id;
    return result.composition;
  }, `Add field ${preset.id}`);
  editor.select({ type: "field", id });
}

function errorsOf(id: string): number {
  return editor.messages.filter((m) => m.target === id && m.level === "error").length;
}
</script>

<template>
  <aside class="panel">
    <h5 class="section-title">Fields of the voxel</h5>
    <ul class="list">
      <li
        v-for="f in editor.doc?.fields ?? []"
        :key="f.id"
        class="field-item"
        :class="{ on: editor.selection?.type === 'field' && editor.selection.id === f.id }"
        @click="editor.select({ type: 'field', id: f.id })"
      >
        <PhWaveform :size="13" weight="bold" class="icon" />
        <span class="name">
          <span class="mono">{{ f.id }}</span>
          <span class="muted sub">{{ f.name ?? f.unit ?? "" }}</span>
        </span>
        <span v-if="errorsOf(f.id)" class="err mono">{{ errorsOf(f.id) }}</span>
        <span class="count mono muted" title="Inputs it sets">{{ f.targets.length }}</span>
      </li>
      <li v-if="(editor.doc?.fields ?? []).length === 0" class="none muted">No field yet.</li>
    </ul>
    <h5 class="section-title">Add a field</h5>
    <ul class="list">
      <li
        v-for="p in FIELD_PRESETS"
        :key="p.id"
        class="preset"
        :title="p.description"
        @click="add(p)"
      >
        <span class="name">
          <span>{{ p.name }}</span>
          <span class="muted sub mono"
            >{{ p.unit ?? "no unit"
            }}{{ p.min !== undefined ? ` · [${p.min}, ${p.max ?? "∞"}]` : "" }}</span
          >
        </span>
        <PhPlus :size="12" class="plus" />
      </li>
    </ul>
    <p class="hint muted">
      A field is external numerical information of a voxel, such as its position or a protein
      amount, which a study supplies. It sets inputs of the models once, at the start.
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

.field-item {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 4px;
  padding: 5px 9px;
  border: 1px solid color-mix(in srgb, var(--field) 55%, transparent);
  border-radius: 14px;
  background: color-mix(in srgb, var(--field-deep) 45%, transparent);
  cursor: pointer;
}

.field-item:hover {
  background: color-mix(in srgb, var(--field-deep) 75%, transparent);
}

.field-item.on {
  border-color: var(--accent);
}

.icon {
  color: var(--field);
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

.sub {
  font-size: 10px;
}

.count {
  font-size: 11px;
}

.err {
  padding: 0 5px;
  border-radius: 7px;
  background: var(--error);
  color: #fff;
  font-size: 10px;
}

.preset {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 4px 6px;
  border-radius: var(--radius);
  cursor: pointer;
}

.preset:hover {
  background: var(--raised);
}

.plus {
  visibility: hidden;
  color: var(--muted);
}

.preset:hover .plus {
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
