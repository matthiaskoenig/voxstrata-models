<script setup lang="ts">
import { PhArrowCounterClockwise, PhWarning } from "@phosphor-icons/vue";
import { useEditor } from "../store/editor";
import PhaseIcon from "./PhaseIcon.vue";
import DomainDialog from "./DomainDialog.vue";
import { useDomainBoard } from "./domainBoard";

defineProps<{ active?: string }>();
const emit = defineEmits<{ trace: [domain?: string] }>();
const editor = useEditor();
const { rows, change, bind } = useDomainBoard();
</script>

<template>
  <div class="bindings">
    <div class="matrix nowheel">
      <table aria-label="Phases by tissue domain">
        <thead>
          <tr>
            <th scope="col">Domain</th>
            <th v-for="p in editor.phases" :key="p.id" scope="col" :title="p.id">
              <button
                type="button"
                class="phase-label"
                :aria-label="'Inspect phase ' + p.id"
                :style="{ color: editor.colorOf(p.phase_key) }"
                @click="editor.select({ type: 'phase', id: p.id })"
              >
                <PhaseIcon :phase-key="p.phase_key" :size="14" />
              </button>
            </th>
            <th scope="col">Mode</th>
          </tr>
        </thead>
        <tbody>
          <tr
            v-for="row in rows"
            :key="row.id"
            :class="{ off: !row.enabled, active: active === row.id }"
            :style="{ '--domain': row.color }"
            @pointerenter="emit('trace', row.id)"
            @pointerleave="emit('trace')"
            @focusin="emit('trace', row.id)"
            @focusout="emit('trace')"
          >
            <th scope="row">
              <label :title="row.name">
                <input
                  type="checkbox"
                  :name="'domain-' + row.id"
                  :checked="row.enabled"
                  :aria-label="'Include ' + row.name"
                  @change="change(row.id, row.enabled ? undefined : null)"
                />
                <b v-if="row.id.length === 1" class="mono">{{ row.id }}</b>
                {{ row.id === "parenchyma" ? "Parenchyma" : row.name.replace(/ tree$/, "") }}
              </label>
            </th>
            <td
              v-for="p in editor.phases"
              :key="p.id"
              :class="{
                selected: editor.selection?.type === 'phase' && editor.selection.id === p.id,
              }"
            >
              <input
                type="checkbox"
                class="binding"
                :aria-label="row.name + ' · ' + p.id"
                :title="row.name + ' · ' + p.id"
                :style="{ '--phase': editor.colorOf(p.phase_key) }"
                :disabled="!row.enabled"
                :name="'phase-' + row.id + '-' + p.id"
                :checked="row.ids.includes(p.id)"
                @change="bind(row.id, p.id, !row.ids.includes(p.id))"
              />
            </td>
            <td>
              <button
                v-if="row.enabled && !row.automatic"
                class="reset"
                :aria-label="'Restore defaults for ' + row.name"
                title="Manual mapping. Restore automatic phases"
                @click="change(row.id, null)"
              >
                <PhArrowCounterClockwise :size="12" />Reset
              </button>
              <span
                v-else-if="row.automatic && !row.ids.length"
                class="empty"
                title="No local phase matches the defaults"
                aria-label="No matching phase"
              >
                <PhWarning :size="14" />
              </span>
              <span
                v-else
                class="muted"
                :title="
                  row.enabled
                    ? 'Automatic phases for ' + row.type
                    : 'Excluded from this composition'
                "
                >{{ row.enabled ? "Auto" : "Off" }}</span
              >
            </td>
          </tr>
        </tbody>
      </table>
    </div>
    <!-- Keep handles outside the scrolling phase columns. -->
    <template v-for="(row, i) in rows" :key="row.id">
      <div
        v-if="row.enabled"
        class="ports"
        :style="{ top: 'calc(var(--row) * ' + (i + 1.5) + ')' }"
      >
        <slot name="ports" :row="row" />
      </div>
    </template>
    <footer>
      <span class="muted"
        >{{ rows.filter((r) => r.enabled).length }} / {{ rows.length }} enabled</span
      >
      <DomainDialog />
    </footer>
  </div>
</template>

<style scoped>
.bindings {
  --row: 22px;
  position: relative;
}
.matrix {
  overflow-x: auto;
  scrollbar-width: thin;
}
.ports {
  position: absolute;
  inset-inline: -11px;
}
table {
  border-spacing: 0;
  width: 100%;
  font-size: 11px;
  white-space: nowrap;
}
th,
td {
  padding: 0 2px;
  min-width: 21px;
  height: var(--row);
  text-align: center;
  font-weight: 400;
  background: var(--row-bg, var(--panel));
}
thead th,
td:last-child {
  font-size: 10px;
  color: var(--muted);
}
th:first-child {
  position: sticky;
  left: 0;
  text-align: left;
  min-width: 101px;
  padding-left: 3px;
  z-index: 1;
}
th:last-child,
td:last-child {
  position: sticky;
  right: 0;
  width: 41px;
}
tbody tr:nth-child(odd) {
  --row-bg: color-mix(in srgb, var(--panel) 95%, var(--muted));
}
tbody tr.active,
tbody tr:hover,
tbody tr:focus-within {
  --row-bg: color-mix(in srgb, var(--domain) 14%, var(--panel));
}
td.selected {
  background: var(--raised);
}
label,
.reset,
.phase-label {
  display: flex;
  align-items: center;
  gap: 5px;
  cursor: pointer;
}
label b {
  color: var(--domain);
}
.phase-label,
.reset {
  padding: 0;
  background: none;
  border: 0;
  margin: auto;
}
input {
  width: 12px;
  height: 12px;
  color-scheme: dark;
  cursor: pointer;
  accent-color: var(--domain);
  vertical-align: middle;
  margin: 0;
}
.binding {
  appearance: none;
  width: 11px;
  height: 11px;
  border-radius: 50%;
  border: 1px solid var(--line-strong);
}
.binding:checked {
  background: var(--phase);
  border-color: color-mix(in srgb, var(--phase) 74%, white);
}
.binding:hover:enabled,
.binding:focus-visible {
  outline: 1px solid var(--phase);
  outline-offset: 2px;
}
.empty {
  color: var(--warn);
}
.off label,
.off input {
  opacity: 0.6;
}
.off td input {
  cursor: default;
}
.reset {
  gap: 2px;
  color: var(--warn);
  font-size: 10px;
}
.reset:hover {
  color: var(--text);
}
footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-top: 6px;
}
footer > span {
  font-size: 10px;
}
footer :deep(.btn.domains) {
  height: 22px;
  font-size: 11px;
}
</style>
