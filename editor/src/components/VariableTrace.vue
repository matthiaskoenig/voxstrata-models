<script setup lang="ts">
import { PhArrowRight, PhGraph, PhX } from "@phosphor-icons/vue";
import { computed, inject, ref, watch } from "vue";
import { traceColors } from "../model/dependencies";
import { useEditor } from "../store/editor";
import { traceKey } from "./variableTrace";

const editor = useEditor();
const board = inject(traceKey)!;
const choices = computed(() =>
  Array.from(board.graph?.symbols ?? []).sort((a, b) => a.localeCompare(b)),
);
const directions = ["upstream", "downstream"] as const;
const preview = ref<{ side: (typeof directions)[number]; id: string }>();
const path = computed(
  () => preview.value && board.trace?.path(preview.value.side, preview.value.id),
);
watch(
  () => board.trace,
  () => {
    preview.value = undefined;
  },
);
function choose(id: string) {
  if (board.graph?.symbols.has(id)) board.start(id);
  else if (id.startsWith("Phase · "))
    editor.select({ type: "phase", id: id.slice("Phase · ".length) });
  else if (id.startsWith("Field · "))
    editor.select({ type: "field", id: id.slice("Field · ".length) });
}
</script>

<template>
  <section class="trace" aria-label="Variable dependencies" @keydown.esc.stop="board.close">
    <header>
      <PhGraph :size="16" /><strong>Trace</strong>
      <select
        class="field mono"
        name="trace-variable"
        aria-label="Trace variable"
        :value="board.trace?.root ?? ''"
        :disabled="!board.graph"
        @change="board.start(($event.target as HTMLSelectElement).value)"
      >
        <option value="">Choose variable…</option>
        <option v-for="id in choices" :key="id" :value="id">{{ id }}</option>
      </select>
      <span class="muted hint" v-if="!board.trace">
        {{
          editor.building
            ? "Validating model…"
            : board.graph
              ? "Or select a symbol on a model card."
              : "Build the model to trace variables."
        }}
      </span>
      <template v-else>
        <span v-if="board.trace.self.length" :style="{ color: traceColors.feedback }"
          >Self · {{ board.trace.self.map((e) => e[2]).join(", ") }}</span
        >
        <span class="hint muted"
          >Numbers show steps ·
          <span :style="{ color: traceColors.feedback }">Purple indicates feedback</span></span
        >
      </template>
      <button class="btn icon" type="button" aria-label="Close trace" @click="board.close">
        <PhX />
      </button>
    </header>
    <template v-if="board.trace">
      <div class="directions" :key="board.trace.root">
        <section v-for="side in directions" :key="side" :style="{ '--side': traceColors[side] }">
          <strong
            >{{ side === "upstream" ? "Depends on" : "Affects" }} ·
            {{ board.trace[side].size }}</strong
          >
          <div class="steps">
            <span v-if="!board.trace[side].size" class="muted">None</span>
            <button
              type="button"
              class="step mono"
              v-for="step in board.trace[side].values()"
              :key="step.id"
              :style="{ '--tone': traceColors[board.trace.roles.get(step.id)!] }"
              :aria-label="step.id + ' · ' + step.depth + ' steps · ' + step.via[2]"
              @mouseenter="preview = { side, id: step.id }"
              @mouseleave="preview = undefined"
              @focus="preview = { side, id: step.id }"
              @blur="preview = undefined"
              @click="choose(step.id)"
            >
              <b>{{ step.depth }}</b>{{ step.id }}
            </button>
          </div>
        </section>
      </div>
      <div class="path" aria-live="polite">
        <template v-if="path?.length">
          <span class="mono">{{ path[0]![0] }}</span>
          <template v-for="([, target, kind], index) in path" :key="index">
            <span class="muted">{{ kind }}</span><PhArrowRight /><span class="mono">{{
              target
            }}</span>
          </template>
        </template>
        <span v-else class="muted"
          >Hover or focus a symbol for its shortest path. Select it to trace from there.</span
        >
      </div>
    </template>
  </section>
</template>

<style scoped>
.trace {
  background: var(--panel);
  border-top: 1px solid var(--line-strong);
  font-size: 11px;
  min-width: 0;
}
header,
.path {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 6px 12px;
}
header select {
  max-width: min(45%, 340px);
  color: v-bind("traceColors.focus");
}
.hint {
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
header button {
  margin-left: auto;
}
.directions {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  border-block: 1px solid var(--line);
}
.directions section {
  min-width: 0;
  padding: 5px 12px;
  color: var(--side);
}
.directions section + section {
  border-left: 1px solid var(--line);
}
.steps {
  margin-top: 4px;
  display: flex;
  flex-wrap: wrap;
  align-content: flex-start;
  align-items: flex-start;
  gap: 4px;
  height: clamp(48px, 11vh, 105px);
  overflow: auto;
}
.step {
  display: flex;
  align-items: center;
  gap: 6px;
  cursor: pointer;
  background: var(--raised);
  border: 1px solid color-mix(in srgb, var(--tone) 30%, var(--line));
  color: var(--tone);
  border-radius: var(--radius);
  padding: 2px 6px;
  overflow-wrap: anywhere;
  min-width: 0;
}
.step:hover,
.step:focus-visible {
  border-color: currentColor;
  background: var(--control-hover);
}
.step b {
  font: 10px var(--font-sans);
  color: var(--text);
}
.path {
  min-height: 29px;
  flex-wrap: wrap;
  max-height: 72px;
  overflow: auto;
  gap: 4px 8px;
  background: var(--bg);
  overflow-wrap: anywhere;
}
</style>
