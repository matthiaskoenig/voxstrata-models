<script setup lang="ts">
import { PhDrop } from "@phosphor-icons/vue";
import { computed, ref, watch } from "vue";
import type { BileSettings, BileSystem } from "../api/types";
import { TREE_COLORS } from "../model/ui";
const props = defineProps<{
  bile: BileSystem;
  active: boolean;
  override?: Partial<BileSettings>;
}>();
const emit = defineEmits<{ change: [settings: BileSettings] }>();
const options = computed(() => ({ ...props.bile.settings, ...props.override }));
const times = ref("");
const error = ref("");
watch(
  () => options.value.times.join(", "),
  (value) => {
    times.value = value;
    error.value = "";
  },
  { immediate: true },
);
function update(patch: Partial<BileSettings>) {
  error.value = "";
  emit("change", { ...options.value, ...patch });
}
function changeTimes() {
  const starts = times.value.split(",").map((s) => (s.trim() === "" ? NaN : Number(s)));
  if (
    starts.length > 64 ||
    starts.some((n) => !Number.isFinite(n) || n < 0) ||
    new Set(starts).size !== starts.length
  ) {
    error.value = "Enter up to 64 distinct start times in minutes, separated by commas.";
    return;
  }
  update({ times: starts.sort((a, b) => a - b) });
}
function changeNumber(e: Event, key: "factor" | "duration") {
  const input = e.target as HTMLInputElement;
  if (!input.checkValidity()) {
    input.reportValidity();
    input.value = String(options.value[key]);
    return;
  }
  update({ [key]: input.valueAsNumber });
}
</script>
<template>
  <section>
    <h3><PhDrop weight="fill" :style="{ color: TREE_COLORS.B }" />Gallbladder emptying</h3>
    <label
      >Food signal
      <select
        name="bile-mode"
        class="field"
        :value="options.mode"
        @change="
          update({ mode: ($event.target as HTMLSelectElement).value as BileSettings['mode'] })
        "
      >
        <option value="source">PBPK input · FED = {{ bile.fed ?? 0 }}</option>
        <option value="fasted">Fasted</option>
        <option value="fed">Fed</option>
        <option value="meals">Scheduled meals</option>
      </select>
    </label>
    <template v-if="options.mode === 'meals'">
      <label
        >Starts (min)<input
          name="meal-times"
          v-model="times"
          class="field mono"
          @change="changeTimes"
          @keydown.enter="($event.target as HTMLInputElement).blur()"
      /></label>
      <p v-if="error" role="alert">{{ error }}</p>
      <label
        >Duration (min)<input
          name="meal-duration"
          type="number"
          step="any"
          min="0.001"
          required
          class="field"
          :value="options.duration"
          @change="changeNumber($event, 'duration')"
      /></label>
    </template>
    <label v-if="options.mode !== 'fasted'"
      >Fed factor (×)
      <input
        name="bile-factor"
        type="number"
        min="1"
        step="any"
        required
        class="field"
        :value="options.factor"
        @change="changeNumber($event, 'factor')"
      />
    </label>
    <p v-if="active" class="muted">
      Baseline {{ bile.k_bile?.toPrecision(4) }} min⁻¹<span v-if="options.mode !== 'fasted'">
        · Fed {{ (bile.k_bile * options.factor).toPrecision(4) }} min⁻¹</span
      >
    </p>
    <p v-else class="muted">No hepatic drug secretion into bile in this model.</p>
  </section>
</template>
<style scoped>
section {
  padding: 14px;
  display: grid;
  gap: 8px;
  border-bottom: 1px solid var(--line);
  grid-template-columns: minmax(0, 1fr);
}
h3 {
  display: flex;
  align-items: center;
  font-size: 12px;
  gap: 8px;
  margin: 0;
}
label {
  display: grid;
  grid-template-columns: 86px minmax(0, 1fr);
  align-items: center;
  gap: 8px;
  color: var(--muted);
}
.field {
  width: 100%;
  color: var(--text);
}
p {
  font-size: 11px;
  margin: 0;
}
[role="alert"] {
  color: var(--warn);
}
</style>
