<script setup lang="ts">
import { Handle, Position } from "@vue-flow/core";
import { computed } from "vue";

import { useEditor } from "../../store/editor";
import PortShape from "./PortShape.vue";

const props = defineProps<{ id: string; data: { compartment: string; models: number } }>();
const editor = useEditor();

const size = computed(() => {
  const c = editor.flat?.compartments.find((x) => x.id === props.data.compartment);
  if (!c || c.size === null) return null;
  return `${Number(c.size.toPrecision(3))} ${c.units === "litre" ? "l" : (c.units ?? "")}`;
});
// a rule changes the volume during the simulation, not only its initial assignment
const calculated = computed(() => {
  const how = editor.flat?.compartments.find((x) => x.id === props.data.compartment)?.calculated;
  return how === "assignment_rule" || how === "rate_rule" ? how : undefined;
});
const selected = computed(
  () => editor.selection?.type === "compartment" && editor.selection.id === props.data.compartment,
);
</script>

<template>
  <div
    class="chip"
    :class="{ selected }"
    :title="calculated ? `${data.compartment}: ${calculated}` : data.compartment"
  >
    <Handle type="target" :position="Position.Left" :connectable="false" />
    <PortShape kind="compartment" />
    <span class="cid mono">{{ data.compartment }}</span>
    <span v-if="calculated" class="calc mono muted" title="calculated">f(x)</span>
    <span class="fill" />
    <span v-if="size" class="size mono muted">{{ size }}</span>
  </div>
</template>

<style scoped>
.chip {
  display: flex;
  align-items: center;
  gap: 7px;
  width: 216px;
  height: 26px;
  padding: 0 9px;
  border: 1px solid var(--line-strong);
  border-radius: var(--radius);
  background: var(--raised);
  box-shadow: 0 2px 6px rgb(0 0 0 / 35%);
  cursor: grab;
}

.chip:active {
  cursor: grabbing;
}

.chip.selected {
  border-color: var(--accent);
}

.cid {
  font-weight: 600;
  color: var(--text);
}

.calc {
  font-size: 10px;
}

.fill {
  flex: 1;
}

.chip :deep(.vue-flow__handle) {
  opacity: 0;
}
</style>
