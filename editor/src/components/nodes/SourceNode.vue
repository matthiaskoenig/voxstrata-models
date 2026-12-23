<script setup lang="ts">
import { Handle, Position } from "@vue-flow/core";
import { computed } from "vue";

import { KIND_COLOR } from "../../model/ui";
import { useEditor } from "../../store/editor";

const props = defineProps<{ id: string; data: { instance: string } }>();
const editor = useEditor();

const instance = computed(() => editor.doc?.instances.find((i) => i.id === props.data.instance));
const kind = computed(() => editor.kinds[props.data.instance] ?? "");
const selected = computed(
  () => editor.selection?.type === "instance" && editor.selection.id === props.data.instance,
);
</script>

<template>
  <div class="card" :class="{ selected }" :style="{ '--kind': KIND_COLOR[kind] ?? 'var(--muted)' }">
    <span class="dot" />
    <span class="body">
      <span class="sid mono" :data-sbml-model="data.instance">{{ data.instance }}</span>
      <span class="model mono muted">{{ instance?.model }}</span>
    </span>
    <span class="badge">{{ kind }}</span>
    <Handle type="source" :position="Position.Right" :connectable="false" />
  </div>
</template>

<style scoped>
.card {
  display: flex;
  align-items: center;
  gap: 8px;
  width: 230px;
  height: 42px;
  padding: 0 10px;
  border: 1px solid var(--line);
  border-left: 3px solid var(--kind);
  border-radius: var(--radius);
  background: var(--raised);
  box-shadow: var(--shadow);
}

.card.selected {
  outline: 1.5px solid var(--accent);
  outline-offset: 1px;
}

.dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: var(--kind);
  flex: none;
}

.body {
  display: flex;
  flex-direction: column;
  flex: 1;
  min-width: 0;
}

.sid {
  font-weight: 600;
  color: var(--text);
}

.model {
  overflow: hidden;
  white-space: nowrap;
  text-overflow: ellipsis;
  font-size: 10px;
}

.card :deep(.vue-flow__handle) {
  opacity: 0;
}
</style>
