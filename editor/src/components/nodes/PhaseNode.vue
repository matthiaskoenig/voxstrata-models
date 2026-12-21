<script setup lang="ts">
import { Handle, Position } from "@vue-flow/core";
import { computed } from "vue";

import { phaseHandle } from "../../model/ui";
import { useEditor } from "../../store/editor";

const props = defineProps<{ id: string; data: { phase: string } }>();
const editor = useEditor();

const phase = computed(() => editor.phases.find((p) => p.id === props.data.phase));
const color = computed(() => editor.colorOf(phase.value?.phase_key));
const mapped = computed(() =>
  Object.entries(editor.doc?.mapping ?? {})
    .filter(([, p]) => p === props.data.phase)
    .map(([c]) => c),
);
const selected = computed(
  () => editor.selection?.type === "phase" && editor.selection.id === props.data.phase,
);
</script>

<template>
  <div
    class="phase"
    :class="{ selected, group: phase?.kind === 'group' }"
    :style="{ '--phase': color }"
  >
    <Handle :id="phaseHandle(data.phase)" type="source" :position="Position.Left" />
    <span class="swatch" :style="{ background: color }" />
    <span class="body">
      <span class="pid mono">{{ data.phase }}</span>
      <span class="key muted">
        {{ phase?.phase_key ?? "group"
        }}<template v-if="phase?.fraction"> · {{ phase.fraction }}</template>
      </span>
    </span>
    <span class="count mono muted" :title="mapped.join(', ')">{{ mapped.length }}</span>
  </div>
</template>

<style scoped>
.phase {
  display: flex;
  align-items: center;
  gap: 8px;
  width: 220px;
  height: 40px;
  padding: 0 10px 0 12px;
  border: 1px solid var(--line);
  border-left: 3px solid var(--phase);
  border-radius: var(--radius);
  background: var(--raised);
  box-shadow: var(--shadow);
}

.phase.group {
  border-style: dashed;
  border-left-style: solid;
}

.phase.selected {
  outline: 1.5px solid var(--accent);
  outline-offset: 1px;
}

.body {
  display: flex;
  flex-direction: column;
  min-width: 0;
  flex: 1;
}

.pid {
  font-weight: 600;
  color: var(--text);
}

.key {
  overflow: hidden;
  white-space: nowrap;
  text-overflow: ellipsis;
  font-size: 11px;
}

.phase :deep(.vue-flow__handle) {
  background: var(--phase);
}
</style>
