<script setup lang="ts">
import { Handle, Position } from "@vue-flow/core";
import { computed } from "vue";

import type { ChipRow } from "../../model/phaseLayout";
import { useEditor } from "../../store/editor";
import PortShape from "./PortShape.vue";

const props = defineProps<{
  id: string;
  data: {
    compartment: string;
    models: number;
    /** the species of the volume, grouped by the submodels they come from */
    rows: ChipRow[];
    /** the compartments the volume is subdivided into */
    parts?: string[];
    /** the phase or the parts the service suggests for the volume */
    suggestion?: string;
    height: number;
  };
}>();
const editor = useEditor();

const compartment = computed(() =>
  editor.flat?.compartments.find((x) => x.id === props.data.compartment),
);
const size = computed(() => {
  const c = compartment.value;
  if (!c || c.size === null) return null;
  return `${Number(c.size.toPrecision(3))} ${c.units === "litre" ? "L" : (c.units ?? "")}`;
});
// a rule changes the volume during the simulation, not only its initial assignment
const calculated = computed(() => {
  const how = compartment.value?.calculated;
  return how === "assignment_rule" || how === "rate_rule" ? how : undefined;
});
const selected = computed(
  () => editor.selection?.type === "compartment" && editor.selection.id === props.data.compartment,
);
const expanded = computed(() => editor.expandedVolumes.has(props.data.compartment));
const note = computed(() =>
  props.data.parts
    ? `= ${props.data.parts.join(" + ")}`
    : props.data.suggestion
      ? `suggested: ${props.data.suggestion}`
      : null,
);
</script>

<template>
  <div class="chip" :class="{ selected }" :style="{ height: `${data.height}px` }">
    <Handle type="target" :position="Position.Left" :connectable="false" />
    <div class="head" :data-sbml="data.compartment">
      <PortShape kind="compartment" />
      <span class="cid mono">{{ data.compartment }}</span>
      <span v-if="calculated" class="calc mono muted" title="calculated">f(x)</span>
      <span v-if="compartment?.name" class="sbml-name muted">{{ compartment.name }}</span>
      <span class="fill" />
      <span v-if="size" class="size mono muted">{{ size }}</span>
    </div>
    <div v-if="note" class="row note mono muted" :title="note">{{ note }}</div>
    <div v-if="data.rows.length" class="rows">
      <template v-for="row in data.rows" :key="row.key">
        <div
          v-if="row.type === 'group'"
          class="row group"
          :title="
            row.instances.length > 1
              ? `Species which ${row.instances.join(', ')} share`
              : `Species of ${row.instances[0]}`
          "
        >
          <span
            v-for="i in row.instances"
            :key="i"
            class="from mono"
            :data-sbml-model="i"
            title=""
            :style="{ '--kind': `var(--kind-${editor.kinds[i] ?? 'metabolism'})` }"
            >{{ i }}</span
          >
          <span class="fill" />
          <span class="n mono muted">{{ row.count }}</span>
        </div>
        <div v-else-if="row.type === 'species'" class="row species" :data-sbml="row.id">
          <PortShape kind="species" />
          <span class="sid mono">{{ row.id }}</span>
          <span v-if="row.name" class="sname muted">{{ row.name }}</span>
        </div>
        <button v-else class="row more nodrag" @click.stop="editor.toggleVolume(data.compartment)">
          {{ row.count }} more
        </button>
      </template>
      <button
        v-if="expanded && data.rows.length > 0"
        class="less nodrag"
        title="Show fewer species"
        @click.stop="editor.toggleVolume(data.compartment)"
      >
        fewer
      </button>
    </div>
  </div>
</template>

<style scoped>
.chip {
  position: relative;
  width: 216px;
  border: 1px solid var(--line-strong);
  border-radius: var(--radius);
  background: var(--raised);
  box-shadow: 0 2px 6px rgb(0 0 0 / 35%);
  overflow: hidden;
  cursor: grab;
}

.chip:active {
  cursor: grabbing;
}

.chip.selected {
  border-color: var(--accent);
}

.head {
  display: flex;
  align-items: center;
  gap: 5px;
  height: 24px;
  padding: 0 9px;
}

.cid {
  max-width: 55%;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-weight: 600;
  color: var(--text);
}

.size {
  white-space: nowrap;
  flex: none;
  font-size: 10px;
}
.calc {
  font-size: 10px;
}

.fill {
  flex: 1;
}

.rows {
  border-top: 1px solid var(--line);
  padding-top: 2px;
}

.row {
  display: flex;
  align-items: center;
  gap: 6px;
  width: 100%;
  height: 18px;
  padding: 0 9px;
  font-size: 11px;
  white-space: nowrap;
}

.note {
  font-size: 10px;
  overflow: hidden;
  text-overflow: ellipsis;
}

.group {
  gap: 4px;
}

.from {
  overflow: hidden;
  padding: 0 4px;
  border-left: 2px solid var(--kind);
  color: var(--text);
  font-size: 10px;
  font-weight: 600;
  text-overflow: ellipsis;
}

.n {
  font-size: 10px;
}

.species {
  padding-left: 16px;
}

.sid {
  flex: none;
  color: var(--text);
}

.sname {
  overflow: hidden;
  font-size: 10px;
  text-overflow: ellipsis;
}

.more,
.less {
  border: 0;
  background: transparent;
  color: var(--accent);
  font-size: 10px;
  cursor: pointer;
}

.more {
  padding-left: 16px;
  text-align: left;
}

.less {
  position: absolute;
  top: 28px;
  right: 6px;
  padding: 0 3px;
  background: var(--raised);
}

.chip :deep(.vue-flow__handle) {
  top: 13px;
  opacity: 0;
}
</style>
