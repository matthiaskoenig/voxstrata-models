<script setup lang="ts">
import { computed } from "vue";

import type { RegionData } from "../../model/ui";
import { useEditor } from "../../store/editor";

const props = defineProps<{ id: string; data: RegionData }>();
const editor = useEditor();

const selected = computed(
  () =>
    props.data.kind === "phase" &&
    editor.selection?.type === "phase" &&
    editor.selection.id === props.data.phase,
);
</script>

<template>
  <div
    class="region"
    :class="[data.kind, { selected, active: data.active }]"
    :style="{
      width: `${data.width}px`,
      height: `${data.height}px`,
      '--tone': data.color ?? 'var(--line-strong)',
    }"
  >
    <div class="label">
      <span v-if="data.kind === 'phase'" class="swatch" :style="{ background: data.color }" />
      <span class="name">{{ data.title }}</span>
      <span v-if="data.subtitle" class="sub mono muted">{{ data.subtitle }}</span>
    </div>
  </div>
</template>

<style scoped>
.region {
  position: relative;
  border-radius: 6px;
}

.region.voxel {
  border: 1px solid var(--line-strong);
  background:
    repeating-linear-gradient(-45deg, rgb(255 255 255 / 1.2%) 0 6px, transparent 6px 12px),
    rgb(27 29 33 / 55%);
}

.region.phase {
  border: 1px solid color-mix(in srgb, var(--tone) 65%, transparent);
  background: color-mix(in srgb, var(--tone) 12%, transparent);
}

.region.none {
  border: 1px dashed var(--line-strong);
  background: rgb(27 29 33 / 60%);
}

.region.unmapped {
  border: 1px dashed var(--warn);
  background: rgb(224 164 58 / 6%);
}

.region.selected {
  outline: 1.5px solid var(--accent);
  outline-offset: 2px;
}

.region.active {
  box-shadow: 0 0 0 2px var(--accent) inset;
}

.label {
  display: flex;
  align-items: center;
  gap: 7px;
  height: 28px;
  padding: 0 10px;
}

.name {
  font-weight: 600;
}

.voxel > .label .name {
  font-size: 11px;
  letter-spacing: 0.06em;
  text-transform: uppercase;
  color: var(--muted);
}

.sub {
  margin-left: auto;
  overflow: hidden;
  white-space: nowrap;
  text-overflow: ellipsis;
}
</style>
