<script setup lang="ts">
import { PhWaveform } from "@phosphor-icons/vue";
import { Handle, Position } from "@vue-flow/core";
import { computed } from "vue";

import { fieldHandle } from "../../model/ui";
import { useEditor } from "../../store/editor";

const props = defineProps<{ id: string; data: { field: string } }>();
const editor = useEditor();

const field = computed(() => editor.doc?.fields?.find((f) => f.id === props.data.field));
const selected = computed(
  () => editor.selection?.type === "field" && editor.selection.id === props.data.field,
);
const problems = computed(() =>
  editor.messages.filter((m) => m.target === props.data.field && m.level === "error"),
);
/** the position of the default in the range, in percent, if both are known */
const marker = computed(() => {
  const f = field.value;
  if (!f || f.min === undefined || f.max === undefined || f.default === undefined) return null;
  if (f.max <= f.min) return null;
  return Math.min(100, Math.max(0, ((f.default - f.min) / (f.max - f.min)) * 100));
});

function format(value: number | undefined): string {
  return value === undefined ? "-" : String(Number(value.toPrecision(4)));
}
</script>

<template>
  <div class="fnode" :class="{ selected, invalid: problems.length > 0 }">
    <div class="hd">
      <PhWaveform :size="15" weight="bold" class="icon" />
      <span class="fid mono">{{ data.field }}</span>
      <span v-if="field?.unit" class="unit mono">{{ field.unit }}</span>
    </div>
    <div v-if="field?.name" class="name muted">{{ field.name }}</div>
    <div class="range mono">
      <span>{{ format(field?.min) }}</span>
      <span class="bar">
        <i v-if="marker !== null" class="marker" :style="{ left: `${marker}%` }" />
      </span>
      <span>{{ format(field?.max) }}</span>
    </div>
    <div class="foot muted">
      <span>default {{ format(field?.default) }}</span>
      <span class="fill" />
      <span>{{ field?.targets.length ?? 0 }} set</span>
    </div>
    <Handle
      :id="fieldHandle(data.field)"
      type="source"
      :position="Position.Right"
      class="h-field"
    />
  </div>
</template>

<style scoped>
.fnode {
  position: relative;
  width: 240px;
  padding: 8px 14px 8px 12px;
  border: 1.5px solid color-mix(in srgb, var(--field) 70%, transparent);
  border-radius: 18px;
  background:
    repeating-linear-gradient(
      90deg,
      color-mix(in srgb, var(--field) 7%, transparent) 0 2px,
      transparent 2px 9px
    ),
    color-mix(in srgb, var(--field-deep) 55%, var(--panel));
  box-shadow: var(--shadow);
}

.fnode.selected {
  outline: 1.5px solid var(--accent);
  outline-offset: 2px;
}

.fnode.invalid {
  border-color: var(--error);
}

.hd {
  display: flex;
  align-items: center;
  gap: 7px;
}

.icon {
  color: var(--field);
  flex: none;
}

.fid {
  font-weight: 700;
  color: var(--text);
}

.unit {
  margin-left: auto;
  padding: 0 6px;
  border-radius: 8px;
  background: rgb(0 0 0 / 30%);
  color: var(--field);
  font-size: 10px;
  line-height: 16px;
}

.name {
  margin: 2px 0 0 22px;
  overflow: hidden;
  font-size: 11px;
  white-space: nowrap;
  text-overflow: ellipsis;
}

.range {
  display: flex;
  align-items: center;
  gap: 6px;
  margin: 7px 0 3px;
  font-size: 10px;
  color: var(--muted);
}

.bar {
  position: relative;
  flex: 1;
  height: 4px;
  border-radius: 2px;
  background: linear-gradient(90deg, var(--field-deep), var(--field));
}

.marker {
  position: absolute;
  top: -3px;
  width: 2px;
  height: 10px;
  margin-left: -1px;
  border-radius: 1px;
  background: var(--text);
}

.foot {
  display: flex;
  font-size: 10px;
}

.fill {
  flex: 1;
}

.fnode :deep(.h-field) {
  width: 11px;
  height: 11px;
  border: 2px solid var(--field);
  background: var(--panel);
}
</style>
