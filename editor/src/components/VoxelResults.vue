<script setup lang="ts">
import { computed, ref } from "vue";
import { useEditor } from "../store/editor";
import { PhArrowSquareOut } from "@phosphor-icons/vue";
import type { VoxelRun } from "../api/types";

const props = defineProps<{ run: VoxelRun }>();
const [nx, ny, nz] = props.run.dims;
const tumorKey = props.run.states?.tumor ?? "cells.tumor";
const deadKey = props.run.states?.necrotic ?? "cells.necrosis";
const field = ref(tumorKey in props.run.fields && deadKey in props.run.fields ? deadKey : "S");
const editor = useEditor();
const launching = ref(false);
const problem = ref("");
async function launch() {
  if (!props.run.saved) return;
  launching.value = true;
  problem.value = "";
  try {
    await editor.launchStudio(
      props.run.saved.id,
      field.value,
      props.run.times[frame.value]!,
      depth.value,
    );
  } catch (e) {
    problem.value = String(e);
  } finally {
    launching.value = false;
  }
}
const frame = ref(props.run.times.length - 1);
const depth = ref(Math.floor(nz / 2));
const probe = ref(0);
const names: Record<string, string> = {
  S: "Substrate · fluid",
  P: "Product · fluid",
  "cells.S": "Substrate · cells",
  "cells.T": "Toxic byproduct · cells",
  [deadKey]: "Necrotic fraction",
  [tumorKey]: "Viable tumor fraction",
  "cells.P": "Product · cells",
  tracer: "Tracer · bile",
};

// These small examples fit in memory. Decode each visited field once per run.
const grids = new Map<string, Float32Array>();
function grid(key: string) {
  const cached = grids.get(key);
  if (cached) return cached;
  const bytes = Uint8Array.from(atob(props.run.fields[key]!), (c) => c.charCodeAt(0));
  const view = new DataView(bytes.buffer);
  const data = Float32Array.from({ length: bytes.length / 4 }, (_, i) =>
    view.getFloat32(i * 4, true),
  );
  grids.set(key, data);
  return data;
}
const values = computed(() => grid(field.value));
const offset = computed(() => (frame.value * nz + depth.value) * nx * ny);
const fractions = computed(() => {
  if (!props.run.fields[tumorKey] || !props.run.fields[deadKey]) return [];
  const i = offset.value + probe.value;
  const tumor = grid(tumorKey)[i]!;
  const dead = grid(deadKey)[i]!;
  if (!Number.isFinite(tumor + dead)) return [];
  return [
    { label: "Healthy", value: 1 - dead - tumor, color: "#48b9a2" },
    { label: "Viable tumor", value: tumor, color: "#b983db" },
    { label: "Necrotic", value: dead, color: "#a8b0bc" },
  ];
});
// Keep the colour scale constant across time and depth for the selected field.
const peak = computed(() =>
  values.value.reduce((m, v) => (Number.isFinite(v) ? Math.max(m, v) : m), 0),
);
const slice = computed(() => values.value.subarray(offset.value, offset.value + nx * ny));
function value(v: number) {
  if (!Number.isFinite(v)) return "No data";
  if (field.value === deadKey || field.value === tumorKey)
    return Number((100 * v).toPrecision(4)) + "%";
  return Number(v.toPrecision(4)) + " mM";
}
function colour(v: number) {
  if (!Number.isFinite(v)) return "transparent";
  const f = Math.min(1, Math.max(0, v / (peak.value || 1)));
  return f < 0.5
    ? `rgb(${18 + 14 * f} ${35 + 258 * f} ${64 + 192 * f})`
    : `rgb(${25 + 446 * (f - 0.5)} ${164 + 132 * (f - 0.5)} ${160 - 124 * (f - 0.5)})`;
}
</script>

<template>
  <section class="results" aria-label="Voxel results">
    <div class="controls">
      <select name="result-field" class="field" v-model="field" aria-label="Result field">
        <option v-for="(_, id) in run.fields" :key="id" :value="id">{{ names[id] ?? id }}</option>
      </select>
      <label
        >Time
        <select name="result-frame" class="field" v-model="frame">
          <option v-for="(time, i) in run.times" :key="time" :value="i">{{ time }} s</option>
        </select>
      </label>
      <label v-if="nz > 1"
        >Slice
        <select name="result-depth" class="field" v-model="depth">
          <option v-for="z in nz" :key="z" :value="z - 1">{{ z }} / {{ nz }}</option>
        </select>
      </label>
    </div>
    <div class="map" :class="{ square: ny > 1 }">
      <svg
        :viewBox="`0 0 ${nx} ${ny}`"
        role="img"
        :aria-label="`${names[field]} after ${run.times[frame]} seconds`"
        shape-rendering="crispEdges"
      >
        <rect
          v-for="(v, i) in slice"
          :key="i"
          :x="i % nx"
          :y="Math.floor(i / nx)"
          width="1"
          height="1"
          :fill="colour(v)"
          :stroke="i === probe ? 'white' : 'var(--panel)'"
          :stroke-width="ny === 1 ? 0.028 : i === probe ? 0.14 : 0"
          @pointerenter="probe = i"
          @click="probe = i"
        />
      </svg>
      <div class="scale">
        <span>0</span>
        <div></div>
        <span>{{ value(peak) }}</span>
      </div>
    </div>
    <label class="probe">
      Voxel ({{ (probe % nx) + 1 }}, {{ Math.floor(probe / nx) + 1 }}, {{ depth + 1 }})
      <input
        name="voxel-probe"
        aria-label="Probe voxel"
        type="range"
        min="0"
        :max="nx * ny - 1"
        v-model.number="probe"
      />
      <output class="mono">{{ value(slice[probe]!) }}</output>
    </label>
    <div
      class="fractions"
      v-if="fractions.length"
      aria-label="Hepatocyte fractions at the selected voxel"
    >
      <div class="shares">
        <span
          v-for="part in fractions"
          :key="part.label"
          :style="{ width: part.value * 100 + '%', background: part.color }"
        ></span>
      </div>
      <span v-for="part in fractions" :key="part.label"
        ><i :style="{ background: part.color }"></i>{{ part.label }}
        {{ (part.value * 100).toFixed(2) }}%</span
      >
    </div>
    <div class="muted">
      Voxel CPU · {{ run.steps }} cell steps · Max balance residual
      {{ run.residual.toExponential(2) }}
    </div>
    <div v-if="run.saved" class="saved">
      <input
        class="field mono"
        name="saved-store"
        aria-label="Saved Zarr store"
        readonly
        :value="run.saved.store"
        @focus="($event.target as HTMLInputElement).select()"
        :title="run.saved.store"
      />
      <button v-if="run.saved.studio" class="btn primary" :disabled="launching" @click="launch">
        <PhArrowSquareOut :size="15" /> Open in Studio
      </button>
      <span v-else class="muted">Open this folder in Voxstrata Studio.</span>
    </div>
    <p v-if="problem" role="alert">{{ problem }}</p>
  </section>
</template>
<style scoped>
.fractions {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  gap: 6px;
  margin: 12px 0;
  font-variant-numeric: tabular-nums;
}
.shares {
  display: flex;
  width: 100%;
  height: 6px;
  border-radius: 4px;
  overflow: hidden;
}
.fractions i {
  display: inline-block;
  width: 7px;
  height: 7px;
  border-radius: 50%;
  margin-right: 5px;
}
.saved {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-top: 12px;
}
.saved input {
  font-size: 11px;
}
[role="alert"] {
  color: var(--error);
}
.results {
  margin-top: 16px;
  border-top: 1px solid var(--line);
  padding-top: 14px;
}
.controls,
.controls label,
.scale,
.probe {
  display: flex;
  gap: 8px;
  align-items: center;
}
.controls {
  flex-wrap: wrap;
  justify-content: space-between;
}
.controls .field {
  width: auto;
  max-width: 100%;
}
.controls label {
  white-space: nowrap;
}
.map {
  margin: 12px auto;
}
.square {
  max-width: min(31vh, 300px);
}
svg {
  display: block;
  width: 100%;
  cursor: crosshair;
}
.scale {
  font-size: 11px;
  margin-top: 6px;
  color: var(--muted);
}
.scale div {
  flex: 1;
  height: 6px;
  background: linear-gradient(to right, #122340, #19a4a0, #f8e662);
}
.probe {
  flex-wrap: wrap;
  margin: 8px 0;
}
input {
  flex: 1;
  min-width: 50px;
  accent-color: var(--accent);
}
</style>
