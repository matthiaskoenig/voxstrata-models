<script setup lang="ts">
import { computed, ref } from "vue";
import { VOXEL } from "../api/types";
import { useEditor } from "../store/editor";
const editor = useEditor();

const volumeError = ref(false);
function setVolume(input: HTMLInputElement): void {
  const size = input.valueAsNumber;
  volumeError.value =
    input.validity.badInput || (input.value !== "" && (!Number.isFinite(size) || size <= 0));
  if (volumeError.value) {
    input.value = editor.doc?.Vvoxel?.toString() ?? "";
    return;
  }
  editor.apply(
    (c) => {
      const next = { ...c };
      if (input.value === "") delete next.Vvoxel;
      else next.Vvoxel = size;
      return next;
    },
    input.value === "" ? "Use the reference voxel volume" : `Set ${VOXEL} to ${size} L`,
  );
}

const scaled = computed(
  () =>
    editor.flat?.rules.filter((r) => r.kind === "initial" && /\bVvoxel\b/.test(r.formula ?? "")) ??
    [],
);
const sizes = computed(() => new Map(editor.flat?.compartments.map((c) => [c.id, c.size])));
</script>
<template>
  <div class="voxel-volume nodrag">
    <label class="volume">
      <span class="mono" :data-sbml="VOXEL">{{ VOXEL }}</span>
      <input
        name="voxel-volume"
        class="field mono"
        type="number"
        step="any"
        min="0"
        aria-label="Total voxel volume in litres"
        :value="editor.doc?.Vvoxel ?? ''"
        :placeholder="editor.voxelVolume == null ? 'Auto' : 'Auto · ' + editor.voxelVolume"
        title="Total voxel volume in litres. Clear to use the model reference."
        @input="volumeError = false"
        @change="setVolume($event.target as HTMLInputElement)"
        @keydown.enter="($event.target as HTMLInputElement).blur()"
      />
      L
    </label>
    <p v-if="volumeError" role="alert" class="warn">Enter a positive volume in litres.</p>
    <details v-if="scaled.length" class="nowheel">
      <summary>Volume scaling · {{ scaled.length }} initial assignments</summary>
      <p>Applied once after composition. Rates use the scaled volumes and capacities.</p>
      <div v-for="r in scaled" :key="r.variable" class="rule">
        <b class="mono" :data-sbml="r.variable">{{ r.variable }}</b>
        <span v-if="sizes.get(r.variable) != null">
          · {{ Number(sizes.get(r.variable)!.toPrecision(5)) }} L</span
        >
        <div class="mono muted">= {{ r.formula }}</div>
      </div>
    </details>
  </div>
</template>
<style scoped>
.volume {
  display: flex;
  align-items: center;
  gap: 7px;
  margin: 7px 0;
}
.volume input {
  min-width: 0;
}
.volume input::placeholder {
  color: var(--muted);
}

.voxel-volume {
  font-size: 11px;
}
summary {
  cursor: pointer;
  color: var(--port-species);
}
details {
  font-size: 10px;
  max-height: 230px;
  overflow: auto;
  line-height: 1.55;
}
p {
  margin: 4px 0;
}
.rule {
  padding: 4px 0;
  overflow-wrap: anywhere;
  border-top: 1px solid var(--line);
}
.warn {
  color: var(--warn);
}
</style>
