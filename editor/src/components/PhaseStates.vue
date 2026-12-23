<script setup lang="ts">
import { PhX } from "@phosphor-icons/vue";
import { computed } from "vue";
import type { Phase } from "../api/types";
import { updatePhase } from "../model/composition";
import { useEditor } from "../store/editor";

const props = defineProps<{ phase: Phase }>();
const editor = useEditor();
const groups = computed(() => {
  const parameters = editor.flat?.parameters ?? [];
  return [
    {
      label: "Dimensionless parameters",
      items: parameters.filter((p) => p.units === "dimensionless"),
    },
    { label: "Other parameters", items: parameters.filter((p) => p.units !== "dimensionless") },
    { label: "Species", items: [...(editor.flat?.species ?? [])] },
  ]
    .map((g) => ({ ...g, items: g.items.sort((a, b) => a.id.localeCompare(b.id)) }))
    .filter((g) => g.items.length);
});

const rows = computed(() => {
  const states = props.phase.states ?? {};
  // Keep old mappings visible and removable if the catalog or the model changes.
  const keys = new Set([...editor.cellStates.map((s) => s.key), ...Object.keys(states)]);
  return Array.from(keys, (key) => {
    const state = editor.cellStates.find((s) => s.key === key);
    const symbol = states[key] ?? "";
    const item =
      editor.flat?.parameters.find((p) => p.id === symbol) ??
      editor.flat?.species.find((s) => s.id === symbol);
    const rules = editor.flat?.rules.filter((r) => r.variable === symbol && r.formula) ?? [];
    return { key, state, symbol, item, rules };
  });
});

const shared = computed(() => {
  const available: Record<string, string> = {};
  if (props.phase.phase_key !== "hepatocyte") return available;
  for (const [key, symbol] of Object.entries({ necrotic: "necrosis", tumor: "tumor" })) {
    if (
      !props.phase.states?.[key] &&
      editor.flat?.rules.some((rule) => rule.kind === "rate" && rule.variable === symbol) &&
      editor.flat.parameters.some((p) => p.id === symbol && p.units === "dimensionless")
    )
      available[key] = symbol;
  }
  return available;
});
function useShared() {
  const { id, states } = props.phase;
  editor.apply(
    (c) => updatePhase(c, id, { states: { ...states, ...shared.value } }),
    "Map shared cell states",
  );
}

function map(key: string, symbol: string) {
  const { id, states } = props.phase;
  editor.apply(
    (c) => updatePhase(c, id, { states: { ...states, [key]: symbol } }),
    symbol ? `Map ${id} ${key} to ${symbol}` : `Remove ${id} ${key} mapping`,
  );
}
</script>

<template>
  <section class="states">
    <h5 class="section-title">Cell states</h5>
    <p class="muted">
      Map each fraction (0 to 1) to a model parameter or species. The remaining fraction is healthy.
    </p>
    <button v-if="Object.keys(shared).length" class="btn" @click="useShared">
      Map {{ Object.values(shared).join(" and ") }}
    </button>
    <div v-for="{ key, state, symbol, item, rules } in rows" :key="key" class="state">
      <label :for="'state-' + key" :title="state?.description">
        <i :style="{ background: state?.color }" />{{ key }}
      </label>
      <div class="binding">
        <select
          :id="'state-' + key"
          class="field mono"
          :value="symbol"
          :data-sbml="symbol || undefined"
          @change="map(key, ($event.target as HTMLSelectElement).value)"
        >
          <option value="">Unmapped</option>
          <option v-if="symbol && !item" :value="symbol">{{ symbol }}</option>
          <optgroup v-for="group in groups" :key="group.label" :label="group.label">
            <option v-for="v in group.items" :key="v.id" :value="v.id" :title="v.name">
              {{ v.id }}{{ v.units && v.units !== "dimensionless" ? " · " + v.units : "" }}
            </option>
          </optgroup>
        </select>
        <button
          v-if="symbol"
          class="btn icon ghost danger"
          :aria-label="'Remove ' + key + ' mapping'"
          title="Remove mapping"
          @click="map(key, '')"
        >
          <PhX :size="14" />
        </button>
      </div>
      <p v-if="!state" class="warn">Unknown state</p>
      <p v-if="symbol && editor.flat && !item" class="warn">Missing parameter or species</p>
      <p v-else-if="item?.units && item.units !== 'dimensionless'" class="warn">
        Check units ({{ item.units }}). A fraction must be dimensionless.
      </p>
      <p v-if="item?.name" class="muted">{{ item.name }}</p>
      <div v-for="rule in rules" :key="rule.kind" class="rule mono">
        {{
          rule.kind === "rate"
            ? "d" + symbol + "/dt"
            : rule.kind === "initial"
              ? symbol + "(0)"
              : symbol
        }}
        = {{ rule.formula }}
      </div>
    </div>
    <p v-if="!groups.length" class="muted">Build a model to choose a symbol.</p>
  </section>
</template>

<style scoped>
.states {
  padding-bottom: 10px;
  border-bottom: 1px solid var(--line);
}

p {
  margin: 4px 0;
  font-size: 11px;
  overflow-wrap: anywhere;
}

.state {
  margin-top: 10px;
}
label,
.binding {
  display: flex;
  align-items: center;
  gap: 6px;
}
label {
  margin-bottom: 4px;
  font-weight: 600;
}
i {
  width: 10px;
  height: 10px;
  border-radius: 50%;
  border: 1px solid rgb(255 255 255 / 28%);
}
.field {
  min-width: 0;
}
.btn {
  flex: none;
}
.warn {
  color: var(--warn);
}
.rule {
  padding: 6px;
  background: var(--raised);
  border-radius: var(--radius);
  overflow-wrap: anywhere;
}
</style>
