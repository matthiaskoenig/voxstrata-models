<script setup lang="ts">
import { PhTrash, PhWaveform, PhX } from "@phosphor-icons/vue";
import { computed } from "vue";
import { FIELD_PRESETS, addField, bindField, unbindField } from "../model/composition";
import { useEditor } from "../store/editor";

const editor = useEditor();
const fields = computed(() => editor.doc?.fields ?? []);
const owner = computed(() => {
  const assigned = new Map<string, string>();
  for (const field of fields.value)
    for (const target of field.targets) assigned.set(target, field.id);
  return assigned;
});
const groups = computed(() =>
  Object.entries(editor.targets).filter(([, targets]) => targets.length),
);
const count = computed(() => groups.value.reduce((sum, [, targets]) => sum + targets.length, 0));

function pick(event: Event): string {
  const select = event.target as HTMLSelectElement;
  const value = select.value;
  select.value = "";
  return value;
}

function add(event: Event): void {
  const value = pick(event);
  const preset = FIELD_PRESETS.find((p) => p.id === value);
  if (!preset || !editor.doc) return;
  const { composition, id } = addField(editor.doc, preset);
  editor.apply(() => composition, `Add field ${id}`);
  editor.select({ type: "field", id });
}

function assign(id: string, event: Event): void {
  const target = pick(event);
  if (!target) return;
  editor.apply((c) => bindField(c, id, target), `Set ${target} from field ${id}`);
  editor.select({ type: "field", id });
}

function unset(id: string, target: string): void {
  editor.apply((c) => unbindField(c, id, target), `Unset ${target} from field ${id}`);
}

function remove(id: string): void {
  editor.select({ type: "field", id });
  editor.removeSelection();
}
</script>

<template>
  <div class="board-fields" @click.stop>
    <select name="add-field" class="field" aria-label="Add field" @change="add">
      <option value="" disabled selected>Add field…</option>
      <option v-for="p in FIELD_PRESETS" :key="p.id" :value="p.id" :title="p.description">
        {{ p.name }}
      </option>
    </select>

    <div v-for="f in fields" :key="f.id" class="entry">
      <div class="row">
        <button
          class="btn ghost inspect"
          :aria-pressed="editor.selection?.type === 'field' && editor.selection.id === f.id"
          :title="f.name ?? f.id"
          @click="editor.select({ type: 'field', id: f.id })"
        >
          <PhWaveform :size="14" weight="bold" />
          <span class="mono">{{ f.id }}</span>
          <span class="muted">{{ f.unit }}</span>
        </button>
        <button
          class="btn ghost icon danger"
          :aria-label="`Remove field ${f.id}`"
          @click="remove(f.id)"
        >
          <PhTrash :size="14" />
        </button>
      </div>
      <div v-for="target in f.targets" :key="target" class="row target">
        <span class="mono" :data-sbml="target" :title="target">{{ target }}</span>
        <button
          class="btn ghost icon danger"
          :aria-label="`Unassign ${target} from ${f.id}`"
          @click="unset(f.id, target)"
        >
          <PhX :size="12" />
        </button>
      </div>
      <select
        class="field"
        :name="'target-' + f.id"
        :aria-label="`Assign variable to ${f.id}`"
        :disabled="!count"
        @change="assign(f.id, $event)"
      >
        <option value="" disabled selected>
          {{ count ? "Assign variable…" : "No model inputs available" }}
        </option>
        <optgroup v-for="[instance, targets] in groups" :key="instance" :label="instance">
          <option
            v-for="t in targets"
            :key="t.id"
            :value="t.id"
            :disabled="owner.get(t.id) === f.id"
          >
            {{ t.id }}{{ t.name && t.name !== t.id ? " · " + t.name : ""
            }}{{ t.units ? " · " + t.units : ""
            }}{{ owner.has(t.id) ? " ← " + owner.get(t.id) : "" }}
          </option>
        </optgroup>
      </select>
    </div>
  </div>
</template>

<style scoped>
.board-fields {
  font-size: 12px;
}
.entry {
  border-top: 1px solid var(--line);
  padding-top: 6px;
  margin-top: 8px;
}
.row {
  display: flex;
  align-items: center;
  justify-content: space-between;
}
.inspect {
  color: var(--field);
  padding: 0 4px;
  min-width: 0;
}
.inspect[aria-pressed="true"] {
  background: var(--field-deep);
}
span {
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.icon,
svg {
  flex-shrink: 0;
}
.target {
  padding-left: 25px;
}
.entry select {
  margin-top: 4px;
}
</style>
