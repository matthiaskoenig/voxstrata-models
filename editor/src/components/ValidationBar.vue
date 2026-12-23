<script setup lang="ts">
import {
  PhCircleNotch,
  PhCaretDown,
  PhCaretUp,
  PhCheckCircle,
  PhWarning,
  PhXCircle,
} from "@phosphor-icons/vue";
import { computed, ref } from "vue";

import type { Message } from "../api/types";
import { useEditor } from "../store/editor";

const editor = useEditor();
const open = ref(false);

const summary = computed(() => {
  const e = editor.errors.length;
  const w = editor.warnings.length;
  if (!editor.doc) return "No composition";
  if (editor.building) return "Validating top model…";
  if (e === 0 && w === 0) return editor.flat ? "Top model valid" : "Awaiting validation";
  const parts = [];
  if (e) parts.push(`${e} ${e === 1 ? "error" : "errors"}`);
  if (w) parts.push(`${w} ${w === 1 ? "warning" : "warnings"}`);
  return parts.join(", ");
});

function focus(message: Message): void {
  const target = message.target;
  if (!target || !editor.doc) return;
  if (editor.doc.instances.some((i) => i.id === target)) {
    editor.select({ type: "instance", id: target });
  } else if (editor.volumes.some((v) => v.id === target)) {
    editor.select({ type: "compartment", id: target });
  } else if (editor.phases.some((p) => p.id === target)) {
    editor.select({ type: "phase", id: target });
  } else if (editor.joins.some((j) => j.id === target)) {
    editor.select({ type: "join", id: target });
  }
}
</script>

<template>
  <footer class="bar" :class="{ open }">
    <button
      class="status"
      :class="{ bad: editor.errors.length, warn: !editor.errors.length && editor.warnings.length }"
      :disabled="editor.messages.length === 0"
      :aria-expanded="open"
      @click="open = !open"
    >
      <PhCircleNotch
        v-if="editor.building || (!editor.flat && !editor.errors.length)"
        :size="14"
      /><PhXCircle v-else-if="editor.errors.length" :size="14" weight="fill" />
      <PhWarning v-else-if="editor.warnings.length" :size="14" weight="fill" />
      <PhCheckCircle v-else :size="14" weight="fill" />
      <span>{{ summary }}</span>
      <template v-if="editor.messages.length">
        <PhCaretDown v-if="open" :size="11" />
        <PhCaretUp v-else :size="11" />
      </template>
    </button>
    <span class="spacer" />
    <span v-if="editor.problem" class="problem">{{ editor.problem.message }}</span>
    <span v-if="editor.flat" class="muted mono">
      flat: {{ editor.flat.compartments.length }} compartments ·
      {{ editor.flat.species.length }} species · {{ editor.flat.reactions.length }} reactions
    </span>
    <ul v-if="open && editor.messages.length" class="list">
      <li v-for="(m, k) in editor.messages" :key="k" :class="m.level" @click="focus(m)">
        <PhXCircle v-if="m.level === 'error'" :size="13" weight="fill" />
        <PhWarning v-else :size="13" weight="fill" />
        <span class="code mono">{{ m.code }}</span>
        <span v-if="m.target" class="target mono">{{ m.target }}</span>
        <span class="text">{{ m.message }}</span>
      </li>
    </ul>
  </footer>
</template>

<style scoped>
.bar {
  position: relative;
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 12px;
  min-height: 28px;
  padding: 0 10px;
  background: var(--panel);
  border-top: 1px solid var(--line);
  font-size: 11px;
}

.status {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  height: 28px;
  padding: 0;
  border: 0;
  background: transparent;
  color: var(--ok);
  cursor: pointer;
}

.status:disabled {
  cursor: default;
}

.status.bad {
  color: var(--error);
}

.status.warn {
  color: var(--warn);
}

.spacer {
  flex: 1;
}

.problem {
  color: var(--error);
}

.list {
  flex-basis: 100%;
  max-height: 180px;
  margin: 0 -10px;
  padding: 4px 0;
  overflow-y: auto;
  border-top: 1px solid var(--line);
  list-style: none;
}

.list li {
  display: flex;
  align-items: baseline;
  gap: 8px;
  padding: 4px 12px;
  cursor: pointer;
}

.list li:hover {
  background: var(--raised);
}

.list li.error svg {
  color: var(--error);
  align-self: center;
}

.list li.warning svg {
  color: var(--warn);
  align-self: center;
}

.code {
  color: var(--muted);
}

.target {
  color: var(--text);
}

.text {
  color: var(--text);
}
</style>
