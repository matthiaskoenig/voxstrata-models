<script setup lang="ts">
import { computed } from "vue";
import { useEditor } from "../store/editor";
import { setMapping } from "../model/composition";

const props = defineProps<{ volume: string; compact?: boolean }>();
const editor = useEditor();
const target = computed(() => editor.doc?.mapping?.[props.volume]);
const phase = computed(() => editor.phases.find((p) => p.id === target.value));
const label = computed(() =>
  Array.isArray(target.value)
    ? "Sum of parts"
    : target.value === null
      ? "No phase"
      : (target.value ?? "Map phase"),
);

function change(event: Event) {
  const value = (event.target as HTMLSelectElement).value;
  const suggestion = editor.mappingSuggestions[props.volume];
  const mapping =
    value === ""
      ? undefined
      : value === ":none"
        ? null
        : value === ":parts"
          ? Array.isArray(suggestion)
            ? suggestion
            : []
          : value;
  editor.apply(
    (c) => setMapping(c, props.volume, mapping),
    `Map ${props.volume} to ${value === ":parts" ? "parts" : value === ":none" ? "no phase volume" : value || "unmapped"}`,
  );
  editor.select({ type: "compartment", id: props.volume });
}
</script>

<template>
  <select
    class="mono nodrag"
    :class="compact ? 'mapping' : 'field'"
    :style="{ '--tone': target === undefined ? 'var(--warn)' : editor.colorOf(phase?.phase_key) }"
    :name="(compact ? 'top-' : 'inspector-') + volume"
    :aria-label="(compact ? 'Map top compartment ' : 'Phase of ') + volume"
    :title="volume + ' · ' + label"
    :value="Array.isArray(target) ? ':parts' : target === null ? ':none' : (target ?? '')"
    @click.stop="editor.select({ type: 'compartment', id: volume })"
    @change="change"
  >
    <option value="">Map phase</option>
    <option value=":none">No phase volume</option>
    <option value=":parts">Sum of parts</option>
    <option v-if="typeof target === 'string' && !phase" :value="target" disabled>
      {{ target }} (missing)
    </option>
    <option v-for="p in editor.phases" :key="p.id" :value="p.id">
      {{ p.id }}{{ !compact && p.id !== p.phase_key ? " (" + (p.phase_key ?? "group") + ")" : "" }}
    </option>
  </select>
</template>
<style scoped>
.mapping {
  flex: 0 0 auto;
  padding: 2px 3px;
  max-width: 46%;
  min-width: 85px;
  text-overflow: ellipsis;
  border: 1px solid color-mix(in srgb, var(--tone) 50%, transparent);
  background: color-mix(in srgb, var(--tone) 14%, var(--panel));
  border-radius: var(--radius);
  cursor: pointer;
}
.mapping:hover {
  border-color: var(--tone);
}
option {
  background: var(--panel);
}
</style>
