<script setup lang="ts">
import { PhCaretDown, PhCaretRight } from "@phosphor-icons/vue";
import { Handle, Position, useVueFlow } from "@vue-flow/core";
import { computed, nextTick, watch } from "vue";

import { KIND_COLOR, targetHandle } from "../../model/ui";
import { useEditor } from "../../store/editor";
import PortShape from "./PortShape.vue";

const props = defineProps<{
  id: string;
  data: { instance: string; expanded: boolean; toggle: () => void };
}>();

const editor = useEditor();
const { updateNodeInternals } = useVueFlow();

const instance = computed(() => editor.doc?.instances.find((i) => i.id === props.data.instance));
const kind = computed(() => editor.kinds[props.data.instance]);
const all = computed(() => editor.targets[props.data.instance] ?? []);
const boundBy = computed(() => {
  const result: Record<string, string> = {};
  for (const f of editor.doc?.fields ?? []) for (const t of f.targets) result[t] = f.id;
  return result;
});
const shown = computed(() =>
  props.data.expanded ? all.value : all.value.filter((t) => boundBy.value[t.id]),
);
const selected = computed(
  () => editor.selection?.type === "instance" && editor.selection.id === props.data.instance,
);

function value(v: number | null): string {
  return v === null ? "" : String(Number(v.toPrecision(3)));
}

watch(
  () => [shown.value.length, props.data.expanded],
  async () => {
    await nextTick();
    updateNodeInternals([props.id]);
  },
);
</script>

<template>
  <div
    class="node"
    :class="{ selected }"
    :style="{ '--kind': KIND_COLOR[kind ?? ''] ?? 'var(--muted)' }"
  >
    <header class="hd">
      <span class="kind" />
      <span class="title mono" :data-sbml-model="data.instance">{{ data.instance }}</span>
      <span class="model mono muted">{{ instance?.model }}</span>
    </header>
    <div v-if="!editor.inventories[data.instance]" class="empty muted">Loading the inventory</div>
    <div v-else-if="all.length === 0" class="empty muted">No input a field can set.</div>
    <div
      v-for="t in shown"
      :key="t.id"
      class="row"
      :class="{ bound: boundBy[t.id] }"
      :data-sbml="t.id"
    >
      <Handle :id="targetHandle(t.id)" type="target" :position="Position.Left" class="h-target" />
      <PortShape :kind="t.kind" />
      <span class="tid mono">{{ t.id }}</span>
      <span v-if="t.name && t.name !== t.id" class="sbml-name muted">{{ t.name }}</span>
      <span class="fill" />
      <span v-if="boundBy[t.id]" class="by mono">{{ boundBy[t.id] }}</span>
      <span v-else class="val mono muted">{{ value(t.value) }}</span>
      <span class="units mono muted">{{ t.units ?? "" }}</span>
    </div>
    <button v-if="all.length > 0" class="more" @click.stop="data.toggle()">
      <component :is="data.expanded ? PhCaretDown : PhCaretRight" :size="11" />
      {{ data.expanded ? "Show the set inputs" : `Show all ${all.length} inputs` }}
    </button>
  </div>
</template>

<style scoped>
.node {
  width: 300px;
  border: 1px solid var(--line-strong);
  border-radius: var(--radius);
  background: var(--raised);
  box-shadow: var(--shadow);
}

.node.selected {
  outline: 1.5px solid var(--accent);
  outline-offset: 1px;
}

.hd {
  display: flex;
  align-items: center;
  gap: 8px;
  height: 30px;
  padding: 0 10px;
  border-bottom: 1px solid var(--line);
}

.kind {
  width: 4px;
  height: 16px;
  border-radius: 2px;
  background: var(--kind);
}

.title {
  font-weight: 600;
}

.model {
  overflow: hidden;
  font-size: 10px;
  white-space: nowrap;
  text-overflow: ellipsis;
}

.row {
  position: relative;
  display: flex;
  align-items: center;
  gap: 7px;
  height: 22px;
  padding: 0 10px 0 14px;
}

.row.bound {
  background: color-mix(in srgb, var(--field) 9%, transparent);
}

.tid {
  font-size: 11px;
}

.fill {
  flex: 1;
}

.by {
  color: var(--field);
  font-size: 10px;
}

.val,
.units {
  font-size: 10px;
}

.units {
  max-width: 80px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.empty {
  padding: 8px 12px;
  font-size: 11px;
}

.more {
  display: flex;
  align-items: center;
  gap: 4px;
  width: 100%;
  height: 24px;
  padding: 0 10px;
  border: 0;
  border-top: 1px solid var(--line);
  background: transparent;
  color: var(--muted);
  font-size: 11px;
  cursor: pointer;
}

.more:hover {
  color: var(--text);
}

.node :deep(.h-target) {
  left: -1px;
  width: 9px;
  height: 9px;
  border: 1.5px solid var(--field);
  background: var(--panel);
}
</style>
