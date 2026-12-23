<script setup lang="ts">
import { computed } from "vue";

import { VOXEL } from "../../api/types";
import PhaseIcon from "../PhaseIcon.vue";
import type { RegionData } from "../../model/ui";
import { useEditor } from "../../store/editor";

const props = defineProps<{ id: string; data: RegionData; active: boolean }>();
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
    :class="[data.kind, { selected, active }]"
    :style="{
      width: `${data.width}px`,
      height: `${data.height}px`,
      '--tone': data.color ?? 'var(--line-strong)',
    }"
  >
    <div class="label" :data-sbml="data.kind === 'voxel' ? VOXEL : undefined">
      <PhaseIcon v-if="data.kind === 'phase'" :phase-key="data.phaseKey" class="drop" />
      <span class="name" :data-phase-key="data.phaseKey">{{ data.title }}</span>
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

/* a phase is a material, not a model: a tinted, rounded basin in its color */
.region.phase {
  border: 1.5px solid color-mix(in srgb, var(--tone) 80%, transparent);
  border-radius: 16px;
  background: radial-gradient(
    120% 90% at 50% 0%,
    color-mix(in srgb, var(--tone) 24%, transparent),
    color-mix(in srgb, var(--tone) 9%, transparent)
  );
}

.region.phase > .label {
  border-bottom: 1px solid color-mix(in srgb, var(--tone) 35%, transparent);
  border-radius: 14px 14px 0 0;
  background: color-mix(in srgb, var(--tone) 22%, transparent);
}

.region.phase .name {
  color: color-mix(in srgb, var(--tone) 55%, white);
}

.drop {
  color: var(--tone);
  flex: none;
}

.region.none {
  border: 1px dashed var(--line-strong);
  background: rgb(27 29 33 / 60%);
}

.region.parts {
  border: 1px dashed var(--line-strong);
  background: rgb(27 29 33 / 35%);
}

.region.unmapped {
  border: 1px dashed var(--warn);
  background: rgb(224 164 58 / 6%);
}

.region.selected {
  outline: 1.5px solid var(--accent);
  outline-offset: 2px;
}

.region.phase.selected {
  outline-offset: 3px;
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
